// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The names of the running processes on Windows (Toolhelp snapshot): to say why the Engine refuses us when Elektron's
//! own app holds it.

use windows_sys::Win32::Foundation::{CloseHandle, GetLastError, INVALID_HANDLE_VALUE};
use windows_sys::Win32::System::Diagnostics::ToolHelp::{CreateToolhelp32Snapshot, Process32FirstW, Process32NextW, PROCESSENTRY32W, TH32CS_SNAPPROCESS};

/// Every process's executable name ("DigitoneII.exe").
pub fn process_names() -> Result<Vec<String>, String> {
    // SAFETY: plain call; the handle is checked and closed below
    let snap = unsafe { CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0) };
    if snap == INVALID_HANDLE_VALUE {
        // SAFETY: plain thread-local error read
        return Err(format!("no process snapshot (error {})", unsafe { GetLastError() }));
    }
    let mut names = Vec::new();
    let mut e = PROCESSENTRY32W { dwSize: std::mem::size_of::<PROCESSENTRY32W>() as u32, ..Default::default() };
    // SAFETY: dwSize is set as Toolhelp requires; the snapshot handle is valid until closed
    let mut more = unsafe { Process32FirstW(snap, &mut e) } != 0;
    while more {
        let end = e.szExeFile.iter().position(|&c| c == 0).unwrap_or(e.szExeFile.len());
        names.push(String::from_utf16_lossy(&e.szExeFile[..end]));
        // SAFETY: as above
        more = unsafe { Process32NextW(snap, &mut e) } != 0;
    }
    // SAFETY: closed once
    unsafe { CloseHandle(snap) };
    Ok(names)
}
