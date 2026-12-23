//! DN2: the Digitone II's 21 stereo buses (T1..T16, IN, DELAY, REVERB, CHORUS, MAIN) as one plugin with 21 stereo
//! outputs (all 42 channels) and a routing matrix for hosts that use only 16 (Live) (VST plan, stage 2; design/vst-plugin.md). The audio comes from dn2d's shared ring
//! (crates/dn2d). The song holds the DN2's project (`song`, Total Recall), copied and loaded by dn2d. The DN2 follows the
//! host's tempo, start and stop to the sample (`clock`, then `dn2d::follow`): no MIDI clock.

pub mod clock;
pub mod editor;
pub mod engine;
pub mod instance_lock;
pub mod kept;
pub mod link;
pub mod locate;
pub mod routing;
pub mod song;
pub mod status;
pub mod window;

use clock::{Clock, HostTime};
use dn2d::hostsync::Segment;
use engine::Engine;
use link::{AudioEnds, Feed, Link, LinkConfig, ToAudio};
use kept::{Strips, StripsField};
use nice_plug::prelude::*;
use nice_plug_egui::EguiEditor;
use routing::{read_routes, Route, OUTPUTS, OUTPUT_NAMES, SOURCES};
use song::SongField;
use status::Status;
use window::{Screens, Window};
use std::sync::atomic::Ordering::Relaxed;
use std::sync::Arc;

/// Default allowance for gaps in the USB delivery: the app monitor's default (it absorbs the 33 ms worst gap
/// measured on 2026-12-17). Lower it for less latency; underruns show in the editor.
pub const DEFAULT_SAFETY_MS: i32 = 32;

const AUX_PORTS: [std::num::NonZeroU32; OUTPUTS - 1] = [new_nonzero_u32(2); OUTPUTS - 1];
const AUX_NAMES: [&str; OUTPUTS - 1] = {
    let mut a = [""; OUTPUTS - 1];
    let mut i = 0;
    while i < OUTPUTS - 1 {
        a[i] = OUTPUT_NAMES[i + 1];
        i += 1;
    }
    a
};

#[derive(Params)]
pub struct Dn2Params {
    /// The strips' mutes, solos and level, the chosen track.
    #[persist = "strips"]
    pub strips: StripsField,
    /// The DN2's project.
    #[persist = "dn2-project"]
    pub song: SongField,
    /// Gap allowance (ms) in the ring's fill target; part of the latency reported.
    #[id = "safety"]
    pub safety_ms: IntParam,
    /// The DN2 takes the host's tempo, start and stop.
    #[id = "follow"]
    pub follow: BoolParam,
    /// The DN2 is told 36 ms ahead, part of the latency reported: a start lands on its first beat (else on the next bar).
    #[id = "tight"]
    pub tight: BoolParam,
    /// Moves the DN2 against the host's grid.
    #[id = "shift"]
    pub shift_ms: FloatParam,
    /// No sound: flipped by the VST3 wrapper when the host refuses `setDirty` (REAPER), so it asks to save after a
    /// change on the DN2 (nice-plug's DN2 patch, `DIRTY_PARAM_ID`).
    #[id = "changed"]
    pub changed: BoolParam,
    /// The routing matrix, one row per source: ids `out_1` (T1) .. `out_21` (MAIN).
    #[nested(array, group = "Routing")]
    pub routes: [Route; SOURCES],
}

/// "Tight starts": off by default (the User, 2026-12-20).
fn tight_param(on: bool) -> BoolParam {
    BoolParam::new("Tight starts", on).non_automatable()
}

impl Dn2Params {
    /// The same parameters with "Tight starts" set to `on` (tests; a host sets it through the parameter).
    pub fn with_tight(self, on: bool) -> Self {
        Dn2Params { tight: tight_param(on), ..self }
    }
}

impl Default for Dn2Params {
    fn default() -> Self {
        Dn2Params::new(dn2d::follow::Allow::current() != dn2d::follow::Allow::Off)
    }
}

impl Dn2Params {
    /// `follow`: the DN2 follows the host unless the song says otherwise.
    pub fn new(follow: bool) -> Self {
        Dn2Params {
            strips: StripsField::default(),
            song: SongField::default(),
            safety_ms: IntParam::new("Safety buffer", DEFAULT_SAFETY_MS, IntRange::Linear { min: 2, max: 100 }).with_unit(" ms").non_automatable(),
            follow: BoolParam::new("Follow the host", follow).non_automatable(),
            tight: tight_param(false),
            changed: BoolParam::new("DN2 changed", false).hide().non_automatable(),
            shift_ms: FloatParam::new("Shift", 0.0, FloatRange::Linear { min: -20.0, max: 20.0 }).with_step_size(0.01).with_unit(" ms").non_automatable(),
            routes: std::array::from_fn(Route::new),
        }
    }
}

pub struct Dn2Plug {
    params: Arc<Dn2Params>,
    status: Arc<Status>,
    window: Arc<Window>,
    /// `None` = `LinkConfig::from_env()` at the first initialize (tests give their own).
    link_cfg: Option<LinkConfig>,
    link: Option<Link>,
    ends: Option<AudioEnds>,
    engine: Option<Engine>,
    feed: Option<Feed>,
    clock: Clock,
    host: Option<HostTime>,
    /// The latency the host was told last.
    told: u32,
    /// When the host last heard that the project changed (seconds since `born`), and the clock's start.
    dirty_told: f64,
    born: std::time::Instant,
    /// A reader the full back queue could not take yet (never dropped on the audio thread).
    spare: Option<Feed>,
    /// Overruns and lost frames of readers already handed back.
    overruns_before: (u64, u64),
}

impl Default for Dn2Plug {
    fn default() -> Self {
        Dn2Plug {
            params: Arc::new(Dn2Params::default()),
            status: Arc::new(Status::default()),
            window: Arc::new(Window::default()),
            link_cfg: None,
            link: None,
            ends: None,
            engine: None,
            feed: None,
            clock: Clock::new(dn2d::shm::host_ticks()),
            host: None,
            told: 0,
            dirty_told: f64::NEG_INFINITY,
            born: std::time::Instant::now(),
            spare: None,
            overruns_before: (0, 0),
        }
    }
}

impl Dn2Plug {
    /// A plugin that links to dn2d as `cfg` says (tests: a dn2d with a fake DN2 in a test directory).
    pub fn with_link_config(cfg: LinkConfig) -> Dn2Plug {
        Dn2Plug { params: Arc::new(Dn2Params::new(cfg.follow)), link_cfg: Some(cfg), ..Dn2Plug::default() }
    }

    /// `with_link_config`, with these parameters.
    pub fn with_params(cfg: LinkConfig, params: Dn2Params) -> Dn2Plug {
        Dn2Plug { params: Arc::new(params), link_cfg: Some(cfg), ..Dn2Plug::default() }
    }

    pub fn status(&self) -> Arc<Status> {
        self.status.clone()
    }

    pub fn strips(&self) -> Arc<Strips> {
        self.params.strips.0.clone()
    }

    pub fn params_arc(&self) -> Arc<Dn2Params> {
        self.params.clone()
    }

    /// Prepare for `rate` / `max_block` and start the link: the part of `initialize` that needs no host context.
    /// Returns the latency to report. Allocates: not for the audio thread.
    pub fn prepare(&mut self, rate: f32, max_block: u32) -> u32 {
        let safety = self.params.safety_ms.value().max(0) as u32;
        let engine = Engine::new(rate as f64, max_block as usize, safety);
        let latency = engine.latency_samples() + self.ahead_samples(rate as f64);
        self.told = latency;
        self.engine = Some(engine);
        self.status.host_rate.store(rate.round() as u32, Relaxed);
        self.status.max_block.store(max_block, Relaxed);
        self.status.latency_samples.store(latency, Relaxed);
        self.status.active.store(true, Relaxed);
        if self.link.is_none() {
            let cfg = self.link_cfg.clone().unwrap_or_else(LinkConfig::from_env);
            match Link::start(cfg, self.status.clone(), self.params.song.0.clone(), self.window.clone()) {
                Ok((l, ends)) => {
                    self.link = Some(l);
                    self.ends = Some(ends);
                }
                Err(e) => self.status.set_error(&e),
            }
        }
        latency
    }

    /// What following the host adds to the latency.
    fn ahead_samples(&self, host_rate: f64) -> u32 {
        if self.params.follow.value() && self.params.tight.value() { (clock::AHEAD_FRAMES * host_rate / engine::IN_RATE).round() as u32 } else { 0 }
    }

    /// The host's transport at the start of the block that `render` makes next. `None`: the host does not say, or this is
    /// no playing in real time.
    pub fn at(&mut self, host: Option<HostTime>) {
        self.host = host;
    }

    /// Tell dn2d where in the song the block just rendered is. `played`: the ring frame of its first sample, `None` while the
    /// audio is interrupted: the song's count goes on then, so that its end is no jump. Real-time safe.
    fn tell_song(&mut self, n: usize, played: Option<f64>) {
        let (Some(feed), Some(engine)) = (&self.feed, &self.engine) else { return };
        let r = feed.sync.report();
        self.status.trip.store(r.round_trip, Relaxed);
        self.status.may_follow.store(r.allowed, Relaxed);
        self.status.trip_measured.store(r.measured, Relaxed);
        self.status.following.store(r.playing, Relaxed);
        self.status.late_starts.store(r.late_starts, Relaxed);
        if !self.params.follow.value() {
            feed.sync.push(&Segment::default()); // tempo 0: let go
            return;
        }
        let Some(host) = self.host else { return };
        let ratio = engine::IN_RATE / engine.host_rate();
        // the host puts what we play now `told` samples earlier in the song
        let frame = played.unwrap_or(0.0) + self.told as f64 * ratio + self.params.shift_ms.value() as f64 * engine::IN_RATE / 1000.0;
        let segment = self.clock.block(&host, n, frame, ratio, engine.host_rate());
        let jump = self.clock.loop_ahead(&host, frame, ratio, engine.host_rate());
        if played.is_some() {
            feed.sync.push(&segment);
            if let Some(j) = jump {
                feed.sync.push(&j);
            }
        }
    }

    /// Take what the link sent: a new reader (dn2d (re)started) or a stop. Real-time safe.
    fn take_link_messages(&mut self) {
        let Some(ends) = self.ends.as_mut() else { return };
        if let Some(s) = self.spare.take() {
            if let Err(rtrb::PushError::Full(s)) = ends.to_link.push(s) {
                self.spare = Some(s);
            }
        }
        while let Ok(msg) = ends.from_link.pop() {
            let old = match msg {
                ToAudio::Reader(r) => self.feed.replace(r),
                ToAudio::Stop => self.feed.take(),
            };
            if let Some(old) = old {
                self.overruns_before.0 += old.ring.overruns;
                self.overruns_before.1 += old.ring.lost_frames;
                if let Err(rtrb::PushError::Full(old)) = ends.to_link.push(old) {
                    self.spare = Some(old);
                }
            }
            if let Some(e) = self.engine.as_mut() {
                e.restart();
            }
        }
    }

    /// The audio callback's work: `n` frames into every output port. Returns a new latency to report (the safety
    /// buffer changed). Real-time safe.
    pub fn render(&mut self, outs: &mut impl Outputs, n: usize) -> Option<u32> {
        self.take_link_messages();
        let ahead = self.engine.as_ref().map_or(0, |e| self.ahead_samples(e.host_rate()));
        let mut new_latency = None;
        let Some(engine) = self.engine.as_mut() else {
            zero(outs, 0, n);
            return None;
        };
        let safety = self.params.safety_ms.value().max(0) as u32;
        if safety != engine.safety_ms() {
            engine.set_safety_ms(safety);
        }
        let l = engine.latency_samples() + ahead;
        if l != self.told {
            self.told = l;
            self.status.latency_samples.store(l, Relaxed);
            new_latency = Some(l);
        }
        let Some(reader) = self.feed.as_mut().map(|f| &mut f.ring) else {
            zero(outs, 0, n);
            self.status.running.store(false, Relaxed);
            return new_latency;
        };
        let routes = read_routes(&self.params.routes);
        let strips = &self.params.strips.0;
        let mix = strips.mix.snapshot();
        let mut off = 0;
        let mut first = None;
        while off < n {
            let m = (n - off).min(engine.max_block());
            engine.render(reader, &routes, &mix, &strips.meters, m);
            first = first.or(engine.played().map(|f| (f, off)));
            for port in 0..OUTPUTS {
                for ch in 0..2 {
                    if let Some(d) = outs.channel(port, ch).and_then(|d| d.get_mut(off..off + m)) {
                        d.copy_from_slice(engine.output(port, ch, m));
                    }
                }
            }
            off += m;
        }
        let st = &self.status;
        st.running.store(engine.is_running(), Relaxed);
        st.underruns.store(engine.stats.underruns, Relaxed);
        st.backlogs.store(engine.stats.backlogs, Relaxed);
        st.overruns.store(self.overruns_before.0 + reader.overruns, Relaxed);
        st.lost_frames.store(self.overruns_before.1 + reader.lost_frames, Relaxed);
        let ratio = engine::IN_RATE / engine.host_rate();
        self.tell_song(n, first.map(|(f, off)| f - off as f64 * ratio));
        new_latency
    }
}

/// The plugin's output ports as channel slices (the host's buffers, or the tests' vectors).
pub trait Outputs {
    /// Channel `ch` (0 = left, 1 = right) of output port `port` (0 = Out 1, the main port), if the host gave it.
    fn channel(&mut self, port: usize, ch: usize) -> Option<&mut [f32]>;
}

/// The host's main buffer (Out 1) and auxiliary outputs (Out 2..21).
struct HostOutputs<'x, 'a, 'b> {
    main: &'x mut Buffer<'a>,
    aux: &'x mut AuxiliaryBuffers<'b>,
}

impl Outputs for HostOutputs<'_, '_, '_> {
    fn channel(&mut self, port: usize, ch: usize) -> Option<&mut [f32]> {
        if port == 0 {
            self.main.as_slice().get_mut(ch).map(|s| &mut **s)
        } else {
            self.aux.outputs.get_mut(port - 1)?.as_slice().get_mut(ch).map(|s| &mut **s)
        }
    }
}

/// Tests: `v[port][ch]`.
impl Outputs for Vec<Vec<Vec<f32>>> {
    fn channel(&mut self, port: usize, ch: usize) -> Option<&mut [f32]> {
        self.get_mut(port)?.get_mut(ch).map(|v| v.as_mut_slice())
    }
}

fn zero(outs: &mut impl Outputs, off: usize, n: usize) {
    for port in 0..OUTPUTS {
        for ch in 0..2 {
            if let Some(d) = outs.channel(port, ch).and_then(|d| d.get_mut(off..n)) {
                d.fill(0.0);
            }
        }
    }
}

impl Plugin for Dn2Plug {
    /// The name hosts show. The ids below are from before it ("DN2" until 2026-12-19) and stay: songs find the plugin by them.
    const NAME: &'static str = "Wishes";
    const VENDOR: &'static str = "w0ts";
    const URL: &'static str = "https://github.com/w0ts";
    const EMAIL: &'static str = "";
    /// The Wishes release it is packaged for (packaging/), else the crate's own.
    const VERSION: &'static str = match option_env!("WISHES_VERSION") {
        Some(v) => v,
        None => env!("CARGO_PKG_VERSION"),
    };

    const AUDIO_IO_LAYOUTS: &'static [AudioIOLayout] = &[AudioIOLayout {
        main_input_channels: None,
        main_output_channels: NonZeroU32::new(2),
        aux_input_ports: &[],
        aux_output_ports: &AUX_PORTS,
        names: PortNames { layout: Some("DN2 21 x stereo"), main_input: None, main_output: Some("Out 1"), aux_inputs: &[], aux_outputs: &AUX_NAMES },
    }];

    // Notes are accepted (so every host files it as an instrument) and ignored.
    const MIDI_INPUT: MidiConfig = MidiConfig::Basic;
    const MIDI_OUTPUT: MidiConfig = MidiConfig::None;
    const SAMPLE_ACCURATE_AUTOMATION: bool = false;

    type Editor = EguiEditor<Screens>;
    type SysExMessage = ();
    type BackgroundTask = ();

    fn params(&self) -> Arc<dyn Params> {
        self.params.clone()
    }

    fn editor(&mut self, _async_executor: AsyncExecutor<Self>) -> Option<Self::Editor> {
        window::create(self.window.clone(), self.params.clone(), self.status.clone(), self.strips())
    }

    fn activate(&mut self, _layout: &AudioIOLayout, buffer_config: &BufferConfig, context: &mut impl ActivateContext<Self>) -> bool {
        self.params.song.0.offline.store(buffer_config.process_mode == ProcessMode::Offline, Relaxed);
        self.params.song.0.follows.store(self.params.follow.value(), Relaxed);
        let latency = self.prepare(buffer_config.sample_rate, buffer_config.max_buffer_size);
        context.set_latency_samples(latency);
        true
    }

    fn reset(&mut self) {
        if let Some(e) = self.engine.as_mut() {
            e.restart();
        }
    }

    fn deactivate(&mut self) {
        self.status.active.store(false, Relaxed);
        self.params.song.0.playing.store(false, Relaxed); // no process call will say so
        self.status.running.store(false, Relaxed);
    }

    fn process(&mut self, buffer: &mut Buffer, aux: &mut AuxiliaryBuffers, context: &mut impl ProcessContext<Self>) -> ProcessStatus {
        let t = context.transport();
        self.params.song.0.playing.store(t.playing, Relaxed);
        self.params.song.0.follows.store(self.params.follow.value(), Relaxed);
        let live = !self.params.song.0.offline.load(Relaxed);
        let host = t.tempo.zip(t.pos_beats()).filter(|_| live).map(|(bpm, beats)| HostTime {
            playing: t.playing,
            bpm,
            beats,
            bar_start: t.bar_start_pos_beats(),
            signature: t.time_sig_numerator.zip(t.time_sig_denominator).unwrap_or((4, 4)),
            loop_beats: t.loop_range_beats(),
        });
        self.at(host);
        let n = buffer.samples();
        if let Some(l) = self.render(&mut HostOutputs { main: buffer, aux }, n) {
            context.set_latency_samples(l);
        }
        // the DN2 changed: the host marks its project as changed and asks to save it (nice-plug's DN2 patch)
        if self.params.song.0.take_host_dirty(self.born.elapsed().as_secs_f64(), &mut self.dirty_told) {
            context.mark_state_dirty();
        }
        ProcessStatus::KeepAlive
    }
}

impl ClapPlugin for Dn2Plug {
    const CLAP_ID: &'static str = "com.github.w0ts.dn2";
    const CLAP_DESCRIPTION: Option<&'static str> = Some("The Digitone II's 21 stereo buses over USB, through dn2d");
    const CLAP_MANUAL_URL: Option<&'static str> = None;
    const CLAP_SUPPORT_URL: Option<&'static str> = None;
    const CLAP_FEATURES: &'static [ClapFeature] = &[ClapFeature::Instrument, ClapFeature::Stereo];
}

impl Vst3Plugin for Dn2Plug {
    /// Ours: "w0tsDN2plugVST3!".
    const VST3_CLASS_ID: [u8; 16] = *b"w0tsDN2plugVST3!";
    const VST3_SUBCATEGORIES: &'static [Vst3SubCategory] = &[Vst3SubCategory::Instrument, Vst3SubCategory::Stereo];
}

nice_export_clap!(Dn2Plug);
nice_export_vst3!(Dn2Plug);
