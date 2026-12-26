//! Stage 2 of the VISE registration port: when does the title read the vehicle changeset?
//!
//! Two pass-through entry hooks, both read-only:
//! - `strPackfileManager::RegisterStreamingFile` (as in stage 1) counts calls;
//! - the `fiDevice::GetDevice(path, read_only)` body records every logical path that names a
//!   changeset, with the registration count, frame and thread at that moment.
//!
//! After boot, from the script tick, it resolves the changeset path once (what VISE does before
//! publishing its device) and evaluates VISE's `slot_available_locked` mount-table rule without
//! taking the lock. Nothing is registered, mounted or written in the title.
use pengvin_mod::{Host, LogLevel, NativeMod, declare_mod, hooks::Regs};
use std::fmt::Write as _;
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering};
use std::sync::{Mutex, OnceLock};

const TIMESTAMP: u32 = 0x6af7_83d4;
const IMAGE_SIZE: u32 = 0x0b06_d000;

const REGISTER: usize = 0x0258_e220;
const REGISTER_PROLOGUE: [u8; 16] = [
    0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x48,
];
/// `jmp +0x0b` to the body, then int3 padding. Callers resolve through this thunk.
const GET_DEVICE_THUNK: usize = 0x0096_8480;
const GET_DEVICE_THUNK_BYTES: [u8; 5] = [0xe9, 0x0b, 0, 0, 0];
const GET_DEVICE: usize = 0x0096_8490;
/// push rsi; push rdi; push rbx; sub rsp,0x30. Whole instructions, nothing RIP-relative.
const GET_DEVICE_PROLOGUE: [u8; 7] = [0x56, 0x57, 0x53, 0x48, 0x83, 0xec, 0x30];

const MOUNT_LOCK: usize = 0x078f_5ed0;
const DEVICE_KINDS: &[(usize, &str)] = &[
    (0x062f_c550, "DStorage"), (0x062f_c810, "Relative"), (0x062f_cf00, "TcpIp"),
    (0x062f_d480, "Packfile"), (0x062f_dae0, "Local"), (0x062f_dd70, "Memory"),
    (0x062f_e000, "Count"), (0x062f_e290, "GrowBuffer"),
];

/// The file Vehicle Forge extends, and VISE's fallback name for the same changeset.
const CHANGESET: &str = "common:/changesets/ccs_core_vehicle_nonrpf.meta";
const FALLBACK: &str = "common:/changesets/ccs_core_vehicle.meta";

const MAX_PATH: usize = 192;
const MAX_EVENTS: usize = 256;
const FIRST_PATHS: u64 = 40;
/// Frames after the player is first ready before the final report.
const SETTLE_FRAMES: u32 = 600;

/// Reads a NUL-terminated string in 16-byte steps so a short path near the end of a mapping
/// still reads. Returns `None` when unreadable or longer than `MAX_PATH`.
pub fn c_string(at: usize, read: &dyn Fn(usize, &mut [u8]) -> bool) -> Option<String> {
    if at == 0 {
        return None;
    }
    let mut out = Vec::new();
    while out.len() < MAX_PATH {
        let mut chunk = [0u8; 16];
        // Never step past a 16-byte boundary in one read, so the read stays inside one page.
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

/// Paths worth recording: changeset documents, by directory or by their `ccs_` prefix.
pub fn interesting(path: &str) -> bool {
    let p = path.to_ascii_lowercase().replace('\\', "/");
    p.contains("changeset") || p.contains("/ccs_")
}

/// VISE `slot_available_locked(shared = true)` minus the lock-owner check, which only holds
/// inside the lock. Returns a verdict line.
pub fn slot_rule(base: usize, read: &dyn Fn(usize, &mut [u8]) -> bool) -> (bool, String) {
    let u32_at = |at: usize| {
        let mut b = [0u8; 4];
        read(at, &mut b).then(|| u32::from_le_bytes(b))
    };
    let u16_at = |at: usize| {
        let mut b = [0u8; 2];
        read(at, &mut b).then(|| u16::from_le_bytes(b))
    };
    let u64_at = |at: usize| {
        let mut b = [0u8; 8];
        read(at, &mut b).then(|| u64::from_le_bytes(b) as usize)
    };
    let lock = base + MOUNT_LOCK;
    let (Some(capacity), Some(count), Some(entries)) = (u32_at(lock - 16), u32_at(lock - 12), u64_at(lock - 8))
    else {
        return (false, "mount table unreadable".into());
    };
    if entries == 0 || capacity != 256 || count == 0 || count >= capacity {
        return (false, format!("mount table capacity={capacity} count={count} entries={entries:#x}"));
    }
    let prefix = b"common:/";
    let mut found = 0;
    for i in 0..count as usize {
        let entry = entries + 0x20 * i;
        let (Some(name), Some(len)) = (u64_at(entry), u16_at(entry + 10)) else {
            return (false, format!("mount {i} unreadable"));
        };
        if name == 0 || len == 0 {
            return (false, format!("mount {i} empty"));
        }
        let n = (len as usize).min(prefix.len());
        let mut value = vec![0u8; n];
        if !read(name, &mut value) || value.contains(&0) {
            return (false, format!("mount {i} name unreadable"));
        }
        for b in &mut value {
            *b = b.to_ascii_lowercase();
            if *b == b'\\' {
                *b = b'/';
            }
        }
        if value != prefix[..n] {
            continue;
        }
        if found > 0 || len as usize != prefix.len() {
            return (false, format!("mount {i} shares the common prefix with length {len}"));
        }
        let (mode, slots, used, list) =
            (u16_at(entry + 8), u32_at(entry + 16), u32_at(entry + 20), u64_at(entry + 24));
        if mode != Some(1) || slots != Some(2) || used != Some(2) || list.is_none_or(|l| l == 0) {
            return (false, format!("common:/ mode={mode:?} slots={slots:?} used={used:?} list={list:?}"));
        }
        found += 1;
    }
    if found == 1 {
        (true, format!("common:/ slot available (count {count}/{capacity}, one read-only entry with 2/2 providers)"))
    } else {
        (false, "no common:/ mount".into())
    }
}

struct Event {
    get_device_call: u64,
    register_calls: u64,
    frame: u32,
    ready: bool,
    tid: u32,
    read_only: u8,
    path: String,
}

struct State {
    register_calls: AtomicU64,
    get_device_calls: AtomicU64,
    get_device_at_first_register: AtomicU64,
    register_at_first_tick: AtomicU64,
    matches: AtomicU64,
    unreadable: AtomicU64,
    /// Latest tick frame plus one; 0 before the first tick.
    frame: AtomicU32,
    ready: AtomicBool,
    script_tid: AtomicU32,
    /// Thread currently resolving paths for the report; its calls are not recorded.
    self_tid: AtomicU32,
}

static STATE: State = State {
    register_calls: AtomicU64::new(0),
    get_device_calls: AtomicU64::new(0),
    get_device_at_first_register: AtomicU64::new(u64::MAX),
    register_at_first_tick: AtomicU64::new(u64::MAX),
    matches: AtomicU64::new(0),
    unreadable: AtomicU64::new(0),
    frame: AtomicU32::new(0),
    ready: AtomicBool::new(false),
    script_tid: AtomicU32::new(0),
    self_tid: AtomicU32::new(0),
};
static EVENTS: Mutex<Vec<Event>> = Mutex::new(Vec::new());
static FIRST: Mutex<Vec<(u64, String)>> = Mutex::new(Vec::new());
/// VISE's slot rule and thread at the first registration and when the target is resolved.
static CHECKPOINTS: Mutex<Vec<String>> = Mutex::new(Vec::new());

fn checkpoint(label: &str) {
    let Some(host) = HOST.get() else { return };
    let read = |at: usize, out: &mut [u8]| host.memory().read(at, out);
    let (ok, line) = slot_rule(host.title_base(), &read);
    let entry = format!(
        "{label}: tid={} registrations={} get_device={} slot={} {line}",
        tid(), STATE.register_calls.load(Ordering::Relaxed),
        STATE.get_device_calls.load(Ordering::Relaxed), if ok { "ok" } else { "NO" }
    );
    if let Ok(mut c) = CHECKPOINTS.lock() {
        c.push(entry);
    }
}
static HOST: OnceLock<Host> = OnceLock::new();

fn tid() -> u32 {
    let tid: u64;
    // SAFETY: gettid (186) takes no arguments and cannot fail.
    unsafe {
        std::arch::asm!("syscall", inlateout("rax") 186u64 => tid, out("rcx") _, out("r11") _,
                        options(nostack));
    }
    tid as u32
}

unsafe extern "C" fn before_register(_user: usize, _regs: *mut Regs) {
    // Exactly one thread wins the first call, and checks before the call is counted.
    let now = STATE.get_device_calls.load(Ordering::Relaxed);
    if STATE.register_calls.load(Ordering::Relaxed) == 0
        && STATE.get_device_at_first_register
            .compare_exchange(u64::MAX, now, Ordering::Relaxed, Ordering::Relaxed).is_ok()
    {
        checkpoint("first RegisterStreamingFile");
    }
    STATE.register_calls.fetch_add(1, Ordering::Relaxed);
}

unsafe extern "C" fn before_get_device(_user: usize, regs: *mut Regs) {
    let Some(regs) = (unsafe { regs.as_ref() }) else { return };
    let Some(host) = HOST.get() else { return };
    let self_tid = STATE.self_tid.load(Ordering::Relaxed);
    if self_tid != 0 && self_tid == tid() {
        return;
    }
    let n = STATE.get_device_calls.fetch_add(1, Ordering::Relaxed);
    let read = |at: usize, out: &mut [u8]| host.memory().read(at, out);
    let Some(path) = c_string(regs.rcx as usize, &read) else {
        STATE.unreadable.fetch_add(1, Ordering::Relaxed);
        return;
    };
    if n < FIRST_PATHS {
        if let Ok(mut first) = FIRST.lock() {
            first.push((n, path.clone()));
        }
    }
    if !interesting(&path) {
        return;
    }
    if path.eq_ignore_ascii_case(CHANGESET) {
        checkpoint("target changeset resolved");
    }
    if STATE.matches.fetch_add(1, Ordering::Relaxed) >= MAX_EVENTS as u64 {
        return;
    }
    let event = Event {
        get_device_call: n,
        register_calls: STATE.register_calls.load(Ordering::Relaxed),
        frame: STATE.frame.load(Ordering::Relaxed),
        ready: STATE.ready.load(Ordering::Relaxed),
        tid: tid(),
        read_only: regs.rdx as u8,
        path,
    };
    if let Ok(mut events) = EVENTS.lock() {
        events.push(event);
    }
}

struct Stage2 {
    host: Host,
    hooked: (bool, bool),
    /// Highest report phase written: 1 first tick, 2 player ready, 3 settled.
    reported: AtomicU32,
    ready_frame: AtomicU32,
}

impl Stage2 {
    fn write_report(&self, name: &str, body: &str) {
        let path = std::path::Path::new(self.host.data_dir()).join(name);
        if let Err(e) = std::fs::write(&path, body) {
            self.host.log(LogLevel::Warn, &format!("report {name}: {e}"));
        }
    }

    fn kind(&self, device: u64) -> String {
        let base = self.host.title_base();
        let mut b = [0u8; 8];
        if device == 0 || !self.host.memory().read(device as usize, &mut b) {
            return "none".into();
        }
        let vtable = u64::from_le_bytes(b) as usize;
        let name = vtable.checked_sub(base)
            .and_then(|r| DEVICE_KINDS.iter().find(|(k, _)| *k == r))
            .map_or("?", |(_, n)| n);
        format!("{device:#x} {name}")
    }

    /// Resolves `path` read-only through the title's own thunk, as VISE does from a script tick.
    fn resolve(&self, path: &str) -> String {
        let c = format!("{path}\0");
        STATE.self_tid.store(tid(), Ordering::Relaxed);
        // SAFETY: GetDevice(const char*, u8) is a lookup; the string lives across the call.
        let result = unsafe {
            self.host.memory().call_win64(self.host.title_base() + GET_DEVICE_THUNK,
                                          &[c.as_ptr() as u64, 1])
        };
        STATE.self_tid.store(0, Ordering::Relaxed);
        match result {
            Ok(device) => self.kind(device),
            Err(signal) => format!("fault signal {signal}"),
        }
    }

    fn report(&self, phase: u32, frame: u32) {
        let base = self.host.title_base();
        let read = |at: usize, out: &mut [u8]| self.host.memory().read(at, out);
        let mut body = format!(
            "stage2 phase={phase} frame={frame} hooks register={} get_device={}\n",
            self.hooked.0, self.hooked.1
        );
        let first_register = STATE.get_device_at_first_register.load(Ordering::Relaxed);
        let _ = writeln!(
            body,
            "RegisterStreamingFile calls={} at_first_tick={}\nGetDevice calls={} at_first_register={} \
             unreadable_paths={} changeset_matches={}\nscript_thread={} ready_frame={}",
            STATE.register_calls.load(Ordering::Relaxed),
            STATE.register_at_first_tick.load(Ordering::Relaxed),
            STATE.get_device_calls.load(Ordering::Relaxed),
            first_register,
            STATE.unreadable.load(Ordering::Relaxed),
            STATE.matches.load(Ordering::Relaxed),
            STATE.script_tid.load(Ordering::Relaxed),
            self.ready_frame.load(Ordering::Relaxed),
        );
        let _ = writeln!(body, "-- changeset paths (call#, registrations so far, when, thread, read_only, path)");
        if let Ok(events) = EVENTS.lock() {
            for e in events.iter() {
                let when = if e.frame == 0 {
                    if e.register_calls == 0 { "before first registration".to_string() }
                    else { "boot, during registration".to_string() }
                } else {
                    format!("tick frame {}{}", e.frame - 1, if e.ready { " ready" } else { "" })
                };
                let _ = writeln!(
                    body, "{:>9} {:>8} {:<32} tid={} ro={} {}{}",
                    e.get_device_call, e.register_calls, when, e.tid, e.read_only, e.path,
                    if e.path.eq_ignore_ascii_case(CHANGESET) { "   <== target" } else { "" }
                );
            }
            if events.is_empty() {
                let _ = writeln!(body, "(none)");
            }
        }
        let _ = writeln!(body, "-- first GetDevice paths");
        if let Ok(first) = FIRST.lock() {
            for (n, p) in first.iter() {
                let _ = writeln!(body, "{n:>4} {p}");
            }
        }
        let _ = writeln!(body, "-- checkpoints");
        if let Ok(c) = CHECKPOINTS.lock() {
            for line in c.iter() {
                let _ = writeln!(body, "{line}");
            }
        }
        let (ok, line) = slot_rule(base, &read);
        let _ = writeln!(body, "-- VISE slot rule (without lock owner): {} {line}", if ok { "ok" } else { "NO" });
        if phase == 3 {
            let _ = writeln!(body, "-- resolve from script tick");
            for path in [CHANGESET, FALLBACK] {
                let _ = writeln!(body, "{path} -> {}", self.resolve(path));
            }
        }
        self.write_report(&format!("stage2-phase{phase}.txt"), &body);
        self.host.log(LogLevel::Info, &format!("stage2 phase {phase} report written"));
    }
}

impl NativeMod for Stage2 {
    fn init(host: Host) -> Result<Self, String> {
        if host.title_timestamp() != TIMESTAMP || host.title_image_size() != IMAGE_SIZE {
            return Err(format!(
                "Expected build 1.0.2.1, found timestamp {:#x} size {:#x}",
                host.title_timestamp(), host.title_image_size()
            ));
        }
        let _ = HOST.set(host);
        let base = host.title_base();
        let read = |at: usize, out: &mut [u8]| host.memory().read(at, out);
        let matches = |rva: usize, bytes: &[u8]| {
            let mut got = vec![0u8; bytes.len()];
            read(base + rva, &mut got) && got == bytes
        };
        // The host verifies the prologue bytes again before patching.
        let register = matches(REGISTER, &REGISTER_PROLOGUE)
            && unsafe {
                host.hooks().stage_entry(base + REGISTER, &REGISTER_PROLOGUE, Some(before_register),
                                         None, 0, None)
            };
        let get_device = matches(GET_DEVICE_THUNK, &GET_DEVICE_THUNK_BYTES)
            && matches(GET_DEVICE, &GET_DEVICE_PROLOGUE)
            && unsafe {
                host.hooks().stage_entry(base + GET_DEVICE, &GET_DEVICE_PROLOGUE,
                                         Some(before_get_device), None, 0, None)
            };
        let s = Self {
            host,
            hooked: (register, get_device),
            reported: AtomicU32::new(0),
            ready_frame: AtomicU32::new(0),
        };
        let line = format!("stage2 init base={base:#x} hooks register={register} get_device={get_device}\n");
        s.write_report("stage2-init.txt", &line);
        host.log(if register && get_device { LogLevel::Info } else { LogLevel::Warn }, line.trim());
        Ok(s)
    }

    fn tick(&self, frame: u32, _dt: f64, ready: bool) {
        if STATE.frame.swap(frame.saturating_add(1), Ordering::Relaxed) == 0 {
            STATE.register_at_first_tick
                .store(STATE.register_calls.load(Ordering::Relaxed), Ordering::Relaxed);
            STATE.script_tid.store(tid(), Ordering::Relaxed);
        }
        if ready && !STATE.ready.swap(true, Ordering::Relaxed) {
            self.ready_frame.store(frame, Ordering::Relaxed);
        }
        let ready_frame = self.ready_frame.load(Ordering::Relaxed);
        let phase = match self.reported.load(Ordering::Acquire) {
            0 => 1,
            1 if ready => 2,
            2 if frame.wrapping_sub(ready_frame) >= SETTLE_FRAMES => 3,
            _ => return,
        };
        if self.reported.fetch_max(phase, Ordering::AcqRel) < phase {
            self.report(phase, frame);
        }
    }
}

declare_mod!(Stage2);

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashMap;

    fn reader(m: &HashMap<usize, u8>) -> impl Fn(usize, &mut [u8]) -> bool + '_ {
        move |at, out| {
            for (i, o) in out.iter_mut().enumerate() {
                match m.get(&(at + i)) {
                    Some(b) => *o = *b,
                    None => return false,
                }
            }
            true
        }
    }

    fn put(m: &mut HashMap<usize, u8>, at: usize, bytes: &[u8]) {
        for (i, b) in bytes.iter().enumerate() {
            m.insert(at + i, *b);
        }
    }

    #[test]
    fn strings_read_across_chunks_and_stop_at_unmapped_memory() {
        // Memory is mapped in whole 16-byte blocks, as real pages are (4096 is a multiple of 16).
        let mut m = HashMap::new();
        let at = 0x1009; // starts mid-block
        put(&mut m, 0x1000, &[0xcc; 9]);
        put(&mut m, at, CHANGESET.as_bytes());
        let end = at + CHANGESET.len();
        put(&mut m, end, &vec![0; 16 - (end & 15)]); // NUL, then the rest of the last block
        assert_eq!(c_string(at, &reader(&m)).as_deref(), Some(CHANGESET));
        let mut cut = HashMap::new();
        put(&mut cut, at, b"common:/no-terminator");
        assert_eq!(c_string(at, &reader(&cut)), None);
        assert_eq!(c_string(0, &reader(&m)), None);
        let mut long = HashMap::new();
        put(&mut long, 0x2000, &[b'a'; MAX_PATH + 32]);
        assert_eq!(c_string(0x2000, &reader(&long)), None);
    }

    #[test]
    fn changeset_paths_match_in_any_case_or_separator() {
        assert!(interesting(CHANGESET));
        assert!(interesting("COMMON:\\CHANGESETS\\x.meta"));
        assert!(interesting("dlc:/foo/ccs_core.meta"));
        assert!(!interesting("common:/data/handling.meta"));
        assert!(!interesting("platform:/models/accs_x.ydr"));
    }

    /// A mount table as stage 1 observed it: 35 mounts, common:/ at index 3 with 2/2 providers.
    fn table(common_used: u32, extra_common: bool) -> HashMap<usize, u8> {
        let base = 0x1_4000_0000;
        let mut m = HashMap::new();
        let entries = 0x9000_0000usize;
        let names = 0x9100_0000usize;
        let count = 35u32 + u32::from(extra_common);
        put(&mut m, base + MOUNT_LOCK - 16, &256u32.to_le_bytes());
        put(&mut m, base + MOUNT_LOCK - 12, &count.to_le_bytes());
        put(&mut m, base + MOUNT_LOCK - 8, &(entries as u64).to_le_bytes());
        for i in 0..count as usize {
            let name: &[u8] = match i {
                3 => b"common:/",
                4 => b"commoncrc:/",
                35 => b"COMMON:\\",
                _ => b"platform:/",
            };
            let e = entries + 0x20 * i;
            let n = names + 0x40 * i;
            put(&mut m, n, name);
            put(&mut m, e, &(n as u64).to_le_bytes());
            put(&mut m, e + 8, &1u16.to_le_bytes());
            put(&mut m, e + 10, &(name.len() as u16).to_le_bytes());
            put(&mut m, e + 16, &2u32.to_le_bytes());
            put(&mut m, e + 20, &(if i == 3 { common_used } else { 2 }).to_le_bytes());
            put(&mut m, e + 24, &0xa000_0000u64.to_le_bytes());
        }
        m
    }

    #[test]
    fn slot_rule_matches_vise() {
        let base = 0x1_4000_0000;
        assert!(slot_rule(base, &reader(&table(2, false))).0);
        // A third provider already on common:/, or a second common:/ mount, declines.
        assert!(!slot_rule(base, &reader(&table(3, false))).0);
        assert!(!slot_rule(base, &reader(&table(2, true))).0);
        assert!(!slot_rule(base, &|_, _| false).0);
    }

    #[test]
    fn prologue_is_whole_instructions() {
        // push rsi, push rdi, push rbx (1 byte each), sub rsp,imm8 (4 bytes).
        assert_eq!(GET_DEVICE_PROLOGUE.len(), 3 + 4);
        assert_eq!(GET_DEVICE_THUNK + 5 + 0x0b, GET_DEVICE);
    }
}
