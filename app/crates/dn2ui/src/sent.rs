// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! What our knobs sent to the DN2, so that a drag does not send the same whole step again and again. A value the DN2
//! reports is forgotten here: after its own knob moved, our old value has to go out again.

use std::collections::{HashMap, HashSet};

type Key = (u8, u16);

#[derive(Default)]
pub struct Sent {
    last: HashMap<Key, u8>,
    /// Sent during a drag: what we show may still carry a fraction the DN2 never got.
    loose: HashSet<Key>,
}

/// The whole step the DN2 gets for a value with a fraction: the one the app shows.
pub fn step(value: u16) -> u8 {
    (value >> 8).min(127) as u8
}

/// A typed or clicked value goes to the nearest whole step.
pub fn nearest(value: u16) -> u16 {
    ((value as u32 + 128) >> 8).min(127) as u16 * 256
}

impl Sent {
    /// Does this step still have to go to the DN2?
    pub fn wanted(&mut self, key: Key, hi: u8) -> bool {
        self.loose.insert(key);
        self.last.get(&key) != Some(&hi)
    }

    pub fn went(&mut self, key: Key, hi: u8) {
        self.last.insert(key, hi);
    }

    /// The DN2 reported this value itself.
    pub fn heard(&mut self, key: Key) {
        self.last.remove(&key);
    }

    /// A kit was read, or the link is new: nothing we sent is certain any more.
    pub fn forget(&mut self) {
        self.last.clear();
    }

    /// The drag is over: the values that now get the DN2's whole steps.
    pub fn settle(&mut self) -> HashSet<Key> {
        std::mem::take(&mut self.loose)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const K: Key = (4, 0xdc);

    #[test]
    fn our_value_goes_out_again_after_the_dn2_moved() {
        // 2026-12-18, on the DN2: ours to 0, the DN2's own knob to 22, ours to 0 again: the last one was never sent
        let mut s = Sent::default();
        assert!(s.wanted(K, 0));
        s.went(K, 0);
        assert!(!s.wanted(K, 0), "a drag does not repeat itself");
        s.heard(K);
        assert!(s.wanted(K, 0));
        s.went(K, 0);
        s.forget();
        assert!(s.wanted(K, 0));
    }

    #[test]
    fn the_dn2_gets_the_number_the_app_shows() {
        assert_eq!((step(0x31f0), step(0x3200), step(0x7fff), step(0xffff)), (49, 50, 127, 127));
        assert_eq!((nearest(0x31f0), nearest(0x3210), nearest(0x7fff)), (0x3200, 0x3200, 0x7f00));
        let mut s = Sent::default();
        s.wanted(K, 49);
        assert_eq!(s.settle().into_iter().collect::<Vec<_>>(), [K]);
        assert!(s.settle().is_empty());
    }
}
