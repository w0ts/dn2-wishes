// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! A Launchpad (X, Mini MK3, MK2, Pro) playing a Digitone II that runs
//! Wishes, through its live control: what a press asks of the Digitone,
//! what the pads show, and the live-control requests that carry it. The one
//! Rust copy, used by the Wishes app and by Fades (jank's `core/` is the C
//! one, for jank and Optimist).
//!
//! Everything but `run` is pure: the host gives the Launchpad's MIDI, the
//! Digitone's answers, the clock and the time, and sends the bytes this
//! crate returns. `run` is that host: it finds the Launchpad's ports and
//! runs the pages in a thread; an app gives it the Digitone's port
//! (`run::Line`) and what its own play button does.

pub mod act;
pub mod host;
pub mod live;
pub mod lpx;
pub mod mixer;
pub mod note;
pub mod patterns;
pub mod prefs;
pub mod run;
pub mod scales;
pub mod step;
pub mod surface;
pub mod transport;
