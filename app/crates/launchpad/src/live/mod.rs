// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The Digitone II's live control: the client (`Live`) that asks for it,
//! keeps its lease, builds every request and reads every answer and the
//! note push.

mod answers;
mod client;
pub(crate) mod replies;
mod requests;
pub mod seq;
mod status;
pub mod types;

pub use client::{CueMulti, HEADS, Input, Live, Lpcmd, NOTES, STATUS_FRESH_MS, STEP_PUSH_PROTO};
pub use requests::StepEdit;

#[cfg(test)]
mod tests;
