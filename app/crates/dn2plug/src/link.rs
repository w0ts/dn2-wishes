//! The plugin's link to dn2d, on its own thread (never the audio thread: `Client::connect` can block for seconds).
//!
//! Every 100 ms it: takes or keeps the one-instance lock; connects to dn2d (starting it from the bundle if none
//! runs) and asks for AUDIO; maps dn2d's shared memory and hands a fresh `RingReader` to the audio thread through a
//! lock-free queue whenever dn2d (re)starts. The audio thread hands old readers back the same way, so the unmapping
//! (a syscall) and the freeing happen here. Without dn2d or a DN2 it keeps retrying; the audio thread plays silence.

use crate::instance_lock::{InstanceLock, LockError};
use crate::song::{Ask, Desk, Song};
use crate::status::{LinkState, Status};
use crate::window::Window;
use dn2d::hostsync::SyncShm;
use dn2d::{Client, ClientEvent, ClientOptions, RingReader, Shm, SpawnSpec};
use obclient::{body::dispatch, Event};
use rtrb::{Consumer, Producer, RingBuffer};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::mpsc::Receiver;
use std::sync::Arc;
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

/// One dn2d's shared memory: its audio, and where the host's song is told.
pub struct Feed {
    pub ring: RingReader,
    pub sync: SyncShm,
}

/// What the link tells the audio thread.
pub enum ToAudio {
    /// Read from this ring from now on (dn2d started or restarted).
    Reader(Feed),
    /// Stop reading (inactive, lost the lock, dn2d refused us).
    Stop,
}

/// The audio thread's ends of the two queues.
pub struct AudioEnds {
    pub from_link: Consumer<ToAudio>,
    pub to_link: Producer<Feed>,
}

#[derive(Debug, Clone)]
pub struct LinkConfig {
    /// dn2d's directory (its socket, and our lock).
    pub dir: PathBuf,
    pub spawn: Option<SpawnSpec>,
    pub name: String,
    pub period: Duration,
    /// Between two attempts to reach dn2d.
    pub retry: Duration,
    pub connect_timeout: Duration,
    /// Late copies of songs and snapshots.
    pub data: PathBuf,
    /// New songs: the DN2 follows the host.
    pub follow: bool,
}

impl LinkConfig {
    /// `$DN2D_DIR` or `~/Library/Caches/dn2d`; dn2d from `$DN2D_EXE` or the bundle.
    pub fn from_env() -> LinkConfig {
        LinkConfig {
            dir: dn2d::paths::default_dir(),
            spawn: crate::locate::dn2d_spawn(),
            name: "Wishes plugin".into(),
            period: Duration::from_millis(100),
            retry: Duration::from_secs(2),
            connect_timeout: Duration::from_secs(2),
            data: crate::song::default_data(),
            follow: dn2d::follow::Allow::current() != dn2d::follow::Allow::Off,
        }
    }
}

struct Worker {
    cfg: LinkConfig,
    status: Arc<Status>,
    tx: Producer<ToAudio>,
    back: Consumer<Feed>,
    lock: Option<InstanceLock>,
    client: Option<Client>,
    events: Option<Receiver<ClientEvent>>,
    /// The dn2d generation whose ring the audio thread has.
    sent_gen: Option<u64>,
    last_try: Option<Instant>,
    song: Arc<Song>,
    desk: Desk,
    window: Arc<Window>,
}

impl Worker {
    fn tell_audio_stop(&mut self) {
        if self.sent_gen.take().is_some() {
            let _ = self.tx.push(ToAudio::Stop);
        }
    }

    fn drop_client(&mut self) {
        self.tell_audio_stop();
        if let Some(c) = self.client.as_ref().filter(|c| c.device().is_some()) {
            if self.desk.leaving().is_some() {
                let _ = c.recall_copy_for(self.desk.copy_into().as_deref(), self.song.after_load()); // dn2d gone too: the song keeps what it has
            }
        }
        self.desk.interrupted();
        self.events = None;
        self.client = None; // closes the socket: dn2d counts one audio client less
    }

    fn tick(&mut self) {
        self.window.sweep(Instant::now());
        while let Ok(old) = self.back.pop() {
            drop(old); // unmaps here, not on the audio thread
        }
        if !self.status.active.load(Relaxed) {
            self.drop_client();
            self.lock = None;
            self.status.set_state(LinkState::Idle);
            return;
        }
        if self.lock.is_none() {
            match InstanceLock::try_take(&self.cfg.dir) {
                Ok(l) => self.lock = Some(l),
                Err(LockError::Held) => {
                    self.status.set_state(LinkState::OtherInstance);
                    self.desk.second_instance(Instant::now());
                    return;
                }
                Err(LockError::Io(e)) => {
                    self.status.set_state(LinkState::NoDn2d);
                    self.status.set_error(&format!("instance lock: {e}"));
                    return;
                }
            }
        }
        if self.client.is_none() && !self.connect() {
            return;
        }
        self.follow_client();
    }

    /// One attempt to reach dn2d (at most every `retry`). True when connected.
    fn connect(&mut self) -> bool {
        if self.last_try.is_some_and(|t| t.elapsed() < self.cfg.retry) {
            return false;
        }
        self.last_try = Some(Instant::now());
        self.status.set_state(LinkState::Connecting);
        let opts = ClientOptions { dir: self.cfg.dir.clone(), name: self.cfg.name.clone(), spawn: self.cfg.spawn.clone(), connect_timeout: self.cfg.connect_timeout, reconnect: true };
        match Client::connect(opts).and_then(|c| c.set_audio(true).and_then(|()| c.subscribe(true)).map(|()| c)) {
            Ok(c) => {
                self.events = c.take_events();
                self.client = Some(c);
                self.status.set_error("");
                true
            }
            Err(e) => {
                self.status.set_state(LinkState::NoDn2d);
                self.status.set_error(&e);
                false
            }
        }
    }

    fn follow_client(&mut self) {
        let mut lost = None;
        if let Some(ev) = &self.events {
            while let Ok(e) = ev.try_recv() {
                match e {
                    ClientEvent::Lost(why) => lost = Some(why),
                    ClientEvent::Recall { mine, news } => self.desk.news(mine, news, Instant::now()),
                    ClientEvent::Reconnected | ClientEvent::Device(None) => self.desk.interrupted(),
                    ClientEvent::Body(b) if matches!(dispatch(&b), Some(Event::Param(_) | Event::SeqMute { .. })) => self.song.changed(),
                    _ => {}
                }
            }
        }
        if let Some(why) = lost {
            self.drop_client();
            self.status.set_state(LinkState::NoDn2d);
            self.status.set_error(&why);
            return;
        }
        let Some(c) = &self.client else { return };
        if !c.is_connected() {
            self.status.set_state(LinkState::Connecting); // the client reconnects by itself
            self.status.streaming.store(false, Relaxed);
            return;
        }
        let (streaming, audio_err) = c.audio();
        self.status.streaming.store(streaming, Relaxed);
        self.status.dn2d_pid.store(c.daemon_pid(), Relaxed);
        self.status.set_device(&c.device().unwrap_or_default());
        self.status.set_error(audio_err.as_deref().unwrap_or(""));
        self.status.set_state(LinkState::Connected);
        if c.device().is_some() {
            let sent = match self.desk.tick(Instant::now()) {
                None => Ok(()),
                Some(Ask::Copy) => c.recall_copy_for(self.desk.copy_into().as_deref(), self.song.after_load()),
                Some(Ask::Cancel) => c.recall_cancel(),
                Some(Ask::Load { file, cut_ok }) => c.recall_load_for(&file, cut_ok, self.song.follows.load(Relaxed)),
            };
            if sent.is_err() {
                self.desk.interrupted();
            }
        }
        let gen = c.generation();
        if self.sent_gen != Some(gen) {
            let name = c.shm_name();
            // no tight starts here (the host delays its other tracks by the plugin's latency): a reach another host's
            // client left in dn2d's sync memory goes back to dn2d's own 128 frames
            let sync = |shm| SyncShm::open(&name).map(|sync| {
                sync.set_reach(0);
                Feed { ring: RingReader::new(shm), sync }
            });
            match Shm::open(&name).and_then(sync) {
                Ok(feed) => {
                    if self.tx.push(ToAudio::Reader(feed)).is_ok() {
                        self.sent_gen = Some(gen);
                    }
                }
                Err(e) => self.status.set_error(&format!("dn2d's shared memory: {e}")),
            }
        }
    }
}

/// The running link; stops (and lets go of dn2d and the lock) when dropped.
pub struct Link {
    stop: Arc<AtomicBool>,
    thread: Option<JoinHandle<()>>,
}

impl Link {
    pub fn start(cfg: LinkConfig, status: Arc<Status>, song: Arc<Song>, window: Arc<Window>) -> Result<(Link, AudioEnds), String> {
        let (tx, from_link) = RingBuffer::new(8);
        let (to_link, back) = RingBuffer::new(8);
        let stop = Arc::new(AtomicBool::new(false));
        let st = stop.clone();
        let period = cfg.period;
        let desk = Desk::new(song.clone(), cfg.data.clone());
        let mut w = Worker { window, song, desk, cfg, status, tx, back, lock: None, client: None, events: None, sent_gen: None, last_try: None };
        let thread = std::thread::Builder::new()
            .name("dn2plug-link".into())
            .spawn(move || {
                while !st.load(Relaxed) {
                    w.tick();
                    std::thread::sleep(period);
                }
                w.drop_client();
                w.status.set_state(LinkState::Idle);
            })
            .map_err(|e| format!("cannot start the dn2d link thread: {e}"))?;
        Ok((Link { stop, thread: Some(thread) }, AudioEnds { from_link, to_link }))
    }
}

impl Drop for Link {
    fn drop(&mut self) {
        self.stop.store(true, Relaxed);
        if let Some(t) = self.thread.take() {
            let _ = t.join();
        }
    }
}
