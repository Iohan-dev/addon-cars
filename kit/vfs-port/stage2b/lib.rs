//! Stage 2b of the VISE registration port: when, and through which path, does the title read
//! the type-0x7a vehicle metadata body stored in `packs.rpf`?
//!
//! Vehicle Forge rebuilds that body (stock + add-on entries) and writes it into a private copy of
//! `packs.rpf`. That patches an archive, which this project does not do. This probe measures
//! whether the body could instead be served as a loose file through the title's own devices.
//!
//! Read-only:
//! - a file watcher claims `packs.rpf` only to observe reads; it never changes a plan or bytes;
//! - a pass-through `RegisterStreamingFile` hook asks each packfile handle's collection for its
//!   type, hashes and resource version, as VISE does, and records version-0x7a resources;
//! - a pass-through `GetDevice` hook keeps the most recent logical paths for correlation.
use pengvin_mod::events::{FileWatcher, ReadInfo, ReadPlan};
use pengvin_mod::{Host, LogLevel, NativeMod, declare_mod, hooks::Regs};
use std::collections::VecDeque;
use std::fmt::Write as _;
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering};
use std::sync::{Mutex, OnceLock};

const TIMESTAMP: u32 = 0x6af7_83d4;
const IMAGE_SIZE: u32 = 0x0b06_d000;

const REGISTER: usize = 0x0258_e220;
const REGISTER_PROLOGUE: [u8; 16] = [
    0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x48,
];
const GET_DEVICE_THUNK: [u8; 5] = [0xe9, 0x0b, 0, 0, 0];
const GET_DEVICE: usize = 0x0096_8490;
const GET_DEVICE_PROLOGUE: [u8; 7] = [0x56, 0x57, 0x53, 0x48, 0x83, 0xec, 0x30];

/// fiCollection registry and lookup, and the packfile collection's verified virtuals (VISE).
const COLLECTION_REGISTRY: usize = 0x098d_4b30;
const GET_COLLECTION: usize = 0x04ef_c9f0;
const PACK_IS_RESOURCE: usize = 0x0552_3db0;
const PACK_RESOURCE_INFO: usize = 0x04ef_ca60;
const SLOT_HASH32: usize = 0x2b0;
const SLOT_HASH64: usize = 0x2b8;
const SLOT_TYPE: usize = 0x2c0;
const SLOT_IS_RESOURCE: usize = 0x308;
const SLOT_RESOURCE_INFO: usize = 0x318;

/// The stored metadata body inside `packs.rpf` (Vehicle Forge `metadata_control.py`).
pub const BODY_OFFSET: u64 = 0x0a93_4010;
pub const BODY_STORED: u64 = 9_105_758;
pub const BODY_VERSION: u32 = 0x7a;

const MAX_EVENTS: usize = 64;
const RECENT_PATHS: usize = 12;
const SETTLE_FRAMES: u32 = 600;

pub fn overlaps_body(offset: u64, len: u64) -> bool {
    len != 0 && offset < BODY_OFFSET + BODY_STORED && BODY_OFFSET < offset.saturating_add(len)
}

pub fn is_packs(path: &str) -> bool {
    let p = path.to_ascii_lowercase().replace('\\', "/");
    p == "packs.rpf" || p.ends_with("/packs.rpf") || p.ends_with(":packs.rpf")
}

/// RegisterStreamingFile takes the high and low version nibbles from the virtual and physical
/// size words (VISE `seh_query_collection_asset`).
pub fn resource_version(info: [u32; 2]) -> Option<u32> {
    ((info[0] & 0x7fff_fff0) != 0).then_some(((info[0] & 0xf) << 4) | (info[1] & 0xf))
}

pub fn c_string(at: usize, read: &dyn Fn(usize, &mut [u8]) -> bool) -> Option<String> {
    if at == 0 {
        return None;
    }
    let mut out = Vec::new();
    while out.len() < 192 {
        let mut chunk = [0u8; 16];
        let at = at + out.len();
        let len = 16 - (at & 15);
        if !read(at, &mut chunk[..len]) {
            return None;
        }
        if let Some(end) = chunk[..len].iter().position(|&b| b == 0) {
            out.extend_from_slice(&chunk[..end]);
            return Some(String::from_utf8_lossy(&out).into_owned());
        }
        out.extend_from_slice(&chunk[..len]);
    }
    None
}

fn tid() -> u32 {
    let tid: u64;
    // SAFETY: gettid (186) takes no arguments and cannot fail.
    unsafe {
        std::arch::asm!("syscall", inlateout("rax") 186u64 => tid, out("rcx") _, out("r11") _,
                        options(nostack));
    }
    tid as u32
}

struct State {
    register_calls: AtomicU64,
    get_device_calls: AtomicU64,
    queried: AtomicU64,
    query_failures: AtomicU64,
    unverified_tables: AtomicU64,
    packs_opens: AtomicU64,
    packs_reads: AtomicU64,
    body_reads: AtomicU64,
    frame: AtomicU32,
    ready: AtomicBool,
}

static STATE: State = State {
    register_calls: AtomicU64::new(0),
    get_device_calls: AtomicU64::new(0),
    queried: AtomicU64::new(0),
    query_failures: AtomicU64::new(0),
    unverified_tables: AtomicU64::new(0),
    packs_opens: AtomicU64::new(0),
    packs_reads: AtomicU64::new(0),
    body_reads: AtomicU64::new(0),
    frame: AtomicU32::new(0),
    ready: AtomicBool::new(false),
};
static HOST: OnceLock<Host> = OnceLock::new();
static LINES: Mutex<Vec<String>> = Mutex::new(Vec::new());
static RECENT: Mutex<VecDeque<(u32, String)>> = Mutex::new(VecDeque::new());

fn when() -> String {
    let frame = STATE.frame.load(Ordering::Relaxed);
    format!(
        "reg={} getdev={} {} tid={}",
        STATE.register_calls.load(Ordering::Relaxed),
        STATE.get_device_calls.load(Ordering::Relaxed),
        if frame == 0 { "boot".to_string() } else {
            format!("frame {}{}", frame - 1, if STATE.ready.load(Ordering::Relaxed) { " ready" } else { "" })
        },
        tid()
    )
}

fn record(line: String, with_recent: bool) {
    let Ok(mut lines) = LINES.lock() else { return };
    if lines.len() >= MAX_EVENTS {
        return;
    }
    lines.push(line);
    if with_recent {
        if let Ok(recent) = RECENT.lock() {
            for (t, p) in recent.iter() {
                lines.push(format!("      recent GetDevice tid={t} {p}"));
            }
        }
    }
}

fn word(host: &Host, at: usize) -> Option<usize> {
    let mut b = [0u8; 8];
    host.memory().read(at, &mut b).then(|| u64::from_le_bytes(b) as usize)
}

/// Queries one packfile handle's collection. `None` when any step is unavailable.
fn query(host: &Host, handle: u32) -> Option<(u32, u32, u64, u32)> {
    let base = host.title_base();
    let registry = word(host, base + COLLECTION_REGISTRY).filter(|&r| r != 0)?;
    let mem = host.memory();
    // SAFETY: VISE's signatures; each call is fault-guarded by the host.
    let call = |f: usize, args: &[u64]| unsafe { mem.call_win64(f, args) }.ok();
    let col = call(base + GET_COLLECTION, &[registry as u64, handle.into()])? as usize;
    if col == 0 {
        return None;
    }
    let table = word(host, col)?;
    let slot = |off: usize| word(host, table + off);
    if slot(SLOT_IS_RESOURCE)? != base + PACK_IS_RESOURCE
        || slot(SLOT_RESOURCE_INFO)? != base + PACK_RESOURCE_INFO
    {
        STATE.unverified_tables.fetch_add(1, Ordering::Relaxed);
        return None;
    }
    if call(base + PACK_IS_RESOURCE, &[col as u64, handle.into()])? as u8 == 0 {
        return Some((u32::MAX, 0, 0, 0));
    }
    let mut info = [0u32; 2];
    call(base + PACK_RESOURCE_INFO, &[col as u64, info.as_mut_ptr() as u64, handle.into()])?;
    let version = resource_version(info)?;
    if version != BODY_VERSION {
        return Some((u32::MAX, 0, 0, version));
    }
    let ty = call(slot(SLOT_TYPE)?, &[col as u64, handle.into()])? as u32;
    let h32 = call(slot(SLOT_HASH32)?, &[col as u64, handle.into()])? as u32;
    let h64 = call(slot(SLOT_HASH64)?, &[col as u64, handle.into()])?;
    Some((ty, h32, h64, version))
}

unsafe extern "C" fn before_register(_user: usize, regs: *mut Regs) {
    let Some(regs) = (unsafe { regs.as_ref() }) else { return };
    let n = STATE.register_calls.fetch_add(1, Ordering::Relaxed);
    let handle = regs.rdx as u32;
    let Some(host) = HOST.get() else { return };
    if handle >> 16 == 0 {
        return;
    }
    STATE.queried.fetch_add(1, Ordering::Relaxed);
    match query(host, handle) {
        None => {
            STATE.query_failures.fetch_add(1, Ordering::Relaxed);
        }
        Some((ty, h32, h64, version)) if version == BODY_VERSION => record(
            format!("0x7a resource registered: call#{n} handle={handle:#x} type={ty} hash32={h32:08x} \
                     hash64={h64:016x} at {}", when()),
            false,
        ),
        Some(_) => {}
    }
}

unsafe extern "C" fn before_get_device(_user: usize, regs: *mut Regs) {
    let Some(regs) = (unsafe { regs.as_ref() }) else { return };
    STATE.get_device_calls.fetch_add(1, Ordering::Relaxed);
    let Some(host) = HOST.get() else { return };
    let read = |at: usize, out: &mut [u8]| host.memory().read(at, out);
    let Some(path) = c_string(regs.rcx as usize, &read) else { return };
    if let Ok(mut recent) = RECENT.lock() {
        if recent.len() == RECENT_PATHS {
            recent.pop_front();
        }
        recent.push_back((tid(), path));
    }
}

const PACKS_TOKEN: u64 = 0x7061_636b;

unsafe extern "C" fn on_open(_user: usize, path: *const u8, len: usize, file_len: u64) -> u64 {
    if path.is_null() {
        return 0;
    }
    // SAFETY: the host lends `len` bytes for this call.
    let bytes = unsafe { std::slice::from_raw_parts(path, len) };
    let path = String::from_utf8_lossy(bytes);
    if !is_packs(&path) {
        return 0;
    }
    let n = STATE.packs_opens.fetch_add(1, Ordering::Relaxed);
    if n < 8 {
        record(format!("open #{n} {path} len={file_len} at {}", when()), false);
    }
    PACKS_TOKEN
}

unsafe extern "C" fn before_read(_user: usize, token: u64, read: *const ReadInfo) -> ReadPlan {
    let plan = ReadPlan::as_usual(0);
    let Some(read) = (unsafe { read.as_ref() }) else { return plan };
    if token != PACKS_TOKEN {
        return plan;
    }
    STATE.packs_reads.fetch_add(1, Ordering::Relaxed);
    if overlaps_body(read.offset, read.source_size) {
        let n = STATE.body_reads.fetch_add(1, Ordering::Relaxed);
        // SAFETY: inside the callback the name is borrowed for this call.
        let name = unsafe { read.name_str() }.unwrap_or("<non-utf8>").to_string();
        record(
            format!(
                "BODY READ #{n} kind={} compression={:#x} offset={:#x} (body+{:#x}) source={} dest={} \
                 name={name:?} at {}",
                if read.path_kind == pengvin_mod::events::PATH_DSTORAGE { "dstorage" } else { "readfile" },
                read.compression, read.offset, read.offset.wrapping_sub(BODY_OFFSET),
                read.source_size, read.destination_size, when()
            ),
            n < 2,
        );
    }
    plan
}

struct Stage2b {
    host: Host,
    status: String,
    reported: AtomicU32,
    ready_frame: AtomicU32,
}

impl Stage2b {
    fn report(&self, phase: u32, frame: u32) {
        let mut body = format!("stage2b phase={phase} frame={frame}\n{}\n", self.status);
        let _ = writeln!(
            body,
            "RegisterStreamingFile calls={} packfile_queried={} query_failures={} unverified_tables={}\n\
             GetDevice calls={}\npacks.rpf opens={} reads={} body_reads={}",
            STATE.register_calls.load(Ordering::Relaxed),
            STATE.queried.load(Ordering::Relaxed),
            STATE.query_failures.load(Ordering::Relaxed),
            STATE.unverified_tables.load(Ordering::Relaxed),
            STATE.get_device_calls.load(Ordering::Relaxed),
            STATE.packs_opens.load(Ordering::Relaxed),
            STATE.packs_reads.load(Ordering::Relaxed),
            STATE.body_reads.load(Ordering::Relaxed),
        );
        let _ = writeln!(body, "-- events");
        if let Ok(lines) = LINES.lock() {
            for l in lines.iter() {
                let _ = writeln!(body, "{l}");
            }
        }
        let path = std::path::Path::new(self.host.data_dir()).join(format!("stage2b-phase{phase}.txt"));
        if let Err(e) = std::fs::write(&path, body) {
            self.host.log(LogLevel::Warn, &format!("report: {e}"));
        }
        self.host.log(LogLevel::Info, &format!("stage2b phase {phase} report written"));
    }
}

impl NativeMod for Stage2b {
    fn init(host: Host) -> Result<Self, String> {
        if host.title_timestamp() != TIMESTAMP || host.title_image_size() != IMAGE_SIZE {
            return Err("Expected build 1.0.2.1".into());
        }
        let _ = HOST.set(host);
        let base = host.title_base();
        let matches = |rva: usize, bytes: &[u8]| {
            let mut got = vec![0u8; bytes.len()];
            host.memory().read(base + rva, &mut got) && got == bytes
        };
        let register = matches(REGISTER, &REGISTER_PROLOGUE)
            && unsafe {
                host.hooks().stage_entry(base + REGISTER, &REGISTER_PROLOGUE, Some(before_register),
                                         None, 0, None)
            };
        let get_device = matches(GET_DEVICE - 0x10, &GET_DEVICE_THUNK)
            && matches(GET_DEVICE, &GET_DEVICE_PROLOGUE)
            && unsafe {
                host.hooks().stage_entry(base + GET_DEVICE, &GET_DEVICE_PROLOGUE,
                                         Some(before_get_device), None, 0, None)
            };
        // Observe only: no after_read, and before_read always reads as usual.
        let watcher = FileWatcher {
            on_open: Some(on_open),
            before_read: Some(before_read),
            ..FileWatcher::default()
        };
        let watching = host.world().watch_files(&watcher, 0).is_some();
        let status = format!("hooks register={register} get_device={get_device} file_watch={watching}");
        host.log(if register && get_device && watching { LogLevel::Info } else { LogLevel::Warn }, &status);
        let s = Self { host, status, reported: AtomicU32::new(0), ready_frame: AtomicU32::new(0) };
        let _ = std::fs::write(std::path::Path::new(host.data_dir()).join("stage2b-init.txt"), &s.status);
        Ok(s)
    }

    fn tick(&self, frame: u32, _dt: f64, ready: bool) {
        STATE.frame.store(frame.saturating_add(1), Ordering::Relaxed);
        if ready && !STATE.ready.swap(true, Ordering::Relaxed) {
            self.ready_frame.store(frame, Ordering::Relaxed);
        }
        let phase = match self.reported.load(Ordering::Acquire) {
            0 => 1,
            1 if ready => 2,
            2 if frame.wrapping_sub(self.ready_frame.load(Ordering::Relaxed)) >= SETTLE_FRAMES => 3,
            _ => return,
        };
        if self.reported.fetch_max(phase, Ordering::AcqRel) < phase {
            self.report(phase, frame);
        }
    }
}

declare_mod!(Stage2b);

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn body_overlap_is_exact() {
        assert!(overlaps_body(BODY_OFFSET, 1));
        assert!(overlaps_body(BODY_OFFSET + BODY_STORED - 1, 1));
        assert!(overlaps_body(0, BODY_OFFSET + 1));
        assert!(!overlaps_body(0, BODY_OFFSET));
        assert!(!overlaps_body(BODY_OFFSET + BODY_STORED, 4096));
        assert!(!overlaps_body(BODY_OFFSET, 0));
        assert!(!overlaps_body(u64::MAX - 1, 4096));
    }

    #[test]
    fn packs_paths() {
        assert!(is_packs("G:\\packs.rpf"));
        assert!(is_packs("/x/Game/PACKS.RPF"));
        assert!(is_packs("G:packs.rpf"));
        assert!(!is_packs("G:/packs.rpf.bak"));
        assert!(!is_packs("G:/oldpacks.rpf"));
    }

    #[test]
    fn version_nibbles() {
        assert_eq!(resource_version([0x0000_1007, 0x0000_000a]), Some(0x7a));
        assert_eq!(resource_version([0x0000_0006, 0x2]), None); // no virtual size: not a resource
        assert_eq!(resource_version([0x0000_2006, 0x0000_0002]), Some(0x62));
    }
}
