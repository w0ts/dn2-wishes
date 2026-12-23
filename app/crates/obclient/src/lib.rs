// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! obclient: talk to a Digitone II. The UI only knows the [`Transport`] trait; [`OverbridgeTransport`] is the
//! implementation that speaks the Overbridge Engine's localhost protocol (design/protocol.md).

pub mod body;
pub mod catalog;
pub mod comproute;
pub mod error;
pub mod frame;
pub mod header;
pub mod kit;
pub mod layout;
pub mod machines;
pub mod message;
pub mod overbridge;
pub mod recall;
#[cfg(windows)]
pub mod winproc;
pub mod recall_job;
pub mod recall_same;
pub mod recall_wire;
pub mod send;
pub mod transport;
pub mod wishes;

pub use catalog::{Catalog, MachineInfo, Param};
pub use error::{Error, Result};
pub use kit::{Kit, Sound};
pub use overbridge::OverbridgeTransport;
pub use transport::{Event, ParamChange, Transport};
pub use wishes::Link;
