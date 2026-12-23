// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Everything dn2d, the app and the plugin ask of the operating system that differs between macOS and Windows:
//! the folders, the local socket, shared memory, the clock, private files, stopping. The rest of the code is the same.

use std::fs::OpenOptions;
use std::path::PathBuf;
use std::process::Command;
use std::sync::atomic::AtomicBool;

#[cfg(unix)]
pub use unix::*;
#[cfg(windows)]
pub use windows::*;

fn env_dir(name: &str) -> Option<PathBuf> {
    std::env::var_os(name).filter(|d| !d.is_empty()).map(PathBuf::from)
}

#[cfg(unix)]
mod unix {
    use super::*;
    use std::ffi::CString;
    use std::os::fd::AsRawFd;
    use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
    pub use std::os::unix::net::{UnixListener, UnixStream};
    use std::os::unix::process::CommandExt;

    fn home() -> PathBuf {
        env_dir("HOME").unwrap_or_else(|| PathBuf::from("/tmp"))
    }

    /// Files that can be made again: `~/Library/Caches`.
    pub fn user_cache() -> PathBuf {
        home().join("Library/Caches")
    }

    /// The User's own data: `~/Library/Application Support`.
    pub fn user_data() -> PathBuf {
        home().join("Library/Application Support")
    }

    /// Tells two users of this computer apart in the shared memory's name.
    pub fn user_tag() -> String {
        // SAFETY: no arguments, cannot fail.
        unsafe { libc::getuid() }.to_string()
    }

    /// A file made with these options is for this user only.
    pub fn private(o: &mut OpenOptions) -> &mut OpenOptions {
        o.mode(0o600)
    }

    /// A folder (`dir`) or a socket for this user only.
    pub fn make_private(path: &std::path::Path, dir: bool) {
        let _ = std::fs::set_permissions(path, std::fs::Permissions::from_mode(if dir { 0o700 } else { 0o600 }));
    }

    /// Never let a write to a closed socket raise SIGPIPE (a plugin's host does not ignore it).
    pub fn no_sigpipe(s: &UnixStream) {
        let one: libc::c_int = 1;
        // SAFETY: a valid socket fd and a c_int option value of the right size.
        unsafe {
            libc::setsockopt(s.as_raw_fd(), libc::SOL_SOCKET, libc::SO_NOSIGPIPE, &one as *const _ as *const libc::c_void, std::mem::size_of::<libc::c_int>() as libc::socklen_t);
        }
    }

    /// A Ctrl-C to the app's terminal does not reach the started program.
    pub fn detached(c: &mut Command) -> &mut Command {
        c.process_group(0)
    }

    /// The pid of the process at the other end of a local socket (`LOCAL_PEERPID`, as it was when it connected).
    pub fn peer_pid(s: &UnixStream) -> Option<u32> {
        let mut pid: libc::pid_t = 0;
        let mut len = std::mem::size_of::<libc::pid_t>() as libc::socklen_t;
        // SAFETY: a valid socket fd; `pid` and `len` are a pid_t and its size, written by the kernel.
        let r = unsafe { libc::getsockopt(s.as_raw_fd(), libc::SOL_LOCAL, libc::LOCAL_PEERPID, &mut pid as *mut _ as *mut libc::c_void, &mut len) };
        (r == 0 && pid > 0).then_some(pid as u32)
    }

    static STOP: std::sync::OnceLock<&'static AtomicBool> = std::sync::OnceLock::new();

    extern "C" fn on_signal(_: libc::c_int) {
        if let Some(s) = STOP.get() {
            s.store(true, std::sync::atomic::Ordering::Relaxed);
        }
    }

    /// Ctrl-C or a request to end sets `flag`.
    pub fn stop_on_signal(flag: &'static AtomicBool) {
        let _ = STOP.set(flag);
        // SAFETY: the handler only reads a set cell and stores one atomic.
        unsafe {
            libc::signal(libc::SIGINT, on_signal as *const () as libc::sighandler_t);
            libc::signal(libc::SIGTERM, on_signal as *const () as libc::sighandler_t);
        }
    }

    #[repr(C)]
    struct MachTimebase {
        numer: u32,
        denom: u32,
    }

    extern "C" {
        fn mach_absolute_time() -> u64;
        fn mach_timebase_info(info: *mut MachTimebase) -> i32;
    }

    /// The computer's steady clock in ticks (macOS: Mach absolute time, CoreAudio's host time).
    pub fn host_ticks() -> u64 {
        // SAFETY: no arguments, no state.
        unsafe { mach_absolute_time() }
    }

    /// (numer, denom): ticks x numer / denom = ns.
    pub fn timebase() -> (u32, u32) {
        let mut tb = MachTimebase { numer: 0, denom: 0 };
        // SAFETY: writes the two fields of `tb`.
        let r = unsafe { mach_timebase_info(&mut tb) };
        if r != 0 || tb.numer == 0 || tb.denom == 0 {
            (1, 1)
        } else {
            (tb.numer, tb.denom)
        }
    }

    /// Named memory shared between processes, mapped; let go on drop (and unnamed, if this process made it).
    pub struct SharedMemory {
        pub ptr: *mut u8,
        len: usize,
        name: CString,
        owner: bool,
    }

    fn os_err(what: &str, name: &str) -> String {
        format!("{what} {name}: {}", std::io::Error::last_os_error())
    }

    fn c_name(name: &str) -> Result<CString, String> {
        // macOS: at most 31 characters (PSHMNAMLEN), starting with '/'
        if !name.starts_with('/') || name.len() > 31 || name[1..].contains('/') {
            return Err(format!("bad shared-memory name {name:?} (\"/name\", at most 31 characters)"));
        }
        CString::new(name).map_err(|_| format!("bad shared-memory name {name:?}"))
    }

    impl SharedMemory {
        /// New zeroed memory, readable and writable. What a crashed process left under this name is unnamed first.
        pub fn create(name: &str, len: usize) -> Result<SharedMemory, String> {
            let c = c_name(name)?;
            // SAFETY: plain libc calls on a valid C string; the fd is closed below, the mapping owned by the result.
            unsafe {
                libc::shm_unlink(c.as_ptr());
                let fd = libc::shm_open(c.as_ptr(), libc::O_CREAT | libc::O_EXCL | libc::O_RDWR, 0o600 as libc::c_uint);
                if fd < 0 {
                    return Err(os_err("cannot create shared memory", name));
                }
                if libc::ftruncate(fd, len as libc::off_t) != 0 {
                    let e = os_err("cannot size shared memory", name);
                    libc::close(fd);
                    libc::shm_unlink(c.as_ptr());
                    return Err(e);
                }
                let p = libc::mmap(std::ptr::null_mut(), len, libc::PROT_READ | libc::PROT_WRITE, libc::MAP_SHARED, fd, 0);
                libc::close(fd);
                if p == libc::MAP_FAILED {
                    libc::shm_unlink(c.as_ptr());
                    return Err(os_err("cannot map shared memory", name));
                }
                Ok(SharedMemory { ptr: p as *mut u8, len, name: c, owner: true })
            }
        }

        /// Existing memory, for reading only.
        pub fn open(name: &str, len: usize) -> Result<SharedMemory, String> {
            SharedMemory::open_as(name, len, libc::O_RDONLY, libc::PROT_READ)
        }

        /// Existing memory, to write into as well.
        pub fn open_writable(name: &str, len: usize) -> Result<SharedMemory, String> {
            SharedMemory::open_as(name, len, libc::O_RDWR, libc::PROT_READ | libc::PROT_WRITE)
        }

        fn open_as(name: &str, len: usize, flags: libc::c_int, access: libc::c_int) -> Result<SharedMemory, String> {
            let c = c_name(name)?;
            // SAFETY: as in `create`.
            unsafe {
                let fd = libc::shm_open(c.as_ptr(), flags, 0 as libc::c_uint);
                if fd < 0 {
                    return Err(os_err("cannot open shared memory", name));
                }
                let mut st: libc::stat = std::mem::zeroed();
                if libc::fstat(fd, &mut st) != 0 || (st.st_size as usize) < len {
                    libc::close(fd);
                    return Err(format!("shared memory {name} is {} B, expected {len}", st.st_size));
                }
                let p = libc::mmap(std::ptr::null_mut(), len, access, libc::MAP_SHARED, fd, 0);
                libc::close(fd);
                if p == libc::MAP_FAILED {
                    return Err(os_err("cannot map shared memory", name));
                }
                Ok(SharedMemory { ptr: p as *mut u8, len, name: c, owner: false })
            }
        }
    }

    impl Drop for SharedMemory {
        fn drop(&mut self) {
            // SAFETY: the mapping was made with `len` and is not used after this.
            unsafe {
                libc::munmap(self.ptr as *mut libc::c_void, self.len);
                if self.owner {
                    libc::shm_unlink(self.name.as_ptr());
                }
            }
        }
    }

    /// The file this code was loaded from (the app, or the plugin inside its host).
    pub fn own_image() -> Option<PathBuf> {
        // SAFETY: dladdr fills `info` for an address inside a loaded image; the name is a C string owned by dyld.
        unsafe {
            let mut info: libc::Dl_info = std::mem::zeroed();
            if libc::dladdr(own_image as *const libc::c_void, &mut info) == 0 || info.dli_fname.is_null() {
                return None;
            }
            Some(PathBuf::from(std::ffi::CStr::from_ptr(info.dli_fname).to_string_lossy().into_owned()))
        }
    }
}

#[cfg(windows)]
mod windows {
    use super::*;
    use std::os::windows::ffi::OsStringExt;
    use std::os::windows::process::CommandExt;
    use std::sync::atomic::Ordering::Relaxed;
    pub use uds_windows::{UnixListener, UnixStream};
    use windows_sys::Win32::Foundation::{CloseHandle, HANDLE, HMODULE, INVALID_HANDLE_VALUE};
    use windows_sys::Win32::System::Console::SetConsoleCtrlHandler;
    use windows_sys::Win32::System::LibraryLoader::{GetModuleFileNameW, GetModuleHandleExW, GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT};
    use windows_sys::Win32::System::Memory::{CreateFileMappingW, MapViewOfFile, OpenFileMappingW, UnmapViewOfFile, FILE_MAP_READ, FILE_MAP_WRITE, MEMORY_MAPPED_VIEW_ADDRESS, PAGE_READWRITE};
    use windows_sys::Win32::System::Performance::{QueryPerformanceCounter, QueryPerformanceFrequency};
    use windows_sys::Win32::System::Threading::{CREATE_NEW_PROCESS_GROUP, CREATE_NO_WINDOW};

    /// Files that can be made again: `%LOCALAPPDATA%`.
    pub fn user_cache() -> PathBuf {
        env_dir("LOCALAPPDATA").unwrap_or_else(std::env::temp_dir)
    }

    /// The User's own data: `%APPDATA%`.
    pub fn user_data() -> PathBuf {
        env_dir("APPDATA").unwrap_or_else(std::env::temp_dir)
    }

    /// The shared memory's name is already per logon session (`Local\`).
    pub fn user_tag() -> String {
        "w".into()
    }

    /// The user's own folders are private as they are.
    pub fn private(o: &mut OpenOptions) -> &mut OpenOptions {
        o
    }

    pub fn make_private(_path: &std::path::Path, _dir: bool) {}

    pub fn no_sigpipe(_s: &UnixStream) {}

    /// No console window, and a Ctrl-C to the app's terminal does not reach the started program.
    pub fn detached(c: &mut Command) -> &mut Command {
        c.creation_flags(CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP)
    }

    static STOP: std::sync::OnceLock<&'static AtomicBool> = std::sync::OnceLock::new();

    unsafe extern "system" fn on_ctrl(_kind: u32) -> i32 {
        match STOP.get() {
            Some(s) => {
                s.store(true, Relaxed);
                1
            }
            None => 0,
        }
    }

    /// Ctrl-C or a request to end sets `flag`.
    pub fn stop_on_signal(flag: &'static AtomicBool) {
        let _ = STOP.set(flag);
        // SAFETY: the handler only reads a set cell and stores one atomic.
        unsafe { SetConsoleCtrlHandler(Some(on_ctrl), 1) };
    }

    /// The pid of the process at the other end of a local (AF_UNIX) socket (`SIO_AF_UNIX_GETPEERPID`, Windows 10 1803+;
    /// dn2d's socket is AF_UNIX through `uds_windows`, not a named pipe).
    pub fn peer_pid(s: &UnixStream) -> Option<u32> {
        use std::os::windows::io::AsRawSocket;
        use windows_sys::Win32::Networking::WinSock::{WSAIoctl, SIO_AF_UNIX_GETPEERPID};
        let mut pid: u32 = 0;
        let mut got: u32 = 0;
        // SAFETY: a valid socket; no input; the output is one u32 of its own size; no overlapped I/O.
        let r = unsafe {
            WSAIoctl(s.as_raw_socket() as usize, SIO_AF_UNIX_GETPEERPID, std::ptr::null(), 0, &mut pid as *mut u32 as *mut core::ffi::c_void, 4, &mut got, std::ptr::null_mut(), None)
        };
        // the byte count comes back 0 although the pid is written (measured on WOTS, Windows 11, 2026-12-21)
        (r == 0 && pid > 0).then_some(pid)
    }

    /// The computer's steady clock in ticks (the performance counter).
    pub fn host_ticks() -> u64 {
        let mut t = 0i64;
        // SAFETY: writes one i64; cannot fail since Windows XP.
        unsafe { QueryPerformanceCounter(&mut t) };
        t as u64
    }

    fn gcd(a: u64, b: u64) -> u64 {
        if b == 0 { a } else { gcd(b, a % b) }
    }

    /// (numer, denom): ticks x numer / denom = ns.
    pub fn timebase() -> (u32, u32) {
        let mut f = 0i64;
        // SAFETY: writes one i64; cannot fail since Windows XP.
        unsafe { QueryPerformanceFrequency(&mut f) };
        let (ns, f) = (1_000_000_000u64, f.max(1) as u64);
        let g = gcd(ns, f);
        (u32::try_from(ns / g).unwrap_or(1), u32::try_from(f / g).unwrap_or(1))
    }

    /// Named memory shared between processes, mapped; let go on drop. Windows removes the name with its last user.
    pub struct SharedMemory {
        pub ptr: *mut u8,
        handle: HANDLE,
    }

    fn os_err(what: &str, name: &str) -> String {
        format!("{what} {name}: {}", std::io::Error::last_os_error())
    }

    /// "/dn2d.w" -> "Local\dn2d.w", ending in 0.
    fn wide(name: &str) -> Result<Vec<u16>, String> {
        match name.strip_prefix('/') {
            Some(n) if !n.is_empty() && !n.contains(['/', '\\', '\0']) => Ok(format!("Local\\{n}").encode_utf16().chain([0]).collect()),
            _ => Err(format!("bad shared-memory name {name:?} (\"/name\")")),
        }
    }

    impl SharedMemory {
        /// Zeroed memory, readable and writable. The same memory again while a client of a crashed dn2d still has it
        /// mapped: it is cleared, and the caller writes its header anew.
        pub fn create(name: &str, len: usize) -> Result<SharedMemory, String> {
            let w = wide(name)?;
            let size = u32::try_from(len).map_err(|_| format!("shared memory {name}: {len} B is too large"))?;
            // SAFETY: plain calls on a 0-ended name; the handle and the view are owned by the result.
            unsafe {
                let handle = CreateFileMappingW(INVALID_HANDLE_VALUE, std::ptr::null(), PAGE_READWRITE, 0, size, w.as_ptr());
                if handle.is_null() {
                    return Err(os_err("cannot create shared memory", name));
                }
                let m = SharedMemory::map(handle, FILE_MAP_READ | FILE_MAP_WRITE, len, name)?;
                std::ptr::write_bytes(m.ptr, 0, len);
                Ok(m)
            }
        }

        /// Existing memory, for reading only.
        pub fn open(name: &str, len: usize) -> Result<SharedMemory, String> {
            SharedMemory::open_as(name, len, FILE_MAP_READ)
        }

        /// Existing memory, to write into as well.
        pub fn open_writable(name: &str, len: usize) -> Result<SharedMemory, String> {
            SharedMemory::open_as(name, len, FILE_MAP_READ | FILE_MAP_WRITE)
        }

        fn open_as(name: &str, len: usize, access: u32) -> Result<SharedMemory, String> {
            let w = wide(name)?;
            // SAFETY: as in `create`.
            unsafe {
                let handle = OpenFileMappingW(access, 0, w.as_ptr());
                if handle.is_null() {
                    return Err(os_err("cannot open shared memory", name));
                }
                SharedMemory::map(handle, access, len, name)
            }
        }

        /// Fails when the memory is smaller than `len`. Takes the handle.
        unsafe fn map(handle: HANDLE, access: u32, len: usize, name: &str) -> Result<SharedMemory, String> {
            let view = unsafe { MapViewOfFile(handle, access, 0, 0, len) };
            if view.Value.is_null() {
                let e = os_err("cannot map shared memory", name);
                unsafe { CloseHandle(handle) };
                return Err(e);
            }
            Ok(SharedMemory { ptr: view.Value as *mut u8, handle })
        }
    }

    impl Drop for SharedMemory {
        fn drop(&mut self) {
            // SAFETY: the view and the handle are this value's own and are not used after this.
            unsafe {
                UnmapViewOfFile(MEMORY_MAPPED_VIEW_ADDRESS { Value: self.ptr as *mut _ });
                CloseHandle(self.handle);
            }
        }
    }

    /// The file this code was loaded from (the app, or the plugin inside its host).
    pub fn own_image() -> Option<PathBuf> {
        let mut module: HMODULE = std::ptr::null_mut();
        let mut buf = vec![0u16; 32_768];
        // SAFETY: an address inside this module, a module handle that is only read, a buffer with its own length.
        let n = unsafe {
            let flags = GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT;
            if GetModuleHandleExW(flags, own_image as *const () as *const u16, &mut module) == 0 {
                return None;
            }
            GetModuleFileNameW(module, buf.as_mut_ptr(), buf.len() as u32) as usize
        };
        (n > 0 && n < buf.len()).then(|| PathBuf::from(std::ffi::OsString::from_wide(&buf[..n])))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shared_memory_is_seen_by_a_second_mapping_and_gone_after_the_last() {
        let name = format!("/dn2d.t{}", std::process::id());
        assert!(SharedMemory::open(&name, 4096).is_err(), "nothing there yet");
        let a = SharedMemory::create(&name, 4096).unwrap();
        let b = SharedMemory::open(&name, 4096).unwrap();
        // SAFETY: both mappings are 4096 B and alive.
        unsafe {
            assert_eq!(*b.ptr.add(4095), 0, "zeroed");
            a.ptr.add(4095).write_volatile(7);
            assert_eq!(b.ptr.add(4095).read_volatile(), 7);
        }
        drop(b);
        drop(a);
        assert!(SharedMemory::open(&name, 4096).is_err());
        assert!(SharedMemory::create("no-slash", 4096).is_err());
    }

    #[test]
    fn the_clock_counts_nanoseconds() {
        let (n, d) = timebase();
        let t = host_ticks();
        std::thread::sleep(std::time::Duration::from_millis(20));
        let ms = (host_ticks() - t) as f64 * n as f64 / d as f64 / 1e6;
        assert!((19.0..2000.0).contains(&ms), "{ms} ms");
    }

    #[test]
    fn a_socket_peer_is_this_process() {
        let dir = std::env::temp_dir().join(format!("dn2d-peer-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("p.sock");
        let l = UnixListener::bind(&path).unwrap();
        let c = UnixStream::connect(&path).unwrap();
        let (s, _) = l.accept().unwrap();
        assert_eq!(peer_pid(&s), Some(std::process::id()));
        assert_eq!(peer_pid(&c), Some(std::process::id()));
        drop((s, c, l));
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn this_program_finds_its_own_file() {
        assert!(own_image().is_some_and(|p| p.is_file()));
    }
}
