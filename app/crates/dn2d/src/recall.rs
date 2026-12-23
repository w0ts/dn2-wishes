// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Total Recall inside dn2d: the one place that copies the DN2's project or loads one, for every client (the app's
//! snapshots, the plugin's song state). One job at a time. A load first copies the DN2's current project into the
//! snapshot folder: no snapshot, no recall. The same project already there: nothing is sent. Before a load the firmware is
//! asked whether it takes its own data back with the project (`firmware.rs`); if not, that data is cut off, with a yes.
//! Every copy is stored with the firmware it was made on (`obclient::recall::Made`): a stock DN2 loads only copies made on
//! stock (the User, 2026-12-21: "wishes can load stock, and stock cannot load wishes").

use crate::firmware::{Firmware, Kind, Told};
use obclient::recall::{Made, Project, Trailers};
use obclient::recall_job::{Copy, End, Next, Restore};
use obclient::recall_same::{follows, holds, wrong_samples};
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use wishmidi::recall::{Question, RecallStatus};

/// The firmware's answer takes milliseconds; stock's silence about four seconds (BUILDINFO twice, then HELLO three times).
/// Longer: as if it did not answer.
const FIRMWARE_LIMIT: Duration = Duration::from_secs(8);
/// What the host or the app shows when a copy made on Wishes would go to a stock DN2.
pub const WISHES_ON_STOCK: &str = "this project's DN2 state was saved with Wishes; this DN2 runs stock firmware";
/// The same when the firmware could not be told (its MIDI port taken).
pub const WISHES_ON_UNKNOWN: &str = "this project's DN2 state was saved with Wishes, and this DN2's firmware could not be told (is its MIDI port taken by another program?)";
/// How often the firmware is asked how the recall stands.
const STATUS_EVERY: Duration = Duration::from_secs(1);

/// What dn2d may do. The User, 2026-12-19: on with Wishes 2.0, off on Wishes 1.1.x (not tried there); 2026-12-21: on with
/// stock too, as in Fades. Whatever is allowed, a copy made on Wishes never goes to a stock DN2.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Allow {
    Off,
    Copy,
    CopyAndLoad,
    /// Both, on stock and where the firmware tells how its missing-lamps box ended (Wishes 2.0: only then a NO there is
    /// seen). Off on a Wishes that does not tell (1.1.x) and when the firmware cannot be told.
    ByFirmware,
}

impl Allow {
    /// `$DN2_RECALL`, else the file `~/Library/Application Support/Wishes/recall` (Live gives its plugins no
    /// environment): `copy` or `load` on any firmware, anything else is off. Neither: `ByFirmware`.
    pub fn current() -> Allow {
        let text = std::env::var("DN2_RECALL").ok().or_else(|| {
            std::fs::read_to_string(crate::sys::user_data().join(crate::paths::DATA).join("recall")).ok()
        });
        Allow::from_text(text.as_deref())
    }

    fn from_text(text: Option<&str>) -> Allow {
        match text.map(str::trim) {
            None => Allow::ByFirmware,
            Some("copy") => Allow::Copy,
            Some("load") => Allow::CopyAndLoad,
            _ => Allow::Off,
        }
    }
}

/// What every client is told. Files hold the inner layer (`Project::inner`); clients read them and keep their own copy.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum News {
    Copying,
    Loading,
    /// The DN2 shows its question: wait for the person. `Loading` comes again after a YES.
    Asking,
    Copied { file: PathBuf },
    /// The DN2 holds the project now. `same` = read back and equal; `snapshot` = what it held before
    /// (`None` = it already held this project, nothing was sent). `missing` = what the DN2 says did not arrive.
    Loaded { same: bool, snapshot: Option<PathBuf>, missing: Option<String> },
    Cancelled { snapshot: PathBuf },
    Failed(String),
    /// The DN2 went back to another project at its missing-lamps box (NO there, or a LOAD): nothing copied.
    AnotherProject,
    /// Not started: another copy or recall is running. Ask again later.
    Busy,
    /// Nothing copied or loaded: switched off, or not on this firmware (`Allow`: Wishes 1.1.x, a firmware not told).
    Off,
    /// Nothing loaded: the DN2 holds another project, and does not say that it takes all of this one (trailers; on
    /// Wishes 1.1.x also the inserts and the rest kept outside the image). Ask the person; with their yes, load again
    /// with `cut_ok`.
    WouldCut,
}

enum Job {
    /// Before a copy: which firmware, does it tell (`Allow::ByFirmware`)?
    Ask { after_load: bool, until: Instant },
    Copy { copy: Copy, after_load: bool },
    /// A copy after a load: does the DN2 still hold that project? Asked after the copy, so a NO during it counts too.
    Check { copied: Box<Project>, until: Instant },
    /// Before a load: does the firmware take trailers?
    Firmware { target: Box<Project>, cut_ok: bool, host_tempo: bool, until: Instant },
    /// The copy of the DN2's own project before a load.
    /// `recalls` = the firmware's count before.
    Snapshot { copy: Copy, target: Box<Project>, trailers: Trailers, cut_ok: bool, host_tempo: bool, recalls: u32 },
    Load { restore: Box<Restore>, snapshot: PathBuf, watch: Option<Watch> },
}

/// Following a load on a firmware that can say how it stands.
struct Watch {
    recalls: u32,
    last: Option<RecallStatus>,
    asking: bool,
    next: Instant,
}

impl Watch {
    /// What the DN2 says about this recall. The count tells it from the recall before.
    fn status(&self) -> Option<RecallStatus> {
        self.last.filter(|s| s.recalls != self.recalls)
    }
}

/// One step's result: bodies for the DN2 (in order, nothing between them) and news.
#[derive(Default)]
pub struct Out {
    pub send: Vec<Vec<u8>>,
    pub news: Vec<News>,
}

impl Out {
    fn news(n: News) -> Out {
        Out { send: Vec::new(), news: vec![n] }
    }
    fn failed(why: impl Into<String>) -> Out {
        Out::news(News::Failed(why.into()))
    }
}

/// A number from the environment, for tests on the DN2.
fn test_number(name: &str) -> Option<u64> {
    std::env::var(name).ok().and_then(|s| s.parse().ok())
}

pub struct Desk {
    allow: Allow,
    firmware: Box<dyn Firmware>,
    /// For copies handed to clients.
    exchange: PathBuf,
    snapshots: PathBuf,
    job: Option<Job>,
    /// The DN2 left in the middle of a load: what ends that session, sent when it is back.
    unsent: Vec<Vec<u8>>,
    seq: u8,
    files: u64,
    /// The firmware tells about its missing-lamps box: a copy after a load needs its answer.
    tells: bool,
    /// The recall whose box had ended with another project before the last load was asked for: old news.
    old_box: Option<u32>,
    /// The firmware, from its last answer; until the DN2 leaves.
    kind: Kind,
}

/// Write whole or not at all, readable by this user only.
pub fn write_file(dir: &Path, name: &str, data: &[u8]) -> Result<PathBuf, String> {
    use std::io::Write;
    let err = |e: std::io::Error| format!("{}: {e}", dir.join(name).display());
    std::fs::create_dir_all(dir).map_err(err)?;
    let (part, path) = (dir.join(format!("{name}.part")), dir.join(name));
    let mut f = crate::sys::private(std::fs::OpenOptions::new().write(true).create(true).truncate(true)).open(&part).map_err(err)?;
    f.write_all(data).and_then(|()| f.sync_all()).map_err(err)?;
    std::fs::rename(&part, &path).map_err(err)?;
    Ok(path)
}

/// A project's name as a file name.
fn safe_name(name: &str) -> String {
    let s: String = name.chars().map(|c| if c.is_ascii_alphanumeric() || c == '-' { c } else { '_' }).collect();
    if s.is_empty() { "unnamed".into() } else { s }
}

impl Desk {
    pub fn new(allow: Allow, exchange: PathBuf, snapshots: PathBuf, firmware: Box<dyn Firmware>) -> Desk {
        Desk { allow, firmware, exchange, snapshots, job: None, unsent: Vec::new(), seq: 0, files: 0, tells: false, old_box: None, kind: Kind::Unknown }
    }

    pub fn busy(&self) -> bool {
        self.job.is_some()
    }

    fn next_seq(&mut self) -> u8 {
        self.seq = self.seq.wrapping_add(16);
        self.seq
    }

    fn refuse(&self, need: Allow) -> Option<Out> {
        if self.allow < need {
            return Some(Out::news(News::Off));
        }
        self.job.is_some().then(|| Out::news(News::Busy))
    }

    pub fn copy(&mut self, after_load: bool, now: Instant) -> Out {
        if let Some(no) = self.refuse(Allow::Copy) {
            return no;
        }
        // the firmware is always asked once: the copy says what it was made on
        if self.kind == Kind::Unknown || (self.allow == Allow::ByFirmware && !self.tells && self.kind != Kind::Stock) {
            self.firmware.ask();
            self.job = Some(Job::Ask { after_load, until: now + FIRMWARE_LIMIT });
            return Out::news(News::Copying);
        }
        Out { send: self.start_copy(after_load, now), news: vec![News::Copying] }
    }

    fn start_copy(&mut self, after_load: bool, now: Instant) -> Vec<Vec<u8>> {
        let (mut copy, first) = Copy::start(self.next_seq(), now);
        copy.tries = test_number("DN2_RECALL_TRIES").map_or(copy.tries, |n| n as u32);
        self.job = Some(Job::Copy { copy, after_load });
        first.send
    }

    /// The firmware's answer, the default when it stays silent, `None` while waiting. `ByFirmware` asks again until `until`
    /// where it does not allow it yet: one lost answer must not switch this off.
    fn answer(&mut self, until: Instant, now: Instant) -> Option<Told> {
        let told = self.firmware.told();
        let enough = |t: &Told| self.allow != Allow::ByFirmware || t.kind == Kind::Stock || t.status.is_some_and(|s| s.lamps.is_some());
        if told.as_ref().is_some_and(enough) || now >= until {
            return Some(told.unwrap_or_default());
        }
        if told.is_some() {
            self.firmware.ask();
        }
        None
    }

    /// Why nothing happens on this firmware, if so. Keeps what it tells.
    fn not_here(&mut self, told: &Told) -> Option<Out> {
        let tells = told.status.is_some_and(|s| s.lamps.is_some());
        if self.tells && !tells && self.allow == Allow::ByFirmware {
            return Some(Out::failed("the DN2 did not answer"));
        }
        if told.kind != Kind::Unknown || !self.tells {
            self.kind = told.kind.clone();
        }
        if self.allow == Allow::ByFirmware && !tells && self.kind != Kind::Stock {
            return Some(Out::news(News::Off));
        }
        self.tells = tells;
        None
    }

    /// What a copy from this DN2 was made on. Signs of Wishes in the copy itself win over a firmware taken for stock.
    fn made(&self, p: &Project) -> Made {
        match &self.kind {
            Kind::Stock if !p.wishes_signs() => Made::Stock,
            Kind::Wishes { version } => Made::Wishes { version: version.clone() },
            _ => Made::Wishes { version: None },
        }
    }

    /// Why `target` must not go to this DN2, if so: a copy made on Wishes goes only to Wishes.
    fn not_for_this_dn2(&self, target: &Project) -> Option<&'static str> {
        match self.kind {
            Kind::Wishes { .. } => None,
            _ if target.loads_on_stock() => None,
            Kind::Stock => Some(WISHES_ON_STOCK),
            Kind::Unknown => Some(WISHES_ON_UNKNOWN),
        }
    }

    fn asked(&mut self, now: Instant) -> Out {
        let Some(Job::Ask { after_load, until }) = self.job else { return Out::default() };
        let Some(told) = self.answer(until, now) else { return Out::default() };
        self.job = None;
        if let Some(no) = self.not_here(&told) {
            return no;
        }
        Out { send: self.start_copy(after_load, now), news: Vec::new() }
    }

    /// Load the project stored in `file`. Everything is checked before the DN2 is asked anything.
    pub fn load(&mut self, file: &Path, cut_ok: bool, host_tempo: bool, now: Instant) -> Out {
        if let Some(no) = self.refuse(Allow::CopyAndLoad) {
            return no;
        }
        let target = match std::fs::read(file).map_err(|e| format!("{}: {e}", file.display())).and_then(|b| Project::from_inner(b).map_err(|e| e.to_string())) {
            Ok(p) => Box::new(p),
            Err(e) => return Out::failed(e),
        };
        self.firmware.ask();
        self.job = Some(Job::Firmware { target, cut_ok, host_tempo, until: now + FIRMWARE_LIMIT });
        Out::news(News::Copying)
    }

    /// The firmware answered, or did not in time: now the copy of what the DN2 holds.
    fn start_snapshot(&mut self, now: Instant) -> Out {
        let Some(Job::Firmware { until, .. }) = self.job else { return Out::default() };
        let Some(told) = self.answer(until, now) else { return Out::default() };
        let Some(Job::Firmware { target, cut_ok, host_tempo, .. }) = self.job.take() else { return Out::default() };
        if let Some(no) = self.not_here(&told) {
            return no;
        }
        if let Some(why) = self.not_for_this_dn2(&target) {
            crate::hub::log(&format!("recall: not loaded: {why}"));
            return Out::failed(why);
        }
        self.old_box = told.status.filter(RecallStatus::another_project).map(|s| s.recalls);
        let trailers = if told.takes_trailers { Trailers::Keep } else { Trailers::Cut };
        crate::hub::log(&format!("recall: the firmware {} its own data with a project", if told.takes_trailers { "takes" } else { "does not say that it takes" }));
        if let Err(e) = target.to_wire(trailers) {
            return Out::failed(match e {
                obclient::Error::Protocol(why) => why,
                e => e.to_string(),
            });
        }
        let (mut copy, first) = Copy::start(self.next_seq(), now);
        copy.tries = test_number("DN2_RECALL_TRIES").map_or(copy.tries, |n| n as u32);
        self.job = Some(Job::Snapshot { copy, target, trailers, cut_ok, host_tempo, recalls: told.status.map_or(0, |s| s.recalls) });
        Out { send: first.send, news: Vec::new() }
    }

    /// The copy is done: is it still the project that was loaded?
    fn check(&mut self, now: Instant) -> Out {
        let told = self.firmware.told();
        let Some(Job::Check { copied, until }) = self.job.take() else { return Out::default() };
        let status = told.as_ref().and_then(|t| t.status);
        match (&told, status) {
            (_, Some(s)) if s.another_project() && self.old_box != Some(s.recalls) => return Out::news(News::AnotherProject),
            (_, Some(s)) if s.lamps.is_some() || !self.tells => {}
            (Some(_), _) if !self.tells => {}
            _ if now >= until => return Out::failed("the DN2 did not say whether it still holds this project"),
            _ => {
                if told.is_some() {
                    self.firmware.ask();
                }
                self.job = Some(Job::Check { copied, until });
                return Out::default();
            }
        }
        self.hand_out(&copied)
    }

    fn hand_out(&mut self, copied: &Project) -> Out {
        self.files += 1;
        // clients read at once: two files are enough
        let copied = copied.with_made(&self.made(copied));
        match write_file(&self.exchange, &format!("copy-{}.dn2r", self.files % 2), copied.inner()) {
            Ok(file) => Out::news(News::Copied { file }),
            Err(e) => Out::failed(e),
        }
    }

    pub fn cancel(&mut self) -> Out {
        match self.job.take() {
            None => Out::default(),
            Some(Job::Load { mut restore, .. }) => Out { send: restore.cancel().send, news: vec![News::Failed("stopped".into())] },
            Some(_) => Out::failed("stopped"),
        }
    }

    /// The DN2 left. It may come back with another firmware.
    pub fn lost(&mut self) -> Out {
        (self.tells, self.old_box, self.kind) = (false, None, Kind::Unknown);
        match self.job.take() {
            None => Out::default(),
            Some(job) => {
                if let Job::Load { mut restore, .. } = job {
                    self.unsent = restore.cancel().send;
                }
                Out::failed("the DN2 left USB")
            }
        }
    }

    /// The DN2 is back.
    pub fn found(&mut self) -> Out {
        Out { send: std::mem::take(&mut self.unsent), news: Vec::new() }
    }

    pub fn on_body(&mut self, b: &[u8], now: Instant) -> Out {
        self.step(now, |j| match j {
            Job::Ask { .. } | Job::Firmware { .. } | Job::Check { .. } => Next::default(),
            Job::Copy { copy: c, .. } | Job::Snapshot { copy: c, .. } => c.on_body(b, now),
            Job::Load { restore, .. } => restore.on_body(b, now),
        })
    }

    pub fn tick(&mut self, now: Instant) -> Out {
        match self.job {
            None => {
                self.firmware.done();
                return Out::default();
            }
            Some(Job::Ask { .. }) => return self.asked(now),
            Some(Job::Firmware { .. }) => return self.start_snapshot(now),
            Some(Job::Check { .. }) => return self.check(now),
            _ => {}
        }
        // before the step: the last answer counts for a load that ends in it
        let asked = self.watch(now);
        let mut out = self.step(now, |j| match j {
            Job::Ask { .. } | Job::Firmware { .. } | Job::Check { .. } => Next::default(),
            Job::Copy { copy: c, .. } | Job::Snapshot { copy: c, .. } => c.tick(now),
            Job::Load { restore, .. } => restore.tick(now),
        });
        out.news.splice(0..0, asked);
        out
    }

    /// Ask the firmware how the load stands; news when its question opens or is answered.
    fn watch(&mut self, now: Instant) -> Option<News> {
        let Some(Job::Load { restore, watch: Some(w), .. }) = &mut self.job else { return None };
        let told = self.firmware.told().and_then(|t| t.status);
        w.last = told.or(w.last);
        if now >= w.next {
            w.next = now + STATUS_EVERY;
            self.firmware.ask();
        }
        let asking = match told {
            Some(s) => s.question == Question::Waits && restore.waiting(),
            None => w.asking && restore.waiting(),
        };
        if std::mem::replace(&mut w.asking, asking) == asking {
            return None;
        }
        Some(if asking { News::Asking } else { News::Loading })
    }

    fn step(&mut self, now: Instant, f: impl FnOnce(&mut Job) -> Next) -> Out {
        let Some(job) = self.job.as_mut() else { return Out::default() };
        let n = f(job);
        if let Some(note) = &n.note {
            let clock = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs_f64()).unwrap_or(0.0);
            crate::hub::log(&format!("recall: {note} (unix time {clock:.2})"));
        }
        let mut out = Out { send: n.send, news: Vec::new() };
        if let Some(end) = n.end {
            if let Some(job) = self.job.take() {
                let more = self.finish(job, end, now);
                out.send.extend(more.send);
                out.news.extend(more.news);
            }
        }
        out
    }

    fn finish(&mut self, job: Job, end: End, now: Instant) -> Out {
        if let (Job::Copy { copy: c, .. } | Job::Snapshot { copy: c, .. }, End::Copied(p)) = (&job, &end) {
            crate::hub::log(&format!("recall: asked {} time(s), {} B on the wire, {} B packed once, {} B image", c.asked, c.wire_len, p.inner().len(), p.image().len()));
        }
        match (job, end) {
            (_, End::Failed(why)) => Out::failed(why),
            (_, End::Copied(p)) if p.incomplete() => Out::failed("the DN2 could not add its inserts, tuning and sound data to the copy (its screen says why)"),
            (Job::Copy { .. }, End::Copied(p)) if p.no_way_back().is_some() => Out::failed(p.no_way_back().unwrap_or_default()),
            (Job::Copy { after_load: false, .. }, End::Copied(p)) => self.hand_out(&p),
            (Job::Copy { .. }, End::Copied(p)) => {
                self.firmware.ask();
                self.job = Some(Job::Check { copied: p, until: now + FIRMWARE_LIMIT });
                Out::default()
            }
            (Job::Snapshot { target, trailers, cut_ok, host_tempo, recalls, .. }, End::Copied(held)) => {
                if holds(&held, &target, trailers, host_tempo) {
                    return Out::news(News::Loaded { same: true, snapshot: None, missing: None });
                }
                if trailers == Trailers::Cut && !cut_ok {
                    return Out::news(News::WouldCut);
                }
                self.after_snapshot(*held, *target, trailers, recalls, now)
            }
            (Job::Load { snapshot, restore, watch }, End::Restored { same, now }) => {
                let status = watch.and_then(|w| w.status());
                if status.is_some_and(|s| s.another_project()) {
                    return Out::news(News::AnotherProject);
                }
                // with samples missing their slots differ anyway: the count is said instead
                let samples = status.filter(|s| s.samples_missing == 0).and_then(|_| wrong_samples(&now, restore.project()));
                let same = same && samples.is_none();
                if !same {
                    let kept = write_file(&self.exchange, "read-back.dn2r", now.inner());
                    let why = [follows(&now, restore.project(), restore.trailers()), samples].into_iter().flatten().collect::<Vec<_>>().join("; ");
                    crate::hub::log(&format!("recall: read back: {why}; kept: {kept:?}"));
                }
                Out::news(News::Loaded { same, snapshot: Some(snapshot), missing: status.and_then(|s| s.trouble()) })
            }
            (Job::Load { snapshot, .. }, End::Cancelled) => Out::news(News::Cancelled { snapshot }),
            _ => Out::failed("unexpected end of a recall"),
        }
    }

    fn after_snapshot(&mut self, held: Project, target: Project, trailers: Trailers, recalls: u32, now: Instant) -> Out {
        let secs = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis()).unwrap_or(0);
        let kept = held.with_made(&self.made(&held));
        let snapshot = match write_file(&self.snapshots, &format!("{secs}-before-recall-{}.dn2r", safe_name(&held.name())), kept.inner()) {
            Ok(p) => p,
            Err(e) => return Out::failed(format!("no snapshot, so nothing was loaded: {e}")),
        };
        // any id that no song of Elektron's plugin has
        let id = secs as u32 | 1;
        match Restore::start(self.next_seq(), id, target, trailers, now) {
            Ok((mut restore, first)) => {
                // for tests: one read-back, so many seconds after the load
                if let Some(s) = test_number("DN2_RECALL_READ_AT") {
                    restore.read_at = vec![Duration::from_secs(s)];
                }
                restore.leave_open = test_number("DN2_RECALL_LEAVE_OPEN") == Some(1);
                restore.tries = test_number("DN2_RECALL_TRIES").map_or(restore.tries, |n| n as u32);
                let watch = (trailers == Trailers::Keep).then_some(Watch { recalls, last: None, asking: false, next: now });
                self.job = Some(Job::Load { restore: Box::new(restore), snapshot, watch });
                Out { send: first.send, news: vec![News::Loading] }
            }
            Err(e) => Out::failed(e.to_string()),
        }
    }
}

// News as one kind byte + text (the socket's RECALL frame).
impl News {
    pub fn encode(&self) -> (u8, String) {
        let path = |p: &PathBuf| p.to_string_lossy().into_owned();
        match self {
            News::Copying => (0, String::new()),
            News::Loading => (1, String::new()),
            News::Asking => (2, String::new()),
            News::Copied { file } => (3, path(file)),
            News::Loaded { same, snapshot, missing } => {
                // what is missing first: it has no line end, a path might
                let text = format!("{}\n{}", missing.as_deref().unwrap_or_default(), snapshot.as_ref().map(path).unwrap_or_default());
                (if *same { 4 } else { 5 }, text)
            }
            News::Cancelled { snapshot } => (6, path(snapshot)),
            News::Failed(why) => (7, why.clone()),
            News::Busy => (8, String::new()),
            News::Off => (9, String::new()),
            News::WouldCut => (10, String::new()),
            News::AnotherProject => (11, String::new()),
        }
    }

    pub fn decode(kind: u8, text: String) -> Result<News, String> {
        Ok(match kind {
            0 => News::Copying,
            1 => News::Loading,
            2 => News::Asking,
            3 => News::Copied { file: text.into() },
            4 | 5 => {
                let (missing, snapshot) = text.split_once('\n').ok_or("recall news without its line end")?;
                let some = |t: &str| (!t.is_empty()).then(|| t.to_string());
                News::Loaded { same: kind == 4, snapshot: some(snapshot).map(PathBuf::from), missing: some(missing) }
            }
            6 => News::Cancelled { snapshot: text.into() },
            7 => News::Failed(text),
            8 => News::Busy,
            9 => News::Off,
            10 => News::WouldCut,
            11 => News::AnotherProject,
            k => return Err(format!("unknown recall news {k}")),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_word_allows_it_on_every_firmware() {
        let all = [None, Some("copy"), Some("load\n"), Some("off"), Some("")].map(Allow::from_text);
        assert_eq!(all, [Allow::ByFirmware, Allow::Copy, Allow::CopyAndLoad, Allow::Off, Allow::Off]);
    }
}
