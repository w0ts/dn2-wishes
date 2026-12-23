//! Where the plugin finds the dn2d binary it starts when none runs.
//!
//! The bundle carries its own signed copy in `Contents/Helpers/dn2d` (Apple's place for helper tools in a bundle;
//! `codesign` signs it as nested code). The plugin finds its own bundle with `dladdr` on one of its functions: the
//! host's `current_exe()` is the host. `$DN2D_EXE` overrides it, as for the app; set to a path that is not a file,
//! the plugin never starts dn2d (tests: they start a `dn2d --fake` themselves).

use dn2d::sys::own_image;
use dn2d::SpawnSpec;
use std::path::{Path, PathBuf};

/// Where an image's dn2d can be, best first: `<bundle>/Contents/Helpers` for an image at
/// `<bundle>/Contents/<system>/<name>` (macOS; on Windows the VST3), else beside the image (Windows' CLAP is one file).
pub fn helpers_for(image: &Path) -> Vec<PathBuf> {
    let exe = format!("dn2d{}", std::env::consts::EXE_SUFFIX);
    let Some(dir) = image.parent() else { return Vec::new() };
    match dir.parent().filter(|c| c.file_name().is_some_and(|n| n == "Contents")) {
        Some(contents) => vec![contents.join("Helpers").join(exe)],
        None if cfg!(windows) => vec![dir.join(exe)],
        None => Vec::new(),
    }
}

/// How to start dn2d: `$DN2D_EXE` if set (nothing if it is not a file), else the bundle's helper if present.
pub fn dn2d_spawn() -> Option<SpawnSpec> {
    let exe = match std::env::var_os("DN2D_EXE").filter(|e| !e.is_empty()) {
        Some(e) => PathBuf::from(e),
        None => helpers_for(&own_image()?).into_iter().find(|p| p.is_file())?,
    };
    exe.is_file().then_some(SpawnSpec { exe, args: Vec::new() })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_helper_sits_beside_the_bundle_binary() {
        let exe = format!("dn2d{}", std::env::consts::EXE_SUFFIX);
        assert_eq!(helpers_for(Path::new("/x/Wishes.vst3/Contents/MacOS/Wishes")), vec![Path::new("/x/Wishes.vst3/Contents/Helpers").join(&exe)]);
        assert_eq!(helpers_for(Path::new("/x/Wishes.vst3/Contents/x86_64-win/Wishes.vst3")), vec![Path::new("/x/Wishes.vst3/Contents/Helpers").join(&exe)]);
        let beside = if cfg!(windows) { vec![Path::new("/x/CLAP").join(&exe)] } else { Vec::new() };
        assert_eq!(helpers_for(Path::new("/x/CLAP/Wishes.clap")), beside, "not in a bundle");
        assert!(own_image().is_some_and(|p| p.exists()), "the test binary finds itself");
    }
}
