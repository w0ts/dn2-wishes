// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The Engine's shared block and semaphores on Windows (`engine_audio.rs`): a temp file mapped unnamed, boost's emulated
//! semaphores (kernel semaphores named from the 16-byte `<id>_IA` / `<id>_OA` files). Measured on WOTS on 2026-12-21.

use crate::engine_audio::{semaphore_name, FILE_LEN};
use std::path::Path;
use windows_sys::Win32::Foundation::{CloseHandle, GetLastError, HANDLE, INVALID_HANDLE_VALUE, WAIT_OBJECT_0};
use windows_sys::Win32::Storage::FileSystem::{CreateFileW, FILE_ATTRIBUTE_TEMPORARY, FILE_SHARE_DELETE, FILE_SHARE_READ, FILE_SHARE_WRITE, OPEN_EXISTING};
use windows_sys::Win32::System::Memory::{CreateFileMappingW, MapViewOfFile, UnmapViewOfFile, FILE_MAP_WRITE, MEMORY_MAPPED_VIEW_ADDRESS, PAGE_READWRITE};
use windows_sys::Win32::System::Threading::{OpenSemaphoreW, ReleaseSemaphore, WaitForSingleObject, SEMAPHORE_ALL_ACCESS};

const GENERIC_READ: u32 = 0x8000_0000;
const GENERIC_WRITE: u32 = 0x4000_0000;
/// The waits here are timed.
pub const UNTIMED: bool = false;

fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(std::iter::once(0)).collect()
}

fn last_error() -> u32 {
    // SAFETY: plain thread-local error read
    unsafe { GetLastError() }
}

/// A handle closed once.
struct Handle(HANDLE);
// SAFETY: kernel handles may be used from any thread
unsafe impl Send for Handle {}
impl Drop for Handle {
    fn drop(&mut self) {
        // SAFETY: a valid handle, closed once
        unsafe { CloseHandle(self.0) };
    }
}

/// The mapped file.
pub struct View {
    at: MEMORY_MAPPED_VIEW_ADDRESS,
    _map: Handle,
    _file: Handle,
}
// SAFETY: the view is shared memory; only the audio thread touches it
unsafe impl Send for View {}
impl View {
    pub fn open(path: &Path) -> Result<View, String> {
        let p = wide(&path.to_string_lossy());
        let share = FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE;
        // SAFETY: a NUL-terminated path; no security attributes, no template
        let f = unsafe { CreateFileW(p.as_ptr(), GENERIC_READ | GENERIC_WRITE, share, std::ptr::null(), OPEN_EXISTING, FILE_ATTRIBUTE_TEMPORARY, std::ptr::null_mut()) };
        if f == INVALID_HANDLE_VALUE {
            return Err(format!("{}: cannot open (error {})", path.display(), last_error()));
        }
        let file = Handle(f);
        if std::fs::metadata(path).map(|m| m.len() as usize).unwrap_or(0) < FILE_LEN {
            return Err(format!("{}: shorter than {FILE_LEN} B", path.display()));
        }
        // SAFETY: a valid file handle; an unnamed mapping of the whole file
        let m = unsafe { CreateFileMappingW(file.0, std::ptr::null(), PAGE_READWRITE, 0, 0, std::ptr::null()) };
        if m.is_null() {
            return Err(format!("{}: cannot map (error {})", path.display(), last_error()));
        }
        let map = Handle(m);
        // SAFETY: a valid mapping at least FILE_LEN long (checked above)
        let at = unsafe { MapViewOfFile(map.0, FILE_MAP_WRITE, 0, 0, FILE_LEN) };
        if at.Value.is_null() {
            return Err(format!("{}: no view (error {})", path.display(), last_error()));
        }
        Ok(View { at, _map: map, _file: file })
    }

    pub fn bytes(&mut self) -> &mut [u8] {
        // SAFETY: the view is FILE_LEN bytes long and lives as long as self
        unsafe { std::slice::from_raw_parts_mut(self.at.Value as *mut u8, FILE_LEN) }
    }
}
impl Drop for View {
    fn drop(&mut self) {
        // SAFETY: mapped once by MapViewOfFile
        unsafe { UnmapViewOfFile(self.at) };
    }
}

pub struct Semaphore(Handle);

impl Semaphore {
    pub fn open(dir: &Path, id: &str, suffix: &str) -> Result<Semaphore, String> {
        // read only: Elektron's own reader writes a new id into a file that is not 16 bytes, and that one is never posted
        let file = std::fs::read(dir.join(format!("{id}_{suffix}"))).map_err(|e| format!("{id}_{suffix}: {e}"))?;
        let name = semaphore_name(&file)?;
        // SAFETY: a NUL-terminated name; open only, never create
        let h = unsafe { OpenSemaphoreW(SEMAPHORE_ALL_ACCESS, 0, wide(&name).as_ptr()) };
        if h.is_null() {
            return Err(format!("{name}: cannot open (error {})", last_error()));
        }
        Ok(Semaphore(Handle(h)))
    }

    /// Take one post, waiting up to `ms`; false = none came.
    pub fn wait_ms(&self, ms: u32) -> bool {
        // SAFETY: a valid semaphore handle
        unsafe { WaitForSingleObject(self.0 .0, ms) == WAIT_OBJECT_0 }
    }

    /// Take one post if there is one.
    pub fn try_take(&self) -> bool {
        self.wait_ms(0)
    }

    pub fn post(&self) {
        // SAFETY: a valid semaphore handle
        unsafe { ReleaseSemaphore(self.0 .0, 1, std::ptr::null_mut()) };
    }
}
