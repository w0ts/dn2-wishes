//! Only one plugin instance owns the routing (the User, 2026-12-17). The owner holds an exclusive lock on
//! `dn2plug.lock` in dn2d's directory (`paths::default_dir`, or `$DN2D_DIR`). The lock belongs to the open file, so a
//! second instance in the same host process is refused just like one in another host. It goes with the file: a crashed
//! host leaves nothing stale behind.

use dn2d::sys;
use std::fs::{File, OpenOptions, TryLockError};
use std::path::{Path, PathBuf};

pub const LOCK_FILE: &str = "dn2plug.lock";

#[derive(Debug, PartialEq, Eq)]
pub enum LockError {
    /// Another instance holds it.
    Held,
    Io(String),
}

/// Held while this instance owns the routing; dropping it releases the lock.
#[derive(Debug)]
pub struct InstanceLock {
    _file: File,
    path: PathBuf,
}

impl InstanceLock {
    pub fn try_take(dir: &Path) -> Result<InstanceLock, LockError> {
        std::fs::create_dir_all(dir).map_err(|e| LockError::Io(format!("{}: {e}", dir.display())))?;
        let path = dir.join(LOCK_FILE);
        let file = sys::private(OpenOptions::new().read(true).write(true).create(true).truncate(false)).open(&path).map_err(|e| LockError::Io(format!("{}: {e}", path.display())))?;
        file.try_lock().map_err(|e| match e {
            TryLockError::WouldBlock => LockError::Held,
            TryLockError::Error(e) => LockError::Io(format!("{}: {e}", path.display())),
        })?;
        Ok(InstanceLock { _file: file, path })
    }

    pub fn path(&self) -> &Path {
        &self.path
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_second_instance_in_the_same_process_is_refused_until_the_first_lets_go() {
        let dir = std::env::temp_dir().join(format!("dn2plug-lock-test-{}", std::process::id()));
        let a = InstanceLock::try_take(&dir).unwrap();
        assert_eq!(InstanceLock::try_take(&dir).unwrap_err(), LockError::Held);
        drop(a);
        let b = InstanceLock::try_take(&dir).unwrap();
        assert!(b.path().ends_with(LOCK_FILE));
        drop(b);
        let _ = std::fs::remove_dir_all(&dir);
    }
}
