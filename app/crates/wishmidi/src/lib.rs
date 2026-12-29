// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Read-only client of dn2-wishes' own SysEx channel (`F0 00 20 3C 7D 01 ...`, GET = command 13).
//!
//! The kit object (Overbridge) carries only a 14-byte link to a sound's wishes record; the record itself (FILTER 2,
//! ENV2 / LFO 4, the matrix routes, the LFO attenuverters) is read here, by its hash, over the DN2's USB MIDI port.
//! Only HELLO (1) and GET (13) can be encoded (`request::ALLOWED`); the crate has no way to send anything else.
//!
//! The USB MODE command (0x57, Wishes 2.0) is a SEPARATE request type, `usbmode::UsbModeRequest`, sent only through
//! `WishesLink::usb_mode`; `keeper::UsbModeKeeper` is the app's switch logic (pure, no I/O).
//!
//! Live control's few requests the track strips need (LIVE STATUS / ON / OFF 44, MIXER 45, MUTE SET 57, CUE SET 76)
//! are a third type, `live::LiveRequest` (allow-list `live::ALLOWED_LIVE`), sent only through `link::LiveWire`.
//!
//! The +Drive preset LISTING (stock's file API, `F0 00 20 3C 10 00`, List 0x53 only) is a fourth type,
//! `storage::StorageRequest`, sent only through `storage::StorageWire`; the same type asks Device (0x01) for the unit's
//! name (`devname::device_name`, read only).
//!
//! Total Recall's two questions (BUILDINFO 33, command 90 op 3) and the lamps' (LAMPS STATUS 84 op 0, 3) are a fifth type, `recall::RecallRequest`, sent only
//! through `recall::RecallWire`.
//!
//! A Launchpad's requests (`tap::allowed`: live control only, numbered in its own range) go through `tap::Tap`, the one
//! other way out of the port.
//!
//! Layers: `frame` (pack7, the header), `request` (the allow-list), `record` (decoders, on `obclient::wishes`),
//! `link` (the port, the GET loop, a `Wire` trait the tests simulate), `platform` (CoreMIDI run-loop spin so a
//! long-running process sees the DN2's port after its USB re-enumeration; `WishesLink::reopen`).

pub mod devname;
pub mod fastpipe;
pub mod fastread;
pub mod fastusb;
pub mod frame;
pub mod keeper;
pub mod kitstore;
pub mod lamps;
pub mod link;
pub mod live;
pub mod mxedit;
pub mod platform;
pub mod recall;
pub mod record;
pub mod request;
pub mod storage;
pub mod storage_read;
pub mod tap;
pub mod usbmode;
pub mod wedit;

pub use keeper::{KeeperConfig, KeeperState, UsbModeKeeper};
pub use link::{exchange_usb_mode_reopening, fetch_record, hello, list_ports, pick_port, port_present, read_decoded, Error, LiveWire, PushWire, PortInfo, Reopen, Seq, UsbModeWire, Wire, WishesLink};
pub use live::{CueState, LiveRequest, LiveStatus, MixerMasks};
pub use wedit::{supports_wedit, Push, WeditItem, WeditState};
pub use record::{decode, report, Decoded};
pub use request::{Request, ALLOWED};
pub use devname::{device_info, device_name, DeviceInfo};
pub use storage::{list_bank, MsgIds, PresetBank, PresetEntry, StorageError, StorageRequest, StorageWire};
pub use usbmode::{Mode, Reason, UsbModeAnswer, UsbModeReply, UsbModeRequest};
