// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! macOS: thin, safe-ish wrappers over the CoreAudio HAL (AudioObject / AudioDevice APIs).

use coreaudio_sys as ca;
use super::{DevId, DeviceInfo, Error, Event, Result};
use super::output_proc;
use crate::stream::OutputState;
use std::ffi::c_void;
use std::os::raw::c_char;
use std::sync::mpsc::Sender;
use std::time::Instant;

fn check(what: &str, status: i32) -> Result<()> {
    if status == 0 {
        Ok(())
    } else {
        Err(Error(format!("{what} failed: OSStatus {status} ({})", fourcc_str(status as u32))))
    }
}

fn fourcc_str(v: u32) -> String {
    let b = v.to_be_bytes();
    if b.iter().all(|c| (0x20..0x7f).contains(c)) {
        String::from_utf8_lossy(&b).into_owned()
    } else {
        format!("{v:#x}")
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Scope {
    Global,
    Input,
    Output,
}

impl Scope {
    fn raw(self) -> u32 {
        match self {
            Scope::Global => ca::kAudioObjectPropertyScopeGlobal,
            Scope::Input => ca::kAudioObjectPropertyScopeInput,
            Scope::Output => ca::kAudioObjectPropertyScopeOutput,
        }
    }
}

pub const SYSTEM_OBJECT: DevId = ca::kAudioObjectSystemObject;
/// kAudioObjectPropertyElementMain / Master.
const ELEMENT_MAIN: u32 = 0;

pub fn address(selector: u32, scope: Scope) -> ca::AudioObjectPropertyAddress {
    ca::AudioObjectPropertyAddress { mSelector: selector, mScope: scope.raw(), mElement: ELEMENT_MAIN }
}

pub fn sel_default_output() -> u32 {
    ca::kAudioHardwarePropertyDefaultOutputDevice
}
pub fn sel_devices() -> u32 {
    ca::kAudioHardwarePropertyDevices
}

fn get_pod<T: Copy + Default>(id: DevId, selector: u32, scope: Scope) -> Result<T> {
    let addr = address(selector, scope);
    let mut v = T::default();
    let mut size = std::mem::size_of::<T>() as u32;
    let st = unsafe { ca::AudioObjectGetPropertyData(id, &addr, 0, std::ptr::null(), &mut size, &mut v as *mut T as *mut c_void) };
    check(&format!("get property {}", fourcc_str(selector)), st)?;
    Ok(v)
}

fn get_vec<T: Copy + Default>(id: DevId, selector: u32, scope: Scope) -> Result<Vec<T>> {
    let addr = address(selector, scope);
    let mut size = 0u32;
    let st = unsafe { ca::AudioObjectGetPropertyDataSize(id, &addr, 0, std::ptr::null(), &mut size) };
    check(&format!("get size {}", fourcc_str(selector)), st)?;
    let n = size as usize / std::mem::size_of::<T>();
    let mut v = vec![T::default(); n];
    let st = unsafe { ca::AudioObjectGetPropertyData(id, &addr, 0, std::ptr::null(), &mut size, v.as_mut_ptr() as *mut c_void) };
    check(&format!("get property {}", fourcc_str(selector)), st)?;
    v.truncate(size as usize / std::mem::size_of::<T>());
    Ok(v)
}

#[link(name = "CoreFoundation", kind = "framework")]
extern "C" {
    fn CFStringGetCString(s: *const c_void, buf: *mut c_char, size: isize, enc: u32) -> u8;
    fn CFRelease(o: *const c_void);
}
const CF_UTF8: u32 = 0x0800_0100;

fn device_name(id: DevId) -> Result<String> {
    let addr = address(ca::kAudioObjectPropertyName, Scope::Global);
    let mut s: *const c_void = std::ptr::null();
    let mut size = std::mem::size_of::<*const c_void>() as u32;
    let st = unsafe { ca::AudioObjectGetPropertyData(id, &addr, 0, std::ptr::null(), &mut size, &mut s as *mut _ as *mut c_void) };
    check("get device name", st)?;
    if s.is_null() {
        return Ok(String::new());
    }
    let mut buf = vec![0 as c_char; 512];
    let ok = unsafe { CFStringGetCString(s, buf.as_mut_ptr(), buf.len() as isize, CF_UTF8) };
    unsafe { CFRelease(s) };
    if ok == 0 {
        return Err(Error("device name conversion failed".into()));
    }
    let bytes: Vec<u8> = buf.iter().take_while(|c| **c != 0).map(|c| *c as u8).collect();
    Ok(String::from_utf8_lossy(&bytes).into_owned())
}

/// Per-scope channel count: sum over all buffers of the stream configuration.
pub fn channel_count(id: DevId, scope: Scope) -> u32 {
    let addr = address(ca::kAudioDevicePropertyStreamConfiguration, scope);
    let mut size = 0u32;
    if unsafe { ca::AudioObjectGetPropertyDataSize(id, &addr, 0, std::ptr::null(), &mut size) } != 0 || size == 0 {
        return 0;
    }
    let mut mem = vec![0u64; (size as usize + 7) / 8];
    if unsafe { ca::AudioObjectGetPropertyData(id, &addr, 0, std::ptr::null(), &mut size, mem.as_mut_ptr() as *mut c_void) } != 0 {
        return 0;
    }
    let list = unsafe { &*(mem.as_ptr() as *const ca::AudioBufferList) };
    let n = list.mNumberBuffers as usize;
    (0..n).map(|i| unsafe { (*list.mBuffers.as_ptr().add(i)).mNumberChannels }).sum()
}

pub fn nominal_rate(id: DevId) -> Result<f64> {
    get_pod::<f64>(id, ca::kAudioDevicePropertyNominalSampleRate, Scope::Global)
}

pub fn available_rates(id: DevId) -> Vec<(f64, f64)> {
    let r: Result<Vec<ca::AudioValueRange>> = {
        let addr = address(ca::kAudioDevicePropertyAvailableNominalSampleRates, Scope::Global);
        let mut size = 0u32;
        let st = unsafe { ca::AudioObjectGetPropertyDataSize(id, &addr, 0, std::ptr::null(), &mut size) };
        if st != 0 {
            return Vec::new();
        }
        let n = size as usize / std::mem::size_of::<ca::AudioValueRange>();
        let mut v = vec![ca::AudioValueRange { mMinimum: 0.0, mMaximum: 0.0 }; n];
        let st = unsafe { ca::AudioObjectGetPropertyData(id, &addr, 0, std::ptr::null(), &mut size, v.as_mut_ptr() as *mut c_void) };
        check("rates", st).map(|_| v)
    };
    r.map(|v| v.iter().map(|a| (a.mMinimum, a.mMaximum)).collect()).unwrap_or_default()
}

pub fn buffer_frames(id: DevId) -> u32 {
    get_pod::<u32>(id, ca::kAudioDevicePropertyBufferFrameSize, Scope::Global).unwrap_or(0)
}

/// The buffer sizes the device accepts (kAudioDevicePropertyBufferFrameSizeRange).
pub fn buffer_frame_range(id: DevId) -> Option<(u32, u32)> {
    let addr = address(ca::kAudioDevicePropertyBufferFrameSizeRange, Scope::Global);
    let mut r = ca::AudioValueRange { mMinimum: 0.0, mMaximum: 0.0 };
    let mut size = std::mem::size_of::<ca::AudioValueRange>() as u32;
    let st = unsafe { ca::AudioObjectGetPropertyData(id, &addr, 0, std::ptr::null(), &mut size, &mut r as *mut _ as *mut c_void) };
    check("get buffer frame size range", st).ok()?;
    Some((r.mMinimum.max(0.0) as u32, r.mMaximum.max(0.0) as u32))
}

/// Ask for an I/O buffer of `frames` on this device (this process's own request; CoreAudio runs the device at the
/// smallest size its clients ask for). Clamped to the device's range. Returns the size the device then reports.
pub fn set_buffer_frames(id: DevId, frames: u32) -> Result<u32> {
    let want = match buffer_frame_range(id) {
        Some((lo, hi)) if hi >= lo && hi > 0 => frames.clamp(lo, hi),
        _ => frames,
    };
    let addr = address(ca::kAudioDevicePropertyBufferFrameSize, Scope::Global);
    let st = unsafe { ca::AudioObjectSetPropertyData(id, &addr, 0, std::ptr::null(), std::mem::size_of::<u32>() as u32, &want as *const u32 as *const c_void) };
    check("set buffer frame size", st)?;
    Ok(buffer_frames(id))
}

/// Fixed latency in frames for one direction: device latency + safety offset + first stream's latency.
pub fn fixed_latency_frames(id: DevId, scope: Scope) -> u32 {
    let dev = get_pod::<u32>(id, ca::kAudioDevicePropertyLatency, scope).unwrap_or(0);
    let safety = get_pod::<u32>(id, ca::kAudioDevicePropertySafetyOffset, scope).unwrap_or(0);
    let stream = get_vec::<u32>(id, ca::kAudioDevicePropertyStreams, scope)
        .ok()
        .and_then(|s| s.first().copied())
        .and_then(|s| get_pod::<u32>(s, ca::kAudioStreamPropertyLatency, Scope::Global).ok())
        .unwrap_or(0);
    dev + safety + stream
}

/// True if every stream of this scope delivers 32-bit float PCM to an IOProc.
pub fn streams_are_float32(id: DevId, scope: Scope) -> bool {
    let streams = match get_vec::<u32>(id, ca::kAudioDevicePropertyStreams, scope) {
        Ok(s) => s,
        Err(_) => return false,
    };
    streams.iter().all(|s| {
        get_pod::<ca::AudioStreamBasicDescription>(*s, ca::kAudioStreamPropertyVirtualFormat, Scope::Global)
            .map(|f| f.mFormatID == ca::kAudioFormatLinearPCM && f.mFormatFlags & ca::kAudioFormatFlagIsFloat != 0 && f.mBitsPerChannel == 32)
            .unwrap_or(false)
    })
}

pub fn device_info(id: DevId) -> Result<DeviceInfo> {
    Ok(DeviceInfo {
        id,
        name: device_name(id)?,
        in_channels: channel_count(id, Scope::Input),
        out_channels: channel_count(id, Scope::Output),
        rate: nominal_rate(id).unwrap_or(0.0),
        rates: available_rates(id),
    })
}

pub fn list_devices() -> Result<Vec<DeviceInfo>> {
    let ids = get_vec::<u32>(SYSTEM_OBJECT, sel_devices(), Scope::Global)?;
    Ok(ids.into_iter().filter_map(|id| device_info(id).ok()).collect())
}

pub fn default_output() -> Result<DevId> {
    let id = get_pod::<u32>(SYSTEM_OBJECT, sel_default_output(), Scope::Global)?;
    if id == 0 {
        return Err(Error("no default output device".into()));
    }
    Ok(id)
}

/// Make property-change notifications arrive from a command-line process: the HAL
/// otherwise waits for the main run loop. NULL = "use the HAL's own thread".
pub fn use_own_notification_thread() -> Result<()> {
    let addr = address(ca::kAudioHardwarePropertyRunLoop, Scope::Global);
    let rl: *const c_void = std::ptr::null();
    let st = unsafe {
        ca::AudioObjectSetPropertyData(SYSTEM_OBJECT, &addr, 0, std::ptr::null(), std::mem::size_of::<*const c_void>() as u32, &rl as *const _ as *const c_void)
    };
    check("set run loop", st)
}

pub type ListenerFn = unsafe extern "C" fn(u32, u32, *const ca::AudioObjectPropertyAddress, *mut c_void) -> i32;

pub fn add_listener(obj: DevId, selector: u32, scope: Scope, f: ListenerFn, data: *mut c_void) -> Result<()> {
    let addr = address(selector, scope);
    check("add listener", unsafe { ca::AudioObjectAddPropertyListener(obj, &addr, Some(f), data) })
}

pub fn remove_listener(obj: DevId, selector: u32, scope: Scope, f: ListenerFn, data: *mut c_void) {
    let addr = address(selector, scope);
    unsafe { ca::AudioObjectRemovePropertyListener(obj, &addr, Some(f), data) };
}

pub type IoProc = unsafe extern "C" fn(
    u32,
    *const ca::AudioTimeStamp,
    *const ca::AudioBufferList,
    *const ca::AudioTimeStamp,
    *mut ca::AudioBufferList,
    *const ca::AudioTimeStamp,
    *mut c_void,
) -> i32;

/// A running IOProc on a device. Dropping it stops and destroys the proc; after
/// `Drop` returns, the callback is guaranteed not to run any more.
pub struct IoHandle {
    dev: DevId,
    proc_id: ca::AudioDeviceIOProcID,
}

impl IoHandle {
    pub fn start(dev: DevId, f: IoProc, data: *mut c_void) -> Result<IoHandle> {
        let mut proc_id: ca::AudioDeviceIOProcID = None;
        check("create IOProc", unsafe { ca::AudioDeviceCreateIOProcID(dev, Some(f), data, &mut proc_id) })?;
        let st = unsafe { ca::AudioDeviceStart(dev, proc_id) };
        if st != 0 {
            unsafe { ca::AudioDeviceDestroyIOProcID(dev, proc_id) };
            return check("start device", st).map(|_| unreachable!());
        }
        Ok(IoHandle { dev, proc_id })
    }
}

impl Drop for IoHandle {
    fn drop(&mut self) {
        unsafe {
            ca::AudioDeviceStop(self.dev, self.proc_id);
            ca::AudioDeviceDestroyIOProcID(self.dev, self.proc_id);
        }
    }
}

/// The sound output of one device, playing an `OutputState`.
pub struct Output {
    handle: Option<IoHandle>,
    state: *mut OutputState,
}

impl Output {
    /// `_frames`: the buffer `set_buffer_frames` arranged (the device has it already).
    pub fn start(dev: &DeviceInfo, _frames: u32, state: Box<OutputState>) -> std::result::Result<Output, (Error, Box<OutputState>)> {
        let raw = Box::into_raw(state);
        match IoHandle::start(dev.id, output_proc, raw as *mut c_void) {
            Ok(h) => Ok(Output { handle: Some(h), state: raw }),
            // SAFETY: no callback runs: `raw` is the box made above, and nobody else has it.
            Err(e) => Err((e, unsafe { Box::from_raw(raw) })),
        }
    }

    /// Stop the callback and take the state back (keeps the ring's consumer alive).
    pub fn stop(mut self) -> Option<Box<OutputState>> {
        self.take()
    }

    fn take(&mut self) -> Option<Box<OutputState>> {
        // order matters: the handle (and its callback) must stop before the state is touched
        self.handle.take();
        let p = std::mem::replace(&mut self.state, std::ptr::null_mut());
        // SAFETY: the box made in `start`; its callback has stopped, and the pointer is taken only once.
        (!p.is_null()).then(|| unsafe { Box::from_raw(p) })
    }
}

impl Drop for Output {
    fn drop(&mut self) {
        self.take();
    }
}

/// Tells about changes of the devices and of the default output for as long as it lives.
pub struct Watch {
    tx: *mut Sender<(Event, Instant)>,
}

unsafe extern "C" fn listener(_obj: u32, n: u32, addrs: *const ca::AudioObjectPropertyAddress, data: *mut c_void) -> i32 {
    let tx = &*(data as *const Sender<(Event, Instant)>);
    for i in 0..n as usize {
        let sel = (*addrs.add(i)).mSelector;
        let ev = if sel == sel_default_output() { Event::DefaultOutputChanged } else { Event::DevicesChanged };
        let _ = tx.send((ev, Instant::now()));
    }
    0
}

impl Watch {
    pub fn start(tx: Sender<(Event, Instant)>) -> Result<Watch> {
        use_own_notification_thread()?;
        let w = Watch { tx: Box::into_raw(Box::new(tx)) };
        add_listener(SYSTEM_OBJECT, sel_default_output(), Scope::Global, listener, w.tx as *mut c_void)?;
        add_listener(SYSTEM_OBJECT, sel_devices(), Scope::Global, listener, w.tx as *mut c_void)?;
        Ok(w)
    }
}

impl Drop for Watch {
    fn drop(&mut self) {
        remove_listener(SYSTEM_OBJECT, sel_default_output(), Scope::Global, listener, self.tx as *mut c_void);
        remove_listener(SYSTEM_OBJECT, sel_devices(), Scope::Global, listener, self.tx as *mut c_void);
        // SAFETY: the box made in `start`; the listeners are gone.
        drop(unsafe { Box::from_raw(self.tx) });
    }
}
