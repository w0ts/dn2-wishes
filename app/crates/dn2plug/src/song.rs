//! Total Recall in the plugin (design/total-recall.md): the DN2's project travels in the host's song.
//!
//! - The host saves: it gets the stored project at once, never waits for the DN2. A copy that is due runs right after
//!   and is filed on this Mac under the saved state's revision; opening that song here uses it.
//! - The host loads a song: the project goes to the DN2 once, through dn2d (which keeps a snapshot first and sends
//!   nothing if the DN2 already holds it). Undo, a duplicated track and a second instance never load anything.
//! - After a NO or a failed recall nothing is copied, so the DN2's other project cannot replace the song's.
//!
//! The host's threads and the editor only touch `Song`; the link's thread runs `Desk`.

use base64::{engine::general_purpose::STANDARD, Engine as _};
use dn2d::recall::{write_file, News};
use nice_plug::params::persist::PersistentField;
use obclient::recall::Project;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

/// Every save gets a fresh copy: the DN2 reports only what is turned on the DN2 itself, not our own knobs, Wishes values or
/// pattern edits (2026-12-18: a song saved without the knob just turned in the window). Copies start this far apart, since
/// each one costs the DN2's last undo.
const GAP: Duration = Duration::from_secs(15);
const RETRY_BUSY: Duration = Duration::from_secs(2);
/// Twice as long after each failure in a row: a project that is too full stays so, and a large copy keeps the DN2 busy for 13 s.
const RETRY_FAILED: Duration = Duration::from_secs(30);
const RETRY_AT_MOST: Duration = Duration::from_secs(600);
/// A save's copy must start this soon (the DN2 may be unplugged and hold something else when it is back).
const DUE_FOR: Duration = Duration::from_secs(60);
/// Another instance that keeps the DN2 this long makes this one a duplicate (a closing song lets go much sooner).
const DUPLICATE_AFTER: Duration = Duration::from_secs(10);

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Phase {
    /// The song follows the DN2.
    Follow,
    /// The song's project still has to go to the DN2.
    Load { cut_ok: bool },
    /// The DN2 holds something else and does not say it takes all of the song's project: waiting for YES or NO in the plugin's window.
    Ask,
    /// The song keeps its project and the DN2 its own, until the person chooses.
    Hold(String),
}

/// The editor's buttons.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Answer {
    Yes,
    No,
    /// Load the song's project into the DN2.
    Recall,
    /// The song takes what the DN2 holds.
    TakeDn2,
    /// Stop waiting for an answer on the DN2.
    Stop,
}

struct State {
    rev: u64,
    /// The inner layer in base64, as the song holds it; empty = none.
    project: String,
    phase: Phase,
    /// The host has loaded a state into this instance.
    loaded: bool,
    /// Revisions this instance gave the host: one coming back is an undo, not a song being opened.
    issued: Vec<u64>,
    /// Revisions saved with an old project, waiting for the next copy, and when.
    due: Vec<(u64, Instant)>,
    /// Counts the projects that came from the host: a copy asked for before one is dropped.
    given: u32,
    /// The DN2 is probably asking.
    asking: bool,
    stop: bool,
    dirty: bool,
    copied: Option<Instant>,
    /// Keep the stored project in the snapshots before a copy replaces it.
    keep_old: bool,
    /// The DN2 holds the project this song loaded, unless it went back to another one at its missing-lamps box.
    after_load: bool,
    off: bool,
    line: String,
}

/// The least time between two "the project changed" notes to the host, seconds.
pub const DIRTY_EVERY: f64 = 1.0;

pub struct Song {
    s: Mutex<State>,
    /// The host's transport runs.
    pub playing: AtomicBool,
    /// The host renders offline: leave the DN2 alone.
    pub offline: AtomicBool,
    /// The DN2 follows the host, so it has the host's tempo.
    pub follows: AtomicBool,
    /// The DN2 changed since the host last heard of it: the host is to mark its project as changed, so that it asks to
    /// save it (as with Elektron's plugin). Taken by the audio thread (`Dn2Plug::process`).
    pub host_dirty: AtomicBool,
}

impl Default for Song {
    fn default() -> Song {
        Song {
            s: Mutex::new(State {
                rev: 0,
                project: String::new(),
                phase: Phase::Follow,
                loaded: false,
                issued: Vec::new(),
                due: Vec::new(),
                given: 0,
                asking: false,
                stop: false,
                dirty: false,
                copied: None,
                keep_old: false,
                after_load: false,
                off: false,
                line: String::new(),
            }),
            playing: AtomicBool::new(false),
            offline: AtomicBool::new(false),
            follows: AtomicBool::new(false),
            host_dirty: AtomicBool::new(false),
        }
    }
}

fn new_rev(after: u64) -> u64 {
    let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_nanos() as u64).unwrap_or(1);
    now.max(after.saturating_add(1))
}

impl State {
    /// The state given to the host now has an old project: the next copy is for it. Saves before that copy starts
    /// share the revision.
    fn new_due(&mut self, now: Instant) {
        self.due.retain(|(_, at)| now.duration_since(*at) < DUE_FOR);
        if self.due.is_empty() {
            self.rev = new_rev(self.rev);
            self.issued.push(self.rev);
            self.due.push((self.rev, now));
        }
    }
}

impl Song {
    pub fn asking(&self) -> bool {
        self.lock().asking
    }

    fn lock(&self) -> MutexGuard<'_, State> {
        self.s.lock().unwrap_or_else(|p| p.into_inner())
    }

    pub fn phase(&self) -> Phase {
        self.lock().phase.clone()
    }

    pub fn line(&self) -> String {
        self.lock().line.clone()
    }

    pub fn has_project(&self) -> bool {
        !self.lock().project.is_empty()
    }

    fn say(&self, line: impl Into<String>) {
        self.lock().line = line.into();
    }

    /// The state for the host: `<revision> <project>`.
    pub fn save(&self) -> String {
        let mut s = self.lock();
        if s.phase == Phase::Follow && !s.off && !self.offline.load(Relaxed) {
            s.new_due(Instant::now());
        }
        format!("{:016x} {}", s.rev, s.project)
    }

    /// The host loads a state.
    pub fn load(&self, text: &str) {
        let (rev, project) = text.split_once(' ').unwrap_or(("", ""));
        let rev = u64::from_str_radix(rev, 16).unwrap_or(0);
        let mut s = self.lock();
        if s.loaded || s.issued.contains(&rev) {
            return;
        }
        if rev == 0 && project.is_empty() {
            return; // an empty state: not a song with a project
        }
        s.loaded = true;
        s.given += 1;
        s.rev = rev;
        s.project = project.to_string();
        s.due.clear();
        s.phase = Phase::Load { cut_ok: false };
    }

    pub fn answer(&self, a: Answer) {
        let mut s = self.lock();
        s.phase = match (a, &s.phase) {
            (Answer::Stop, _) => {
                s.stop = s.asking;
                return;
            }
            (Answer::Yes, Phase::Ask) => Phase::Load { cut_ok: true },
            (Answer::No, Phase::Ask) => Phase::Hold("Not loaded: the DN2 keeps its project and the song keeps its own.".into()),
            (Answer::Recall, Phase::Hold(_)) => Phase::Load { cut_ok: false },
            (Answer::TakeDn2, Phase::Hold(_)) => {
                s.keep_old = true;
                s.after_load = false; // the person wants what it holds
                s.new_due(Instant::now());
                Phase::Follow
            }
            _ => return,
        };
    }

    /// Ask in the window before the song's project is loaded.
    pub fn ask(&self) {
        self.lock().phase = Phase::Ask;
    }

    /// What the next copy must check: see `State::after_load`.
    pub fn after_load(&self) -> bool {
        self.lock().after_load
    }

    /// The DN2 sent a change.
    pub fn changed(&self) {
        self.lock().dirty = true;
        self.host_dirty.store(true, std::sync::atomic::Ordering::Relaxed);
    }

    /// Should the host hear now that the project changed? At most once per `DIRTY_EVERY`, so a turning knob does not
    /// flood it; a change in between waits for the next time. `now` = seconds on any steady clock.
    pub fn take_host_dirty(&self, now: f64, last: &mut f64) -> bool {
        use std::sync::atomic::Ordering::Relaxed;
        if now - *last < DIRTY_EVERY || !self.host_dirty.swap(false, Relaxed) {
            return false;
        }
        *last = now;
        true
    }
}

/// `Song` as a persisted field (the trait cannot be implemented for `Arc<Song>` itself).
#[derive(Default, Clone)]
pub struct SongField(pub Arc<Song>);

impl PersistentField<'_, String> for SongField {
    fn set(&self, v: String) {
        self.0.load(&v);
    }

    fn map<F, R>(&self, f: F) -> R
    where
        F: Fn(&String) -> R,
    {
        f(&self.0.save())
    }
}

/// `$DN2_DATA`, else `~/Library/Application Support/Wishes`.
pub fn default_data() -> PathBuf {
    if let Some(d) = std::env::var_os("DN2_DATA").filter(|d| !d.is_empty()) {
        return PathBuf::from(d);
    }
    dn2d::sys::user_data().join(dn2d::paths::DATA)
}

/// What to ask dn2d for.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Ask {
    Copy,
    Load { file: PathBuf, cut_ok: bool },
    Cancel,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Waiting {
    Copy,
    Load,
}

/// The link thread's side.
pub struct Desk {
    song: Arc<Song>,
    data: PathBuf,
    waiting: Option<Waiting>,
    /// The revisions the running copy is for.
    copying: Vec<(u64, Instant)>,
    /// `State::given` when the running copy was asked for.
    given: u32,
    retry: Option<Instant>,
    /// Copies that failed since the last good one.
    failed: u32,
    was_playing: bool,
    /// The host stopped after something changed.
    stopped: bool,
    held_since: Option<Instant>,
}

const ANOTHER: &str = "The DN2 went back to another project at its question about missing lamps. The song keeps its own project.";

fn rev_file(rev: u64) -> String {
    format!("{rev:016x}.dn2r")
}

impl Desk {
    pub fn new(song: Arc<Song>, data: PathBuf) -> Desk {
        Desk { song, data, waiting: None, copying: Vec::new(), given: 0, retry: None, failed: 0, was_playing: false, stopped: false, held_since: None }
    }

    /// Another instance owns the DN2.
    pub fn second_instance(&mut self, now: Instant) {
        let since = *self.held_since.get_or_insert(now);
        if now.duration_since(since) >= DUPLICATE_AFTER {
            let mut s = self.song.lock();
            if matches!(s.phase, Phase::Load { .. } | Phase::Ask) {
                s.phase = Phase::Hold("Another Wishes plugin has the DN2: this one loads nothing.".into());
            }
        }
    }

    /// The connection to dn2d or the DN2 broke, or this instance was switched off.
    pub fn interrupted(&mut self) {
        match self.waiting.take() {
            Some(Waiting::Copy) => self.copy_again(),
            // dn2d finishes or reports it; asking again compares first, and sends nothing if it went through
            Some(Waiting::Load) | None => {}
        }
        self.retry = None;
        let mut s = self.song.lock();
        (s.off, s.asking, s.stop) = (false, false, false);
    }

    fn copy_again(&mut self) {
        self.stopped = true; // the copy after a stop has no save waiting for it
        let mut s = self.song.lock();
        if s.given == self.given {
            s.dirty = true;
            s.due.splice(0..0, self.copying.drain(..));
        }
        self.copying.clear();
    }

    /// Called while this instance has the DN2. Returns what to ask dn2d for, if anything is due.
    pub fn tick(&mut self, now: Instant) -> Option<Ask> {
        self.held_since = None;
        let playing = self.song.playing.load(Relaxed);
        if self.was_playing && !playing {
            self.stopped = true;
        }
        self.was_playing = playing;
        if std::mem::take(&mut self.song.lock().stop) {
            return Some(Ask::Cancel);
        }
        if self.waiting.is_some() || self.retry.is_some_and(|t| now < t) || self.song.offline.load(Relaxed) {
            return None;
        }
        self.retry = None;
        let mut s = self.song.lock();
        if s.off {
            return None;
        }
        match s.phase.clone() {
            Phase::Ask | Phase::Hold(_) => None,
            Phase::Load { .. } if playing => {
                s.line = "The song's project loads when the host stops.".into();
                None
            }
            Phase::Load { cut_ok } => {
                let (rev, project) = (s.rev, s.project.clone());
                drop(s);
                match self.stored(rev, &project) {
                    Ok(file) => {
                        self.waiting = Some(Waiting::Load);
                        Some(Ask::Load { file, cut_ok })
                    }
                    Err(e) => {
                        self.song.lock().phase = Phase::Hold(format!("Not loaded, the song's project is damaged: {e}"));
                        None
                    }
                }
            }
            Phase::Follow => {
                s.due.retain(|(_, at)| now.saturating_duration_since(*at) < DUE_FOR);
                let rested = s.copied.is_none_or(|t| now.saturating_duration_since(t) >= GAP);
                let due = (!s.due.is_empty() && rested) || (self.stopped && s.dirty);
                self.stopped = false;
                if !due {
                    return None;
                }
                self.copying = std::mem::take(&mut s.due);
                self.given = s.given;
                s.dirty = false; // a change during the copy sets it again
                self.waiting = Some(Waiting::Copy);
                Some(Ask::Copy)
            }
        }
    }

    /// Where dn2d files the copy just asked for: the newest save it is for.
    pub fn copy_into(&self) -> Option<PathBuf> {
        self.copying.last().map(|(rev, _)| self.songs().join(rev_file(*rev)))
    }

    /// This instance lets go of the DN2 (the host closes): a save still waiting for its copy gets it now, and dn2d files it.
    pub fn leaving(&mut self) -> Option<Ask> {
        let mut s = self.song.lock();
        if self.waiting.is_some() || s.off || s.phase != Phase::Follow || s.due.is_empty() || self.song.offline.load(Relaxed) {
            return None;
        }
        self.copying = std::mem::take(&mut s.due);
        self.given = s.given;
        self.waiting = Some(Waiting::Copy);
        Some(Ask::Copy)
    }

    fn songs(&self) -> PathBuf {
        self.data.join("songs")
    }

    /// The song's project as a file: the copy that was finished after the save if this Mac has it, else the song's own.
    fn stored(&self, rev: u64, project: &str) -> Result<PathBuf, String> {
        let file = self.songs().join(rev_file(rev));
        let whole = |b: Vec<u8>| Project::from_inner(b).map_err(|e| e.to_string());
        if std::fs::read(&file).map_err(|e| e.to_string()).and_then(whole).is_ok() {
            return Ok(file);
        }
        if project.is_empty() {
            return Err("it was saved before the DN2's project was copied, and this Mac does not have the copy".into());
        }
        let p = whole(STANDARD.decode(project).map_err(|e| e.to_string())?)?;
        write_file(&self.songs(), &rev_file(rev), p.inner())
    }

    pub fn news(&mut self, mine: bool, news: News, now: Instant) {
        if !mine || self.waiting.is_none() {
            if matches!(news, News::Loaded { .. }) {
                self.song.changed(); // the app loaded a snapshot
                self.song.lock().after_load = false;
            }
            return;
        }
        self.song.lock().asking = news == News::Asking;
        match (self.waiting, news) {
            (Some(Waiting::Copy), News::Copying) => self.song.say("Copying the DN2's project ..."),
            (_, News::Copying) => self.song.say("Comparing with the DN2 ..."),
            (_, News::Loading) => self.song.say("Loading the song's project into the DN2 ..."),
            (_, News::Asking) => self.song.say("The DN2 asks: answer YES or NO there."),
            (_, News::Busy) => {
                if self.waiting.take() == Some(Waiting::Copy) {
                    self.copy_again();
                }
                self.retry = Some(now + RETRY_BUSY);
            }
            (_, News::Off) => {
                self.waiting = None;
                let mut s = self.song.lock();
                s.off = true;
                s.line = "Total Recall is off: it needs stock firmware or Wishes 2.0 on the DN2 (or it is switched off).".into();
            }
            (Some(Waiting::Copy), News::Copied { file }) => {
                self.waiting = None;
                if let Err(e) = self.take(&file, now) {
                    self.copy_failed(&e, now);
                }
            }
            (Some(Waiting::Copy), News::AnotherProject) => {
                self.waiting = None;
                self.copying.clear();
                self.song.lock().phase = Phase::Hold(ANOTHER.into());
            }
            (Some(Waiting::Copy), News::Failed(why)) => {
                self.waiting = None;
                self.copy_failed(&why, now);
            }
            (_, end) => {
                self.waiting = None;
                self.load_ended(end, now);
            }
        }
    }

    fn copy_failed(&mut self, why: &str, now: Instant) {
        self.copy_again();
        self.retry = Some(now + (RETRY_FAILED * (1 << self.failed.min(5))).min(RETRY_AT_MOST));
        self.failed += 1;
        self.song.say(format!("The song's copy is old, the DN2's project could not be copied: {why}"));
    }

    fn load_ended(&mut self, end: News, now: Instant) {
        let mut s = self.song.lock();
        let hold = |w: String| Phase::Hold(w);
        s.line.clear();
        s.phase = match end {
            News::Loaded { same: true, snapshot, missing } => {
                (s.dirty, s.copied, s.after_load) = (false, Some(now), true);
                // the next copy has not got it either: the song's own project goes to the snapshots first
                s.keep_old = missing.is_some();
                s.line = match (snapshot, missing) {
                    (_, Some(m)) => format!("The song's project is loaded, but {m}."),
                    (None, None) => "The DN2 has the song's project.".into(),
                    (Some(_), None) => "The song's project is loaded. What the DN2 held before is under SNAPSHOTS.".into(),
                };
                Phase::Follow
            }
            News::Loaded { same: false, .. } => hold("The project was loaded, and the DN2 changed some of it afterwards. What the DN2 held before is under SNAPSHOTS.".into()),
            News::Cancelled { .. } => hold("NO was answered on the DN2: it keeps its project and the song keeps its own.".into()),
            News::AnotherProject => hold(ANOTHER.into()),
            News::WouldCut => Phase::Ask,
            News::Failed(why) => hold(format!("The song's project was not loaded: {why}")),
            other => hold(format!("unexpected answer: {other:?}")),
        };
    }

    /// The copy becomes the song's project.
    fn take(&mut self, file: &Path, now: Instant) -> Result<(), String> {
        let new = Project::from_inner(std::fs::read(file).map_err(|e| e.to_string())?).map_err(|e| e.to_string())?;
        let (old, keep) = {
            let s = self.song.lock();
            if s.given != self.given || s.phase != Phase::Follow {
                self.copying.clear();
                return Ok(()); // the host gave this instance a song meanwhile
            }
            (s.project.clone(), s.keep_old)
        };
        let old = STANDARD.decode(old).ok().and_then(|b| Project::from_inner(b).ok());
        if let Some(old) = old.filter(|o| keep || o.name() != new.name() || (!o.trailers().is_empty() && new.trailers().is_empty())) {
            write_file(&self.data.join("snapshots"), &format!("{}-from-the-song.dn2r", new_rev(0) / 1_000_000), old.inner())?;
        }
        self.failed = 0;
        for (rev, _) in &self.copying {
            write_file(&self.songs(), &rev_file(*rev), new.inner())?;
        }
        self.copying.clear();
        let mut s = self.song.lock();
        if s.given != self.given {
            return Ok(());
        }
        s.project = STANDARD.encode(new.inner());
        (s.copied, s.keep_old) = (Some(now), false);
        s.line = format!("The song has the DN2's project \"{}\".", new.name());
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const GET: &[u8] = include_bytes!("../../../testdata/recall_get.raw");

    struct Rig {
        song: Arc<Song>,
        d: Desk,
        t: Instant,
        dir: PathBuf,
    }

    impl Rig {
        fn new(tag: &str) -> Rig {
            let dir = std::env::temp_dir().join(format!("dn2plug-song-{tag}-{}", std::process::id()));
            let _ = std::fs::remove_dir_all(&dir);
            Rig::on(dir)
        }

        fn on(dir: PathBuf) -> Rig {
            let song = Arc::new(Song::default());
            Rig { d: Desk::new(song.clone(), dir.clone()), song, t: Instant::now(), dir }
        }

        fn copied(&mut self) {
            let f = write_file(&self.dir, "copy", project().inner()).unwrap();
            self.d.news(true, News::Copied { file: f }, self.t);
        }

        fn done(self) {
            let _ = std::fs::remove_dir_all(&self.dir);
        }
    }

    fn project() -> Project {
        Project::from_wire(GET).unwrap()
    }

    #[test]
    fn a_save_never_waits_and_its_late_copy_is_used_when_the_song_opens() {
        let mut r = Rig::new("save");
        assert_eq!(r.d.tick(r.t), None, "a new plugin asks the DN2 for nothing by itself");
        let saved = r.song.save();
        assert!(saved.ends_with(' '), "nothing copied yet");
        assert_eq!(r.d.tick(r.t), Some(Ask::Copy));
        r.copied();
        let dir = r.dir.clone();
        let mut opened = Rig::on(dir);
        opened.song.load(&saved);
        let Some(Ask::Load { file, cut_ok: false }) = opened.d.tick(r.t) else { panic!("no recall") };
        assert_eq!(std::fs::read(file).unwrap(), project().inner());
        // the next save holds the project itself: good on another Mac
        let saved = r.song.save();
        let mut elsewhere = Rig::new("elsewhere");
        elsewhere.song.load(&saved);
        assert!(matches!(elsewhere.d.tick(r.t), Some(Ask::Load { .. })));
        elsewhere.done();
        r.done();
    }

    #[test]
    fn undo_and_later_states_load_nothing() {
        let mut r = Rig::new("undo");
        let mine = r.song.save();
        r.d.tick(r.t);
        r.copied();
        r.song.load(&mine);
        assert_eq!(r.song.phase(), Phase::Follow, "our own state coming back");
        let mut o = Rig::new("undo2");
        o.song.load(&r.song.save());
        assert!(matches!(o.d.tick(o.t), Some(Ask::Load { .. })));
        o.d.news(true, News::Loaded { same: true, snapshot: None, missing: None }, o.t);
        o.song.load(&format!("{:016x} other", 5));
        assert_eq!(o.song.phase(), Phase::Follow, "only the first state is a song being opened");
        o.done();
        r.done();
    }

    #[test]
    fn a_no_keeps_both_projects_until_the_person_chooses() {
        let mut r = Rig::new("no");
        let state = format!("{:016x} {}", 7, STANDARD.encode(project().inner()));
        r.song.load(&state);
        assert!(r.d.tick(r.t).is_some());
        r.d.news(true, News::Cancelled { snapshot: "/x".into() }, r.t);
        r.song.changed();
        assert_eq!(r.song.save(), state, "the song keeps its own");
        assert_eq!(r.d.tick(r.t), None, "and nothing is copied over it");
        r.song.answer(Answer::TakeDn2);
        assert_eq!(r.d.tick(r.t), Some(Ask::Copy));
        r.copied();
        assert_eq!(std::fs::read_dir(r.dir.join("snapshots")).unwrap().count(), 1, "the song's old project is kept");
        r.done();
    }

    #[test]
    fn what_this_dn2_lacks_is_said_and_stays_in_the_snapshots() {
        let mut r = Rig::new("missing");
        r.song.load(&format!("{:016x} {}", 7, STANDARD.encode(project().inner())));
        r.d.tick(r.t);
        r.d.news(true, News::Loaded { same: true, snapshot: Some("/x".into()), missing: Some("2 samples are not on this DN2".into()) }, r.t);
        assert_eq!((r.song.phase(), r.song.line()), (Phase::Follow, "The song's project is loaded, but 2 samples are not on this DN2.".into()));
        r.song.changed();
        r.song.save();
        assert_eq!(r.d.tick(r.t + GAP), Some(Ask::Copy));
        r.copied();
        assert_eq!(std::fs::read_dir(r.dir.join("snapshots")).unwrap().count(), 1, "the song's own project is kept");
        r.done();
    }

    #[test]
    fn data_this_dn2_does_not_take_needs_a_yes() {
        let mut r = Rig::new("cut");
        r.song.load(&format!("{:016x} {}", 7, STANDARD.encode(project().inner())));
        r.d.tick(r.t);
        r.d.news(true, News::WouldCut, r.t);
        assert_eq!((r.song.phase(), r.d.tick(r.t)), (Phase::Ask, None));
        r.song.answer(Answer::Yes);
        assert!(matches!(r.d.tick(r.t), Some(Ask::Load { cut_ok: true, .. })));
        r.done();
    }

    #[test]
    fn a_recall_waits_for_the_host_to_stop_and_a_copy_follows_a_stop() {
        let mut r = Rig::new("play");
        r.song.load(&format!("{:016x} {}", 7, STANDARD.encode(project().inner())));
        r.song.playing.store(true, Relaxed);
        assert_eq!(r.d.tick(r.t), None);
        r.song.playing.store(false, Relaxed);
        assert!(r.d.tick(r.t).is_some());
        r.d.news(true, News::Loaded { same: true, snapshot: None, missing: None }, r.t);
        assert_eq!(r.d.tick(r.t), None);
        r.song.playing.store(true, Relaxed);
        r.song.changed();
        assert_eq!(r.d.tick(r.t), None, "not while it plays");
        r.song.playing.store(false, Relaxed);
        assert_eq!(r.d.tick(r.t), Some(Ask::Copy));
        r.done();
    }

    #[test]
    fn a_failed_or_refused_copy_is_tried_again_for_the_same_save() {
        let mut r = Rig::new("retry");
        let saved = r.song.save();
        assert_eq!(r.d.tick(r.t), Some(Ask::Copy));
        r.d.news(true, News::Busy, r.t);
        assert_eq!(r.d.tick(r.t), None);
        assert_eq!(r.d.tick(r.t + RETRY_BUSY), Some(Ask::Copy));
        r.d.news(true, News::Failed("x".into()), r.t);
        assert_eq!(r.d.tick(r.t + RETRY_FAILED), Some(Ask::Copy));
        r.d.news(true, News::Failed("x".into()), r.t);
        assert_eq!(r.d.tick(r.t + RETRY_FAILED), None, "longer after the second failure");
        r.d.interrupted();
        assert_eq!(r.d.tick(r.t), Some(Ask::Copy));
        r.copied();
        let rev = saved.split(' ').next().unwrap();
        assert!(r.dir.join("songs").join(format!("{rev}.dn2r")).exists());
        r.song.save();
        assert_eq!(r.d.tick(r.t), None, "not twice in a row");
        assert!(r.d.tick(r.t + GAP).is_some(), "a save gets a copy without any change seen");
        r.d.news(true, News::Off, r.t);
        r.song.save();
        assert_eq!(r.d.tick(r.t + RETRY_FAILED), None, "switched off: no more asking");
        r.done();
    }

    #[test]
    fn damaged_songs_and_duplicates_load_nothing() {
        let mut r = Rig::new("bad");
        let state = format!("{:016x} {}", 7, STANDARD.encode(&project().inner()[..900]));
        r.song.load(&state);
        assert_eq!(r.d.tick(r.t), None);
        assert!(matches!(r.song.phase(), Phase::Hold(w) if w.contains("damaged")));
        assert_eq!(r.song.save(), state, "kept as it is");
        let mut two = Rig::new("dup");
        two.song.load(&format!("{:016x} {}", 7, STANDARD.encode(project().inner())));
        two.d.second_instance(two.t);
        assert_eq!(two.song.phase(), Phase::Load { cut_ok: false }, "the closing song may still hold the DN2");
        two.d.second_instance(two.t + DUPLICATE_AFTER);
        assert!(matches!(two.song.phase(), Phase::Hold(_)));
        two.done();
        r.done();
    }

    #[test]
    fn a_song_given_during_a_copy_is_not_overwritten() {
        let mut r = Rig::new("race");
        r.song.load("0000000000000000 ");
        r.song.save();
        assert_eq!(r.d.tick(r.t), Some(Ask::Copy));
        let mut image = project().image().to_vec();
        image[0xae_02ec] ^= 1;
        let theirs = Project::from_image(&image).unwrap();
        let state = format!("{:016x} {}", 7, STANDARD.encode(theirs.inner()));
        r.song.load(&state);
        r.copied();
        assert_eq!(r.song.save(), state, "the empty first state did not count, and the copy is dropped");
        let Some(Ask::Load { file, .. }) = r.d.tick(r.t) else { panic!("no recall") };
        assert_eq!(std::fs::read(file).unwrap(), theirs.inner());
        r.done();
    }

    #[test]
    fn a_save_without_the_dn2_is_not_filled_in_later() {
        let mut r = Rig::new("late");
        let (a, b) = (r.song.save(), r.song.save());
        assert_eq!(a, b, "one revision until the copy starts");
        let later = Instant::now() + DUE_FOR;
        assert_eq!(r.d.tick(later), None);
        r.done();
    }

    #[test]
    fn a_failed_copy_after_a_stop_is_tried_again_and_waiting_can_be_stopped() {
        let mut r = Rig::new("stop");
        r.song.changed();
        r.song.playing.store(true, Relaxed);
        r.d.tick(r.t);
        r.song.playing.store(false, Relaxed);
        assert_eq!(r.d.tick(r.t), Some(Ask::Copy));
        r.d.news(true, News::Busy, r.t);
        assert_eq!(r.d.tick(r.t + RETRY_BUSY), Some(Ask::Copy));
        r.copied();
        let mut w = Rig::new("stop2");
        w.song.load(&r.song.save().replacen("0000000000000000", "0000000000000007", 1));
        w.d.tick(w.t);
        w.song.answer(Answer::Stop);
        assert_eq!(w.d.tick(w.t), None, "nobody is asked anything yet");
        w.d.news(true, News::Asking, w.t);
        assert!(w.song.asking());
        w.song.answer(Answer::Stop);
        assert_eq!(w.d.tick(w.t), Some(Ask::Cancel));
        w.d.news(true, News::Failed("stopped".into()), w.t);
        assert!(matches!(w.song.phase(), Phase::Hold(_)) && !w.song.asking());
        w.done();
        r.done();
    }

    #[test]
    fn a_host_that_closes_right_after_a_save_still_gets_the_copy() {
        let mut r = Rig::new("close");
        r.song.save();
        assert_eq!(r.d.tick(r.t), Some(Ask::Copy));
        r.copied();
        assert_eq!(r.d.leaving(), None, "nothing waits");
        let saved = r.song.save();
        assert_eq!(r.d.tick(r.t), None, "too soon after the last one");
        assert_eq!(r.d.leaving(), Some(Ask::Copy));
        let rev = saved.split(' ').next().unwrap();
        assert_eq!(r.d.copy_into(), Some(r.dir.join("songs").join(format!("{rev}.dn2r"))));
        r.done();
    }

    #[test]
    fn a_no_to_missing_lamps_keeps_the_songs_project() {
        let mut r = Rig::new("lamps");
        let state = format!("{:016x} {}", 7, STANDARD.encode(project().inner()));
        r.song.load(&state);
        assert!(!r.song.after_load());
        r.d.tick(r.t);
        r.d.news(true, News::Loaded { same: true, snapshot: Some("/x".into()), missing: None }, r.t);
        assert!(r.song.after_load(), "the next copy asks the DN2 about its box");
        r.song.save();
        assert_eq!(r.d.tick(r.t + GAP), Some(Ask::Copy));
        r.d.news(true, News::AnotherProject, r.t);
        assert!(matches!(r.song.phase(), Phase::Hold(_)));
        assert!(r.song.save().ends_with(&STANDARD.encode(project().inner())), "the song keeps its own");
        assert_eq!(r.d.tick(r.t + 2 * GAP), None, "and nothing is copied over it");
        r.song.answer(Answer::TakeDn2);
        assert!(!r.song.after_load(), "chosen: the box no longer counts");
        assert_eq!(r.d.tick(r.t + 2 * GAP), Some(Ask::Copy));
        r.done();
    }

    #[test]
    fn the_apps_recall_is_a_change_not_this_songs_recall() {
        let mut r = Rig::new("app");
        r.song.load(&format!("{:016x} {}", 7, STANDARD.encode(project().inner())));
        r.d.news(false, News::Loaded { same: true, snapshot: None, missing: None }, r.t);
        assert_eq!(r.song.phase(), Phase::Load { cut_ok: false });
        r.done();
    }
}

#[cfg(test)]
mod host_dirty_tests {
    use super::*;

    #[test]
    fn a_dn2_change_tells_the_host_once_a_second_at_most() {
        let s = Song::default();
        let mut last = f64::NEG_INFINITY;
        assert!(!s.take_host_dirty(0.0, &mut last), "nothing changed");
        s.changed();
        assert!(s.take_host_dirty(0.1, &mut last), "a change is told");
        assert!(!s.take_host_dirty(0.2, &mut last), "told once");
        s.changed();
        assert!(!s.take_host_dirty(0.5, &mut last), "not again within a second");
        assert!(s.take_host_dirty(1.2, &mut last), "the change in between is told after the second");
        assert!(!s.take_host_dirty(5.0, &mut last));
    }
}
