// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Real-time scheduling for the USB audio threads (macOS Mach time-constraint policy).
//!
//! Why: the DN2 is the clock master. An IN transfer is filled by the host controller on its own; but once every
//! queued transfer is full and none was resubmitted, the DN2's blocks are dropped (lost blocks, counter jumps).
//! Two threads sit between a filled transfer and its resubmit: nusb's event thread (a CFRunLoop thread nusb spawns
//! with `std::thread::spawn`, default QoS, nusb 0.1.14 `platform/macos_iokit/events.rs`) runs the IOKit callback and
//! wakes the pipe's thread, which resubmits. User-interactive QoS is not real-time: on a loaded Mac either thread can
//! wait tens of ms (33.3 ms measured on 2026-12-17). A time-constraint thread is scheduled ahead of every QoS class,
//! as CoreAudio's own IO threads are.
//!
//! The numbers (`RtPolicy::for_period`), for a transfer period P (24 blocks x 7 frames / 48 kHz = 3.5 ms):
//! - period = P: one wake per completed transfer;
//! - computation = 0.5 ms (at most P / 4): the work per wake is a decode of 168 x 42 samples, one IOKit submit and
//!   168 ring pushes, well under 0.1 ms on an M-class core [I, not measured]: 5x margin;
//! - constraint = P / 2 (1.75 ms): that work is done within half a transfer of the wake. The real deadline is
//!   (in flight - 1) x P before the queue runs dry, so this is strict on purpose;
//! - preemptible = true.
//!
//! The kernel refuses computation > constraint and constraint > period (KERN_INVALID_ARGUMENT); `RtPolicy::check`
//! enforces the same before the call.

use std::sync::atomic::{AtomicBool, AtomicI64, Ordering::Relaxed};
use std::sync::Arc;
use std::task::{Wake, Waker};
use std::thread::{Thread, ThreadId};
use std::time::Duration;

/// Work allowed per period, before the P / 4 cap.
pub const COMPUTATION: Duration = Duration::from_micros(500);

/// Result codes kept in `AtomicI64`s: not tried yet, applied, or the kernel's error (> 0).
pub const RT_NOT_TRIED: i64 = -1;
pub const RT_OK: i64 = 0;
/// Not macOS: nothing to apply.
pub const RT_UNSUPPORTED: i64 = -2;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RtPolicy {
    pub period_ns: u64,
    pub computation_ns: u64,
    pub constraint_ns: u64,
}

/// mach_timebase_info: ticks x numer / denom = ns (Apple silicon 125 / 3, Intel 1 / 1).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Timebase {
    pub numer: u32,
    pub denom: u32,
}

impl RtPolicy {
    pub fn for_period(period: Duration) -> RtPolicy {
        let period_ns = period.as_nanos() as u64;
        let computation_ns = (COMPUTATION.as_nanos() as u64).min(period_ns / 4);
        RtPolicy { period_ns, computation_ns, constraint_ns: period_ns / 2 }
    }

    /// The kernel's own rules, checked here first.
    pub fn check(&self) -> Result<(), String> {
        if self.computation_ns == 0 || self.computation_ns > self.constraint_ns || self.constraint_ns > self.period_ns {
            return Err(format!("bad time-constraint policy {self:?}: need 0 < computation <= constraint <= period"));
        }
        Ok(())
    }

    /// (period, computation, constraint) in Mach absolute-time ticks.
    pub fn ticks(&self, tb: Timebase) -> [u32; 3] {
        let t = |ns: u64| (ns as u128 * tb.denom as u128 / tb.numer.max(1) as u128).min(u32::MAX as u128) as u32;
        [t(self.period_ns), t(self.computation_ns), t(self.constraint_ns)]
    }
}

/// Text for an `RT_*` / kernel result code.
pub fn describe(code: i64) -> String {
    match code {
        RT_NOT_TRIED => "not set".into(),
        RT_OK => "real-time".into(),
        RT_UNSUPPORTED => "n/a".into(),
        c => format!("refused ({c})"),
    }
}

#[cfg(target_os = "macos")]
mod mach {
    use std::ffi::c_void;

    #[repr(C)]
    pub struct TimebaseInfo {
        pub numer: u32,
        pub denom: u32,
    }

    #[repr(C)]
    pub struct TimeConstraintPolicy {
        pub period: u32,
        pub computation: u32,
        pub constraint: u32,
        pub preemptible: i32,
    }

    pub const THREAD_TIME_CONSTRAINT_POLICY: u32 = 2;
    pub const THREAD_TIME_CONSTRAINT_POLICY_COUNT: u32 = 4;

    extern "C" {
        pub fn mach_timebase_info(info: *mut TimebaseInfo) -> i32;
        pub fn pthread_self() -> *mut c_void;
        pub fn pthread_mach_thread_np(thread: *mut c_void) -> u32;
        pub fn thread_policy_set(thread: u32, flavor: u32, policy_info: *mut i32, count: u32) -> i32;
    }
}

#[cfg(target_os = "macos")]
pub fn timebase() -> Timebase {
    let mut i = mach::TimebaseInfo { numer: 0, denom: 0 };
    // SAFETY: writes the two fields of `i`.
    let r = unsafe { mach::mach_timebase_info(&mut i) };
    if r != 0 || i.numer == 0 || i.denom == 0 {
        return Timebase { numer: 1, denom: 1 };
    }
    Timebase { numer: i.numer, denom: i.denom }
}

/// Put the calling thread under `p`. Returns `RT_OK` or the kernel's error code (> 0).
#[cfg(target_os = "macos")]
pub fn set_current_thread(p: &RtPolicy) -> i64 {
    if p.check().is_err() {
        return 4; // KERN_INVALID_ARGUMENT
    }
    let [period, computation, constraint] = p.ticks(timebase());
    let mut pol = mach::TimeConstraintPolicy { period, computation, constraint, preemptible: 1 };
    // SAFETY: the policy struct is the 4 x 32-bit layout thread_policy_set expects for this flavor; the thread port
    // from pthread_mach_thread_np is the caller's own and needs no release.
    let r = unsafe {
        let me = mach::pthread_mach_thread_np(mach::pthread_self());
        mach::thread_policy_set(
            me,
            mach::THREAD_TIME_CONSTRAINT_POLICY,
            &mut pol as *mut mach::TimeConstraintPolicy as *mut i32,
            mach::THREAD_TIME_CONSTRAINT_POLICY_COUNT,
        )
    };
    i64::from(r)
}

#[cfg(not(target_os = "macos"))]
pub fn set_current_thread(_p: &RtPolicy) -> i64 {
    RT_UNSUPPORTED
}

/// A waker that unparks `owner` and, the first time it runs on another thread (nusb's event thread, which runs the
/// IOKit completion callbacks), puts that thread under the time-constraint policy too. The result goes to `result`.
struct RtUnpark {
    owner: Thread,
    owner_id: ThreadId,
    policy: RtPolicy,
    done: AtomicBool,
    result: Arc<AtomicI64>,
}

impl RtUnpark {
    fn wake_now(&self) {
        if !self.done.load(Relaxed) && std::thread::current().id() != self.owner_id && !self.done.swap(true, Relaxed) {
            self.result.store(set_current_thread(&self.policy), Relaxed);
        }
        self.owner.unpark();
    }
}

impl Wake for RtUnpark {
    fn wake(self: Arc<Self>) {
        self.wake_now();
    }
    fn wake_by_ref(self: &Arc<Self>) {
        self.wake_now();
    }
}

/// A waker for the calling thread that also raises the waking thread (see `RtUnpark`).
pub fn rt_thread_waker(policy: RtPolicy, result: Arc<AtomicI64>) -> Waker {
    let owner = std::thread::current();
    let owner_id = owner.id();
    Waker::from(Arc::new(RtUnpark { owner, owner_id, policy, done: AtomicBool::new(false), result }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn policy_for_the_default_transfer() {
        let p = RtPolicy::for_period(Duration::from_micros(3500));
        assert_eq!(p, RtPolicy { period_ns: 3_500_000, computation_ns: 500_000, constraint_ns: 1_750_000 });
        assert!(p.check().is_ok());
        // a short transfer (10 blocks = 1.46 ms): computation capped at P / 4, still valid
        let s = RtPolicy::for_period(Duration::from_nanos(1_458_333));
        assert_eq!(s.computation_ns, 1_458_333 / 4);
        assert!(s.check().is_ok());
    }

    #[test]
    fn check_matches_the_kernel_rules() {
        let ok = RtPolicy { period_ns: 10, computation_ns: 2, constraint_ns: 5 };
        assert!(ok.check().is_ok());
        assert!(RtPolicy { computation_ns: 6, ..ok }.check().is_err());
        assert!(RtPolicy { constraint_ns: 11, ..ok }.check().is_err());
        assert!(RtPolicy { computation_ns: 0, ..ok }.check().is_err());
    }

    #[test]
    fn ticks_follow_the_timebase() {
        let p = RtPolicy::for_period(Duration::from_micros(3500));
        // Intel: 1 tick = 1 ns
        assert_eq!(p.ticks(Timebase { numer: 1, denom: 1 }), [3_500_000, 500_000, 1_750_000]);
        // Apple silicon: 24 MHz, 1 tick = 125 / 3 ns
        assert_eq!(p.ticks(Timebase { numer: 125, denom: 3 }), [84_000, 12_000, 42_000]);
    }

    #[test]
    fn describe_codes() {
        assert_eq!(describe(RT_OK), "real-time");
        assert_eq!(describe(RT_NOT_TRIED), "not set");
        assert_eq!(describe(4), "refused (4)");
    }

    #[test]
    fn waker_applies_once_on_the_foreign_thread_and_unparks() {
        let result = Arc::new(AtomicI64::new(RT_NOT_TRIED));
        let w = rt_thread_waker(RtPolicy::for_period(Duration::from_micros(3500)), result.clone());
        w.wake_by_ref(); // own thread: no policy change
        assert_eq!(result.load(Relaxed), RT_NOT_TRIED);
        let w2 = w.clone();
        std::thread::spawn(move || w2.wake()).join().unwrap();
        let r = result.load(Relaxed);
        if cfg!(target_os = "macos") {
            assert_eq!(r, RT_OK, "time-constraint policy refused: {}", describe(r));
        } else {
            assert_eq!(r, RT_UNSUPPORTED);
        }
    }
}
