// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! obaudio: play the Digitone II's Overbridge CoreAudio device to the current
//! system output, following every change of the default output.

pub mod engine;
pub mod source;
#[cfg(target_os = "macos")]
pub mod source_coreaudio;
pub mod source_dn2d;
pub mod hal;
pub mod meters;
pub mod mix;
pub mod resample;
pub mod sizing;
pub mod soak;
pub mod stream;

#[cfg(test)]
mod ring_tests {
    use crate::resample::Frame;

    /// The ring carries every frame, in order, between two threads.
    #[test]
    fn spsc_ring_keeps_order_across_threads() {
        let (mut p, mut c) = rtrb::RingBuffer::<Frame>::new(256);
        let n = 200_000u32;
        let prod = std::thread::spawn(move || {
            let mut i = 0u32;
            while i < n {
                if p.push([i as f32, -(i as f32)]).is_ok() {
                    i += 1;
                } else {
                    std::thread::yield_now();
                }
            }
        });
        let mut next = 0u32;
        while next < n {
            match c.pop() {
                Ok(f) => {
                    assert_eq!(f, [next as f32, -(next as f32)]);
                    next += 1;
                }
                Err(_) => std::thread::yield_now(),
            }
        }
        prod.join().unwrap();
    }

    #[test]
    fn full_ring_rejects_instead_of_blocking() {
        let (mut p, mut c) = rtrb::RingBuffer::<Frame>::new(4);
        for i in 0..4 {
            assert!(p.push([i as f32; 2]).is_ok());
        }
        assert!(p.push([9.0; 2]).is_err());
        assert_eq!(c.slots(), 4);
        assert_eq!(c.pop().unwrap(), [0.0; 2]);
        assert!(p.push([9.0; 2]).is_ok());
    }
}
