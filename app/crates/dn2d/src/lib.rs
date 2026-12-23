// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2d: the one process that owns the DN2's USB interfaces 1-3, and the client side its users link
//! (design/dn2d.md). The app and, from stage 2, each plugin instance are clients.
//!
//! - `shm`: the audio rings in shared memory (one writer, many readers, the writer never waits);
//! - `proto`: the socket's frames; `client`: connect, start dn2d on demand, reconnect;
//! - `transport`: obclient's `Transport` through dn2d; `daemon` + `hub`: dn2d itself;
//! - `embedded`: dn2d on a thread of a host program (the same dn2d, when none runs yet);
//! - `backend`: what dn2d drives: `usb` (the DN2) or `fake` (tests, `dn2d --fake`).

pub mod backend;
pub mod client;
pub mod daemon;
pub mod embedded;
pub mod engine;
pub mod engine_audio;
#[cfg(target_os = "macos")]
mod engine_mac;
#[cfg(windows)]
mod engine_win;
pub mod fake;
pub mod fake_sync;
pub mod firmware;
pub mod follow;
pub mod hostsync;
pub mod hub;
pub mod paths;
pub mod proto;
pub mod recall;
pub mod shm;
pub mod stream;
pub mod sys;
pub mod transport;
pub mod usb;

pub use client::{holder_elsewhere, holders, Client, ClientEvent, ClientOptions, Holders, SpawnSpec};
pub use paths::{Config, StreamOptions};
pub use shm::{RingReader, RingWriter, Shm, StreamParams};
pub use transport::Dn2dTransport;
