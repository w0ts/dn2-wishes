// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! One error type for the whole client.

use std::fmt;

#[derive(Debug)]
pub enum Error {
    Io(std::io::Error),
    /// The peer sent something that does not match the protocol notes.
    Protocol(String),
    /// A step took too long.
    Timeout(&'static str),
    /// The connection was closed by the peer.
    Closed,
    /// Elektron's app (or something else) already holds the Engine.
    Busy(String),
    /// Not connected / not subscribed yet.
    State(&'static str),
}

pub type Result<T> = std::result::Result<T, Error>;

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::Io(e) => write!(f, "I/O error: {e}"),
            Error::Protocol(s) => write!(f, "protocol error: {s}"),
            Error::Timeout(s) => write!(f, "timeout while {s}"),
            Error::Closed => write!(f, "connection closed by the Engine"),
            Error::Busy(s) => write!(f, "{s}"),
            Error::State(s) => write!(f, "{s}"),
        }
    }
}

impl std::error::Error for Error {}

impl From<std::io::Error> for Error {
    fn from(e: std::io::Error) -> Self {
        Error::Io(e)
    }
}
