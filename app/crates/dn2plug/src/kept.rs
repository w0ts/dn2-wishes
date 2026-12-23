//! What the editor's strips set in this plugin: mutes, solos, the MASTER level, the chosen track. Kept while the
//! window is closed and saved with the song; the audio callback reads the gains from `mix` and writes `meters`.

use dn2ui::host::Kept;
use dn2ui::view::Sel;
use nice_plug::params::persist::PersistentField;
use obaudio::meters::Meters;
use obaudio::mix::MixGains;
use std::sync::{Arc, Mutex, MutexGuard};

#[derive(Default)]
pub struct Strips {
    kept: Mutex<Kept>,
    pub mix: Arc<MixGains>,
    pub meters: Arc<Meters>,
    /// Undo works on after the window was closed.
    pub past: Arc<Mutex<dn2ui::history::Past>>,
}

impl Strips {
    fn lock(&self) -> MutexGuard<'_, Kept> {
        self.kept.lock().unwrap_or_else(|p| p.into_inner())
    }

    pub fn get(&self) -> Kept {
        *self.lock()
    }

    pub fn set(&self, k: Kept) {
        let mut now = self.lock();
        if *now != k {
            *now = k;
            k.apply(&self.mix);
        }
    }
}

fn mask(b: &[bool; 16]) -> u16 {
    b.iter().enumerate().fold(0, |m, (i, on)| m | (*on as u16) << i)
}

fn bits(m: u16) -> [bool; 16] {
    std::array::from_fn(|i| m >> i & 1 == 1)
}

/// `<mutes> <solos> <master> <view> 1`: the last field was FOLLOW DN2, now always on (the User, 2026-12-20); still
/// written as 1 so an older plugin reads a newer song (and follows), and ignored when read.
fn write(k: &Kept) -> String {
    format!("{:04x} {:04x} {} {} 1", mask(&k.ms.mute), mask(&k.ms.solo), k.master, k.view.key())
}

fn read(s: &str) -> Option<Kept> {
    let mut w = s.split(' ');
    let mut k = Kept::default();
    k.ms.mute = bits(u16::from_str_radix(w.next()?, 16).ok()?);
    k.ms.solo = bits(u16::from_str_radix(w.next()?, 16).ok()?);
    k.master = w.next()?.parse::<f32>().ok().filter(|m| (0.0..=1.0).contains(m))?;
    k.view = Sel::from_key(w.next()?)?;
    Some(k)
}

/// `Strips` as a persisted field.
#[derive(Default, Clone)]
pub struct StripsField(pub Arc<Strips>);

impl PersistentField<'_, String> for StripsField {
    fn set(&self, v: String) {
        match read(&v) {
            Some(k) => self.0.set(k),
            None => eprintln!("dn2plug: the song's mutes and level are not readable, left as they are: {v:?}"),
        }
    }

    fn map<F, R>(&self, f: F) -> R
    where
        F: Fn(&String) -> R,
    {
        f(&write(&self.0.get()))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_song_brings_back_mutes_solos_level_and_track() {
        let a = StripsField::default();
        let mut k = Kept { master: 0.5, view: Sel::Track(11), ..Kept::default() };
        k.ms.mute[3] = true;
        k.ms.solo[15] = true;
        a.0.set(k);
        let b = StripsField::default();
        b.set(a.map(|s| s.clone()));
        assert_eq!(b.0.get(), k);
        assert_eq!(b.0.mix.master(), obaudio::mix::master_gain(0.5), "the audio has the level without a window");
        assert_eq!(b.0.mix.snapshot().track[15], 1.0);
        assert_eq!(b.0.mix.snapshot().track[0], 0.0, "T16 solo silences T1");
        b.set("rubbish".into());
        assert_eq!(b.0.get(), k);
    }
}
