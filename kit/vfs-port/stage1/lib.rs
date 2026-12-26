//! Stage 1 of the VISE registration port: read-only checks of every 1.0.2.1 address that
//! `vise-vfs` relies on, plus a pass-through entry hook on
//! `strPackfileManager::RegisterStreamingFile` that only counts calls.
//!
//! Nothing is registered, mounted, written or called in the title. Addresses come from VISE
//! `9e52e7e687` (MIT): `docs/re-deep/rage9-fidevice-vfs-1.0.2.1.md` and `plugins/vise-vfs/src`.
use pengvin_mod::{Host, LogLevel, NativeMod, declare_mod, hooks::Regs};
use std::fmt::Write as _;
use std::sync::OnceLock;
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering};

const TIMESTAMP: u32 = 0x6af7_83d4;
const IMAGE_SIZE: u32 = 0x0b06_d000;

/// `strPackfileManager::RegisterStreamingFile(uint32_t* out, uint32_t handle)`.
const REGISTER: usize = 0x0258_e220;
/// Whole instructions, no RIP-relative operands: push r15..rbx, sub rsp,0x48.
const REGISTER_PROLOGUE: [u8; 16] = [
    0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x48,
];
const REGISTER_NEXT: [u8; 3] = [0x49, 0x89, 0xce];

/// Globals read after boot.
const RAW_STREAMER: usize = 0x07bc_7fc0;
const RAW_STREAMER_VTABLE: usize = 0x0631_cdd0;
const DEVICE_LOCAL: usize = 0x078f_5eb0;
const MOUNT_LOCK: usize = 0x078f_5ed0;
const MODULE_TABLE: usize = 0x0764_aa10;

pub struct Code {
    pub name: &'static str,
    pub rva: usize,
    pub bytes: &'static [u8],
}

/// Prologues `vise-vfs` compares before using each function.
pub const CODE: &[Code] = &[
    Code { name: "RegisterStreamingFile", rva: REGISTER, bytes: &REGISTER_PROLOGUE },
    Code { name: "RegisterStreamingFile+0x10", rva: REGISTER + 0x10, bytes: &REGISTER_NEXT },
    Code {
        name: "fiDevice::GetDevice thunk",
        rva: 0x0096_8480,
        bytes: &[0xe9, 0x0b, 0, 0, 0, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc],
    },
    Code { name: "fiDeviceRelative ctor", rva: 0x0165_fa50, bytes: b"\x56\x48\x83\xec\x20\x48\x89\xce" },
    Code { name: "fiDeviceRelative::Init", rva: 0x028c_b210, bytes: b"\x41\x56\x56\x57\x53\x48\x81\xec" },
    Code { name: "fiDeviceRelative::MountAs", rva: 0x01fb_2210, bytes: b"\x56\x57\x53\x48\x83\xec\x20\x44" },
    Code { name: "mount table add", rva: 0x012c_5670, bytes: b"\x41\x57\x41\x56\x41\x55\x41\x54" },
    Code { name: "recursive lock", rva: 0x0000_4b40, bytes: b"\x41\x57\x41\x56\x56\x57\x55\x53" },
    Code { name: "recursive unlock", rva: 0x04d9_dab0, bytes: b"\x48\x8b\x01\xff\x49\x10\x75\x2a" },
    Code { name: "fiDeviceRelative dtor", rva: 0x057f_6c30, bytes: b"\x48\x8d\x05\xd9\x5b\xb0\x00\x48" },
];

pub struct Table {
    pub name: &'static str,
    pub rva: usize,
    /// (slot offset, expected function RVA)
    pub slots: &'static [(usize, usize)],
}

pub const TABLES: &[Table] = &[
    Table {
        name: "fiDeviceLocal",
        rva: 0x062f_dae0,
        slots: &[(0x20, 0x0588_c430), (0x50, 0x0031_42e0), (0x88, 0x028c_8400),
                 (0x168, 0x0573_d7f0), (0x1a8, 0x028c_6a60), (0x1f0, 0x028c_86f0)],
    },
    Table {
        name: "fiDeviceRelative",
        rva: 0x062f_c810,
        slots: &[(0x20, 0x0175_b840), (0x50, 0x0031_3ef0), (0x88, 0x0004_8c30),
                 (0x168, 0x0056_f0e0), (0x1a8, 0x028c_8040)],
    },
    Table {
        name: "RawStreamer",
        rva: RAW_STREAMER_VTABLE,
        slots: &[(0x2a8, 0x013d_ef20), (0x2b0, 0x009e_d480), (0x2b8, 0x01fb_f160),
                 (0x2c0, 0x02a8_9930), (0x308, 0x000f_63b0), (0x318, 0x02a8_9a40)],
    },
];

/// Known vtables, to name mounted devices in the report.
const DEVICE_KINDS: &[(usize, &str)] = &[
    (0x062f_c550, "DStorage"), (0x062f_c810, "Relative"), (0x062f_cf00, "TcpIp"),
    (0x062f_d480, "Packfile"), (0x062f_dae0, "Local"), (0x062f_dd70, "Memory"),
    (0x062f_e000, "Count"), (0x062f_e290, "GrowBuffer"),
];

/// Runs every static check. `read` fills a buffer from title memory or returns false.
pub fn check(base: usize, read: &dyn Fn(usize, &mut [u8]) -> bool) -> (usize, Vec<String>) {
    let mut failed = 0;
    let mut lines = Vec::new();
    let mut record = |ok: bool, line: String| {
        failed += usize::from(!ok);
        lines.push(format!("{} {line}", if ok { "ok  " } else { "FAIL" }));
    };
    for c in CODE {
        let mut got = vec![0u8; c.bytes.len()];
        let ok = read(base + c.rva, &mut got) && got == c.bytes;
        record(ok, format!("code {} @{:#010x} {}", c.name, c.rva, hex(&got)));
    }
    for t in TABLES {
        for &(slot, want) in t.slots {
            let got = word(read, base + t.rva + slot);
            let ok = got == Some((base + want) as u64);
            record(ok, format!("vtable {}+{slot:#x} -> {}", t.name, rva(got, base)));
        }
    }
    (failed, lines)
}

fn word(read: &dyn Fn(usize, &mut [u8]) -> bool, at: usize) -> Option<u64> {
    let mut b = [0u8; 8];
    read(at, &mut b).then(|| u64::from_le_bytes(b))
}

fn rva(value: Option<u64>, base: usize) -> String {
    match value {
        Some(v) if v as usize >= base => format!("{:#010x}", v as usize - base),
        Some(v) => format!("abs {v:#x}"),
        None => "unreadable".into(),
    }
}

fn hex(b: &[u8]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect::<Vec<_>>().join(" ")
}

/// Runtime snapshot of the globals Layer 2 uses. Reads only.
pub fn snapshot(base: usize, read: &dyn Fn(usize, &mut [u8]) -> bool) -> Vec<String> {
    let mut out = Vec::new();
    let kind = |v: Option<u64>| {
        v.and_then(|v| (v as usize).checked_sub(base))
            .and_then(|r| DEVICE_KINDS.iter().find(|(k, _)| *k == r).map(|(_, n)| *n))
            .unwrap_or("?")
    };
    let streamer = word(read, base + RAW_STREAMER);
    let table = streamer.filter(|&p| p != 0).and_then(|p| word(read, p as usize));
    out.push(format!(
        "RawStreamer::sm_Instance={:#x} vtable={} expected={:#010x}",
        streamer.unwrap_or(0), rva(table, base), RAW_STREAMER_VTABLE
    ));
    let local = word(read, base + DEVICE_LOCAL);
    out.push(format!("fiDeviceLocal::sm_Instance vtable={} ({})", rva(local, base), kind(local)));
    let u32_at = |at: usize| {
        let mut b = [0u8; 4];
        read(at, &mut b).then(|| u32::from_le_bytes(b))
    };
    let capacity = u32_at(base + MOUNT_LOCK - 16);
    let count = u32_at(base + MOUNT_LOCK - 12);
    let entries = word(read, base + MOUNT_LOCK - 8).unwrap_or(0) as usize;
    out.push(format!("mounts capacity={capacity:?} count={count:?} table={entries:#x}"));
    if entries != 0 {
        for i in 0..count.unwrap_or(0).min(64) as usize {
            let e = entries + 0x20 * i;
            let name = word(read, e).unwrap_or(0) as usize;
            let mut meta = [0u8; 16];
            if name == 0 || !read(e + 8, &mut meta) {
                out.push(format!("  mount {i}: unreadable"));
                continue;
            }
            let len = u16::from_le_bytes([meta[2], meta[3]]) as usize;
            let mut prefix = vec![0u8; len.min(64)];
            read(name, &mut prefix);
            let devices = i32::from_le_bytes(meta[12..16].try_into().unwrap());
            let list = word(read, e + 24).unwrap_or(0) as usize;
            let kinds: Vec<&str> = (0..devices.clamp(0, 8) as usize)
                .map(|d| kind(word(read, list + 8 * d).and_then(|p| word(read, p as usize))))
                .collect();
            out.push(format!(
                "  mount {i}: {:?} read_only={} capacity={} devices={devices} {kinds:?}",
                String::from_utf8_lossy(&prefix), u16::from_le_bytes([meta[0], meta[1]]),
                u32::from_le_bytes(meta[8..12].try_into().unwrap())
            ));
        }
    }
    let mut modules = 0;
    for t in [3u32, 11] {
        let module = word(read, base + MODULE_TABLE + 8 * t as usize).unwrap_or(0) as usize;
        let base_index = if module != 0 { u32_at(module + 8) } else { None };
        out.push(format!(
            "streaming module type {t}: {module:#x} vtable={} base_index={base_index:?}",
            rva(word(read, module).filter(|_| module != 0), base)
        ));
    }
    for t in 0..255usize {
        modules += usize::from(word(read, base + MODULE_TABLE + 8 * t).is_some_and(|p| p != 0));
    }
    out.push(format!("streaming module table: {modules}/255 non-null"));
    out
}

struct Calls {
    total: AtomicU64,
    packfile: AtomicU64,
    raw: AtomicU64,
    first_handle: AtomicU32,
    max_collection: AtomicU32,
    before_tick: AtomicU64,
    streamer_at_first: AtomicU64,
    ticking: AtomicBool,
}

static CALLS: Calls = Calls {
    total: AtomicU64::new(0),
    packfile: AtomicU64::new(0),
    raw: AtomicU64::new(0),
    first_handle: AtomicU32::new(u32::MAX),
    max_collection: AtomicU32::new(0),
    before_tick: AtomicU64::new(0),
    streamer_at_first: AtomicU64::new(u64::MAX),
    ticking: AtomicBool::new(false),
};
static HOST: OnceLock<Host> = OnceLock::new();

/// Pass-through: reads `rdx` (the handle) and counts. Never changes registers.
unsafe extern "C" fn before_register(_user: usize, regs: *mut Regs) {
    let Some(regs) = (unsafe { regs.as_ref() }) else { return };
    let handle = regs.rdx as u32;
    if CALLS.total.fetch_add(1, Ordering::Relaxed) == 0 {
        CALLS.first_handle.store(handle, Ordering::Relaxed);
        if let Some(host) = HOST.get() {
            let mut b = [0u8; 8];
            if host.memory().read(host.title_base() + RAW_STREAMER, &mut b) {
                CALLS.streamer_at_first.store(u64::from_le_bytes(b), Ordering::Relaxed);
            }
        }
    }
    if handle >> 16 == 0 {
        CALLS.raw.fetch_add(1, Ordering::Relaxed);
    } else {
        CALLS.packfile.fetch_add(1, Ordering::Relaxed);
    }
    CALLS.max_collection.fetch_max(handle >> 16, Ordering::Relaxed);
    if !CALLS.ticking.load(Ordering::Relaxed) {
        CALLS.before_tick.fetch_add(1, Ordering::Relaxed);
    }
}

struct Stage1 {
    host: Host,
    static_failures: usize,
    hooked: bool,
    reported: AtomicU32,
}

impl Stage1 {
    fn reader(&self) -> impl Fn(usize, &mut [u8]) -> bool + '_ {
        move |at, out| self.host.memory().read(at, out)
    }

    fn write_report(&self, name: &str, body: &str) {
        let path = std::path::Path::new(self.host.data_dir()).join(name);
        if let Err(e) = std::fs::write(&path, body) {
            self.host.log(LogLevel::Warn, &format!("report {name}: {e}"));
        }
    }
}

impl NativeMod for Stage1 {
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
        let (failed, lines) = check(base, &read);
        let mut body = format!("stage1 init base={base:#x} failures={failed}\n");
        for l in &lines {
            let _ = writeln!(body, "{l}");
        }
        // Stage the hook only when the prologue matched; the host verifies the bytes again.
        let prologue_ok = !lines.is_empty() && lines[0].starts_with("ok");
        let hooked = prologue_ok
            && unsafe {
                host.hooks().stage_entry(
                    base + REGISTER, &REGISTER_PROLOGUE, Some(before_register), None, 0, None,
                )
            };
        let _ = writeln!(body, "hook RegisterStreamingFile staged={hooked}");
        let s = Self { host, static_failures: failed, hooked, reported: AtomicU32::new(0) };
        s.write_report("stage1-init.txt", &body);
        host.log(
            if failed == 0 && hooked { LogLevel::Info } else { LogLevel::Warn },
            &format!("static checks: {failed} failures, hook staged={hooked}"),
        );
        Ok(s)
    }

    fn tick(&self, frame: u32, _dt: f64, ready: bool) {
        CALLS.ticking.store(true, Ordering::Relaxed);
        // Report once at the first tick and once when the player is ready.
        // Phase 1 is the first tick of any kind; phase 2 is the first with the player ready.
        let phase = if ready && self.reported.load(Ordering::Acquire) >= 1 { 2 } else { 1 };
        if self.reported.fetch_max(phase, Ordering::AcqRel) >= phase {
            return;
        }
        let base = self.host.title_base();
        let read = self.reader();
        let (failed, lines) = check(base, &read);
        let mut body = format!(
            "stage1 tick phase={phase} frame={frame} static_failures_at_init={} now={failed}\n",
            self.static_failures
        );
        // After boot the staged hook's jump replaces the RegisterStreamingFile prologue.
        let hook_jump = |l: &&String| self.hooked && l.contains("code RegisterStreamingFile @");
        let mut unexpected = 0;
        for l in lines.iter().filter(|l| l.starts_with("FAIL")) {
            let jump = hook_jump(&l);
            unexpected += usize::from(!jump);
            let _ = writeln!(body, "{l}{}", if jump { " (expected: our hook)" } else { "" });
        }
        let _ = writeln!(body, "unexpected failures after boot: {unexpected}");
        let _ = writeln!(
            body,
            "RegisterStreamingFile hooked={} calls={} packfile={} raw={} before_first_tick={} \
             first_handle={:#x} max_collection={} RawStreamer_at_first_call={:#x}",
            self.hooked,
            CALLS.total.load(Ordering::Relaxed),
            CALLS.packfile.load(Ordering::Relaxed),
            CALLS.raw.load(Ordering::Relaxed),
            CALLS.before_tick.load(Ordering::Relaxed),
            CALLS.first_handle.load(Ordering::Relaxed),
            CALLS.max_collection.load(Ordering::Relaxed),
            CALLS.streamer_at_first.load(Ordering::Relaxed),
        );
        for l in snapshot(base, &read) {
            let _ = writeln!(body, "{l}");
        }
        self.write_report(&format!("stage1-tick{phase}.txt"), &body);
        self.host.log(LogLevel::Info, &format!("stage1 phase {phase} report written"));
    }
}

declare_mod!(Stage1);

#[cfg(test)]
mod tests {
    use super::*;

    /// A fake title image holding exactly the expected bytes and vtable words.
    fn image(base: usize) -> std::collections::HashMap<usize, u8> {
        let mut m = std::collections::HashMap::new();
        for c in CODE {
            for (i, b) in c.bytes.iter().enumerate() {
                m.insert(base + c.rva + i, *b);
            }
        }
        for t in TABLES {
            for &(slot, f) in t.slots {
                for (i, b) in ((base + f) as u64).to_le_bytes().iter().enumerate() {
                    m.insert(base + t.rva + slot + i, *b);
                }
            }
        }
        m
    }

    fn reader(m: &std::collections::HashMap<usize, u8>) -> impl Fn(usize, &mut [u8]) -> bool + '_ {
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

    #[test]
    fn exact_image_passes_and_every_change_fails() {
        let base = 0x1_4000_0000;
        let good = image(base);
        let (failed, lines) = check(base, &reader(&good));
        assert_eq!(failed, 0, "{lines:#?}");
        let total = lines.len();
        assert_eq!(total, CODE.len() + TABLES.iter().map(|t| t.slots.len()).sum::<usize>());
        // Flip one byte of each code entry and of each vtable word in turn.
        let mut targets: Vec<usize> = CODE.iter().map(|c| base + c.rva).collect();
        targets.extend(TABLES.iter().flat_map(|t| t.slots.iter().map(move |s| base + t.rva + s.0)));
        for at in targets {
            let mut bad = good.clone();
            *bad.get_mut(&at).unwrap() ^= 0x01;
            let (failed, _) = check(base, &reader(&bad));
            assert!(failed >= 1, "change at {at:#x} went unnoticed");
        }
        // Unreadable memory fails rather than passing.
        let (failed, _) = check(base, &|_, _| false);
        assert_eq!(failed, total);
    }

    #[test]
    fn prologue_is_whole_instructions() {
        // push r15,r14,r13,r12 (2 bytes each), push rsi,rdi,rbp,rbx (1 each), sub rsp,imm8 (4).
        assert_eq!(2 * 4 + 4 + 4, REGISTER_PROLOGUE.len());
        assert_eq!(&REGISTER_PROLOGUE[12..], &[0x48, 0x83, 0xec, 0x48]);
    }
}
