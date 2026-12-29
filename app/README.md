# Wishes: the app and the plugin

The Digitone II on a computer: every page of the sound, the Wishes pages (FILTER 2, ENV2, LFO 4, INSERT, FX, the matrix), a mixer,
snapshots of the whole project, undo. The same screens run as an app and as a plugin (VST3, CLAP, and AU on macOS) that brings the
Digitone II's tracks into a host as separate outputs, in sync with the host, and keeps the project in the song (Total Recall).
On the Mac both talk to the Digitone II directly by USB; on Windows they go through Elektron's Overbridge driver.

- `crates/dn2app`: the app. `crates/dn2plug`: the plugin (its own cargo workspace). `crates/dn2ui`: the screens of both.
- `crates/dn2d`: the small program that holds the USB connection for both. `crates/obusb`, `obclient`, `obaudio`, `wishmidi`: USB and
  audio, Overbridge messages, sound output, the Wishes commands over MIDI.
- `crates/launchpad`: a Launchpad (X, Mini MK3, MK2, Pro) plays the Digitone II through live control. The one Rust copy: Fades uses it
  from here (its `vendor/dn2-wishes`); jank's `core/` is the C one, for jank and Optimist. In the app it runs by itself, with the
  Digitone II's own transport (`dn2ui/src/launchpads.rs`, feature `launchpad`); the plugin does not have it.
- `design/`: how it works and what was measured (`DESIGN.md` first). `tools/`: take machine, insert and cost tables from this repository.
- `testdata/`: a kit and a project made for the tests.

## Build and test

    cd app
    cargo build --release -p dn2app -p dn2d && target/release/dn2app
    cargo test --workspace --lib
    (cd crates/dn2plug && cargo test -p dn2plug --lib --test window)

**Not in a tree that a gate runs from:** `scripts/gate_parallel.py` copies the whole tree once per step, `target/` included. Build in
a worktree of its own, or with `CARGO_TARGET_DIR` outside the repository.

## Packages and releases

`packaging/macos.sh` and `packaging\windows.ps1` make the release files; the version is the repository's `VERSION`.
`crates/dn2app/package.sh --install` and `crates/dn2plug/package.sh --install` put them on this Mac.
The workflow `wishes-app` builds both on GitHub from 2.0.0 on, when a release is made, and attaches them to it: macOS (Apple silicon)
signed and notarized, Windows (x64) signed once the User has added a code-signing identity (`packaging\sign-windows.ps1`;
until then unsigned).

Licence: AGPL-3.0-or-later, as the rest of this repository. Credits: `THIRD-PARTY.md`, "The Wishes app and plugin".
