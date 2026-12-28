//! Stage 3 of the VISE registration port: register one Vehicle Forge add-on set on PengVIn.
//!
//! What it changes, and only after every check passes:
//! 1. An in-memory PengVIn read override for exactly one `packs.rpf` entry (the vehicle metadata
//!    body at `0xA934010`), allowed by the user on 21 Dec 2026 because it is fully reversible: no
//!    file is written, and disabling the mod restores stock reads. The stock entry's SHA-256 must
//!    match first, so a game update switches the override off instead of mixing data.
//! 2. On the first `RegisterStreamingFile` call (before the changeset is read, per stage 2), a
//!    `fiDeviceRelative` mounted at `common:/` over the mod's `provider/` folder, as VISE's
//!    `NativeProbe1021::publish_control(shared=true)` does.
//! 3. The add-on fragments, registered as VISE's `register_startup_fragments_1021` does, plus
//!    the set's ray-tracing structures (`<stem>{,_hi,_mid}.zbft`, type 17) when present. If the
//!    title rejects those before anything is registered, only they are skipped.
//!
//! 4. Display names from the set's `vehicles.lang`, served only where the title's own text lookup
//!    misses one of the add-on's labels (see `labels.rs`). Enabled after step 3 succeeds.
//!
//! 5. The textures the add-on models name are requested from the title (see `textures.rs`), when the set has a
//!    `textures.tsv`.
//!
//! If step 2 or 3 fails, the override is removed before the title reads that entry, so the title
//! boots with stock data. Addresses and checks come from VISE `9e52e7e687` (MIT).
use pengvin_mod::events::{FileWatcher, ReadInfo, ReadPlan};
use pengvin_mod::{Host, LogLevel, NativeMod, declare_mod, hooks::Regs};
use std::fmt::Write as _;
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering};
use std::sync::{Mutex, OnceLock};

mod labels;
mod lids;
mod sound;
mod streets;
mod textures;
mod twins;
mod sha256;

const TIMESTAMP: u32 = 0x6af7_83d4;
const IMAGE_SIZE: u32 = 0x0b06_d000;

// --- metadata body -------------------------------------------------------------------------
pub const BODY_OFFSET: u64 = 0x0a93_4010;
pub const BODY_STORED: usize = 9_105_758;
pub const PACKS_SIZE: u64 = 4_798_213_264;
pub const STOCK_BODY_SHA256: &str = "76db5d377e2347ddace23387c999fedfaf57deec7d555f1aec9cb654a54a76c0";
/// SHA-256 of the stock entry after zlib (Vehicle Forge `metadata_append.BASE_SHA`).
pub const STOCK_DECODED_SHA256: &str = "717a52e0b179bbf69d17e1f9d8a330000bc6868a20069e616e0f0629a556d83b";
pub const BODY_PLAIN: usize = 26_083_328;

// --- code ----------------------------------------------------------------------------------
const REGISTER: usize = 0x0258_e220;
const REGISTER_PROLOGUE: [u8; 16] = [
    0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x48,
];
const GET_DEVICE: usize = 0x0096_8480; // thunk; callers resolve through it
const DEVICE_CTOR: usize = 0x0165_fa50;
const DEVICE_INIT: usize = 0x028c_b210;
const DEVICE_MOUNT_AS: usize = 0x01fb_2210;
const DEVICE_DTOR: usize = 0x057f_6c30;
const LOCK: usize = 0x0000_4b40;
const UNLOCK: usize = 0x04d9_dab0;
const GET_MODULE: usize = 0x055a_ec90;
const MAKE_STR_INDEX: usize = 0x04d9_edb0;

/// Prologues checked before anything is called (stage 1 list plus the streaming helpers).
const CODE: &[(usize, &[u8])] = &[
    (REGISTER, &REGISTER_PROLOGUE),
    (GET_DEVICE, &[0xe9, 0x0b, 0, 0, 0]),
    (DEVICE_CTOR, b"\x56\x48\x83\xec\x20\x48\x89\xce"),
    (DEVICE_INIT, b"\x41\x56\x56\x57\x53\x48\x81\xec"),
    (DEVICE_MOUNT_AS, b"\x56\x57\x53\x48\x83\xec\x20\x44"),
    (0x012c_5670, b"\x41\x57\x41\x56\x41\x55\x41\x54"),
    (LOCK, b"\x41\x57\x41\x56\x56\x57\x55\x53"),
    (UNLOCK, b"\x48\x8b\x01\xff\x49\x10\x75\x2a"),
    (DEVICE_DTOR, b"\x48\x8d\x05\xd9\x5b\xb0\x00\x48"),
];

// --- data ----------------------------------------------------------------------------------
const DEVICE_LOCAL: usize = 0x078f_5eb0;
const DEVICE_LOCAL_VTABLE: usize = 0x062f_dae0;
const DEVICE_RELATIVE_VTABLE: usize = 0x062f_c810;
const MOUNT_LOCK: usize = 0x078f_5ed0;
const RAW_STREAMER: usize = 0x07bc_7fc0;
const RAW_STREAMER_VTABLE: usize = 0x0631_cdd0;
/// RawStreamer virtuals: (slot, expected RVA).
const RAW_ENTRY_INDEX: (usize, usize) = (0x2a8, 0x013d_ef20);
const RAW_HASH32: (usize, usize) = (0x2b0, 0x009e_d480);
const RAW_HASH64: (usize, usize) = (0x2b8, 0x01fb_f160);
const RAW_TYPE: (usize, usize) = (0x2c0, 0x02a8_9930);
const RAW_IS_RESOURCE: (usize, usize) = (0x308, 0x000f_63b0);
const LOCAL_SLOTS: [(usize, usize); 4] =
    [(0x20, 0x0588_c430), (0x50, 0x0031_42e0), (0x88, 0x028c_8400), (0x168, 0x0573_d7f0)];

const INVALID_ENTRY: u16 = 0xffff;
const INVALID_LOCAL: u32 = 0x003f_ffff;
const INVALID_STR: u32 = 0xffff_ffff;

const CHANGESET: &str = "common:/changesets/ccs_core_vehicle_nonrpf.meta";
const FALLBACK: &str = "common:/changesets/ccs_core_vehicle.meta";
const PREFIX: &str = "common:/";

// --- natives (same hashes as phoenix77gt/drive) --------------------------------------------
const IS_MODEL_VALID: u64 = 0xf848_f103_c6d3_7271;
const IS_MODEL_A_VEHICLE: u64 = 0xd218_24f5_cab0_9d98;
const STOCK_PHOENIX: u64 = 0x7d40_9a35_dad5_745b;
const STOCK_BLISTA: u64 = 0x2c2a_ed8c_dc20_8c27;

const DOES_TEXT_LABEL_EXIST: u64 = 0x8ba6_c1b4_5c84_9525;

const SETTLE_FRAMES: u32 = 600;

/// Streaming type of a vehicle ray-tracing structure (`.#bft`, `core_bvh4.rpf`).
pub const RT_TYPE: u32 = 17;
/// The coarse shape that stands for a car far away and in its first second; its type record names it (`5749bd29`).
pub const FAR_TYPE: u32 = 2;
const FAR: &str = "_batchlod.zdr";
/// The definition that makes the far shape a model: without it the title knows the file but never asks for it. The title
/// loads such definitions only on request. How that is done comes from VISE `9e52e7e687` (MIT, `seh_request_map_types`).
pub const DEFINITION_TYPE: u32 = 74;
const DEFINITION: &str = "_batchlod.ztyp";
const DEFINITIONS: usize = 0x07c2_1ac8;
const DEFINITIONS_VTABLE: usize = 0x061c_eea0;
const STREAMING_MANAGER: usize = 0x0764_b240;
const MODULE_SLOT: usize = 0x04da_24a0;
const KEEP_DEFINITION: usize = 0x01a2_4810;
static KEPT: AtomicBool = AtomicBool::new(false);
const DEFINITION_CODE: [(usize, &[u8]); 2] = [
    (MODULE_SLOT, &[0x89, 0xd0, 0x25, 0xff, 0xff, 0x3f, 0, 0x3d, 0xff, 0xff, 0x3f, 0, 0x74, 0x26, 0x48, 0x8b]),
    (KEEP_DEFINITION, &[0x41, 0x56, 0x56, 0x57, 0x53, 0x48, 0x83, 0xec, 0x28, 0x49, 0x89, 0xce, 0x48, 0x89, 0xd3, 0x4c]),
];
/// Name (64-bit hash) to model: number, record. The second one searches the list of fixed models.
const MODEL_BY_NAME: usize = 0x000b_f810;
const MODEL_BY_NAME_2: usize = 0x00e2_a370;
const NO_MODEL: u32 = 0x3f_ffff;
const MODEL_CODE: [(usize, &[u8]); 2] = [(0xbf810, &[0x56, 0x57, 0x55, 0x53, 0x48, 0x85, 0xc9, 0x74, 0x4b, 0x44, 0x8b, 0x15, 0xb4, 0x64, 0x61, 0x7]), (0xe2a370, &[0x56, 0x57, 0x53, 0x44, 0x8b, 0xd, 0x5a, 0xb9, 0x8a, 0x6, 0x49, 0x89, 0xd0, 0x48, 0x89, 0xd0])];
/// A far shape is drawn through a batch. The title makes one per car record in a single walk at its start (0x1aae040) and
/// fills in the shape's model, if it is known by then; ours isn't, and nothing tries again. `FILL_BATCH` and `LINK_BATCH`
/// are the two steps of that walk that were left out, `BATCH_OF` gives a record's batch or -1.
const FILL_BATCH: usize = 0x0066_df40;
const LINK_BATCH: usize = 0x020a_af10;
const BATCH_OF: usize = 0x0084_65d0;
/// Every user of the batches takes this lock.
const BATCH_LOCK: usize = 0x07f5_6698;
const BATCHES: usize = 0x08d7_a9f8;
const BATCH_COUNT: usize = 0x08d7_a9f4;
const FAR_NAME: usize = 0x2a0;
static BATCHED: AtomicBool = AtomicBool::new(false);
const BATCH_CODE: [(usize, &[u8]); 3] = [
    (FILL_BATCH, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x68]),
    (LINK_BATCH, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x81, 0xec, 0x88]),
    (BATCH_OF, &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28, 0x49, 0x89, 0xd1, 0x48, 0x8d, 0x54, 0x24, 0x20, 0xe8, 0x5d]),
];
/// Two stock ones, only looked up, for comparison.
const FAR_STOCK: [(&str, u64); 2] = [("vitello", 0x3622_6b8c_d59a_25fd), ("mule", 0x97b0_473c_e1ae_a3ed)];

/// One row of Vehicle Forge's `resources.tsv`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Fragment {
    pub name: String,
    pub expected: u64,
    pub type_id: u32,
}

/// Parses `resources.tsv` with VISE's `parse_startup_resource_manifest` rules: a closed set of
/// complete stems, or nothing.
pub fn parse_resources(text: &str) -> Result<Vec<Fragment>, String> {
    let mut out: Vec<Fragment> = Vec::new();
    for line in text.lines() {
        let fields: Vec<&str> = line.split_whitespace().collect();
        let [name, hex] = fields[..] else { return Err(format!("malformed row {line:?}")) };
        let dot = name.find('.');
        let rt = name.ends_with(".zbft");
        if name.len() > 80 || name.len() < 5 || dot != Some(name.len() - if rt || name.ends_with(DEFINITION) { 5 } else { 4 })
            || !name.bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'_' || b == b'.')
            || !hex.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
            || out.iter().any(|f| f.name == name)
        {
            return Err(format!("malformed row {line:?}"));
        }
        let meta = name.ends_with("_vehicleinfostr.zmt") || name.ends_with("_handlinginfo.zmt");
        let far = name.ends_with(FAR);
        let definition = name.ends_with(DEFINITION);
        if (!meta && !rt && !far && !definition && !name.ends_with(".zft")) || hex.len() != if meta { 8 } else { 16 } {
            return Err(format!("unexpected file {name}"));
        }
        let expected = u64::from_str_radix(hex, 16).map_err(|e| e.to_string())?;
        out.push(Fragment { name: name.into(), expected, type_id: if meta { 11 } else if rt { RT_TYPE } else if far { FAR_TYPE } else if definition { DEFINITION_TYPE } else { 3 } });
    }
    if out.is_empty() {
        return Err("empty resource list".into());
    }
    let has = |n: &str| out.iter().any(|f| f.name == n);
    let mut accounted = 0;
    for f in &out {
        let Some(stem) = f.name.strip_suffix("_vehicleinfostr.zmt") else { continue };
        if !has(&format!("{stem}.zft")) || !has(&format!("{stem}_hi.zft")) || !has(&format!("{stem}_mid.zft")) {
            return Err(format!("incomplete set for {stem}"));
        }
        accounted += 4 + usize::from(has(&format!("{stem}_handlinginfo.zmt")));
        let rt = ["", "_hi", "_mid"].map(|s| has(&format!("{stem}{s}.zbft")));
        if rt.iter().any(|&x| x) && !rt.iter().all(|&x| x) {
            return Err(format!("incomplete ray-tracing set for {stem}"));
        }
        accounted += if rt[0] { 3 } else { 0 };
        let far = [FAR, DEFINITION].map(|s| has(&format!("{stem}{s}")));
        if far[1] && !far[0] {
            return Err(format!("{stem}: a far shape's definition without its file"));
        }
        accounted += far.into_iter().filter(|x| *x).count();
        // Workshop parts of the car: one model file each, named after it (`stem_spoiler_a.zft`).
        let part = format!("{stem}_");
        accounted += out.iter().filter(|f| f.type_id == 3 && f.name.starts_with(&part)
            && !["_hi.zft", "_mid.zft"].iter().any(|s| f.name == format!("{stem}{s}"))).count();
    }
    if accounted != out.len() {
        return Err("files outside a complete set".into());
    }
    Ok(out)
}

/// `key=value` lines written by `tools/run.py` next to the mod.
pub fn parse_config(text: &str) -> Result<(String, String, String), String> {
    let mut packs = None;
    let mut override_sha = None;
    let mut body_sha = None;
    for line in text.lines().map(str::trim).filter(|l| !l.is_empty() && !l.starts_with('#')) {
        match line.split_once('=') {
            Some(("packs", v)) => packs = Some(v.to_string()),
            Some(("override_sha256", v)) => override_sha = Some(v.to_ascii_lowercase()),
            Some(("body_sha256", v)) => body_sha = Some(v.to_ascii_lowercase()),
            Some(("relatch", _)) => {} // lids.rs
            Some(("sound", _)) => {} // sound.rs
            Some(("unregistered" | "undeclared", _)) => {} // left_out()
            _ => return Err(format!("unknown line {line:?}")),
        }
    }
    let packs = packs.filter(|p| p.starts_with('/')).ok_or("missing absolute packs path")?;
    let sha = override_sha.filter(|s| s.len() == 64).ok_or("missing override_sha256")?;
    let body = body_sha.filter(|s| s.len() == 64).ok_or("missing body_sha256")?;
    Ok((packs, sha, body))
}

/// File names an experiment leaves out (`leaveout.py`): not registered, or known to miss in the changeset.
pub fn left_out<'a>(text: &'a str, key: &str) -> Vec<&'a str> {
    text.lines().filter_map(|l| l.trim().split_once('=')).filter(|(k, _)| *k == key).map(|(_, v)| v).collect()
}

/// The relative device root in title form. `Z:` is Linux `/` under PengVIn. The title copies it
/// into the 0x100 bytes at device+0x10.
pub fn title_root(linux: &str) -> Option<String> {
    let root = format!("Z:{}", linux.trim_end_matches('/'));
    (linux.starts_with('/') && root.len() < 240 && root.is_ascii() && !root.contains('\\'))
        .then_some(root)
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

fn cstr(s: &str) -> Vec<u8> {
    let mut v = s.as_bytes().to_vec();
    v.push(0);
    v
}

/// Storage for the published device. Never freed (VISE keeps its page until process exit).
#[repr(C, align(16))]
struct DeviceStorage([u8; 0x118]);

struct Registrar {
    host: Host,
    base: usize,
    root: Vec<u8>,
    fragments: Vec<Fragment>,
}

impl Registrar {
    fn word(&self, at: usize) -> Option<usize> {
        let mut b = [0u8; 8];
        self.host.memory().read(at, &mut b).then(|| u64::from_le_bytes(b) as usize)
    }

    fn u32_at(&self, at: usize) -> Option<u32> {
        let mut b = [0u8; 4];
        self.host.memory().read(at, &mut b).then(|| u32::from_le_bytes(b))
    }

    fn call(&self, func: usize, args: &[u64]) -> Result<u64, String> {
        // SAFETY: every target is a verified 1.0.2.1 function with VISE's signature; the host
        // guards faults.
        unsafe { self.host.memory().call_win64(func, args) }
            .map_err(|signal| format!("fault {signal} in {:#x}", func.wrapping_sub(self.base)))
    }

    fn resolve(&self, path: &str) -> Result<usize, String> {
        let c = cstr(path);
        Ok(self.call(self.base + GET_DEVICE, &[c.as_ptr() as u64, 1])? as usize)
    }

    /// VISE `slot_available_locked(shared = true)`, inside the lock.
    fn slot_available_locked(&self, log: &mut String) -> bool {
        let lock = self.base + MOUNT_LOCK;
        let state = self.word(lock).unwrap_or(0);
        let depth = self.u32_at(lock + 0x10).unwrap_or(0);
        let _ = writeln!(log, "mount lock owner={} depth={depth} our_tid={}", state >> 32, tid());
        if depth != 1 || state >> 32 == 0 {
            return false;
        }
        let read = |at: usize, out: &mut [u8]| self.host.memory().read(at, out);
        let (ok, line) = slot_rule(self.base, &read);
        let _ = writeln!(log, "slot rule: {line}");
        ok
    }

    /// `NativeProbe1021::publish_control(shared = true)`. Returns the device on success.
    fn publish(&self, log: &mut String) -> Result<usize, String> {
        let base = self.base;
        let local = base + DEVICE_LOCAL;
        if self.word(local) != Some(base + DEVICE_LOCAL_VTABLE)
            || LOCAL_SLOTS.iter().any(|&(s, f)| self.word(base + DEVICE_LOCAL_VTABLE + s) != Some(base + f))
        {
            return Err("base device mismatch".into());
        }
        let storage = Box::leak(Box::new(DeviceStorage([0; 0x118])));
        let device = storage.0.as_mut_ptr() as usize;
        self.call(base + DEVICE_CTOR, &[device as u64])?;
        let original = self.resolve(FALLBACK)?;
        if original == 0 {
            let _ = self.call(base + DEVICE_DTOR, &[device as u64]);
            return Err("no fallback device".into());
        }
        self.call(base + DEVICE_INIT, &[device as u64, self.root.as_ptr() as u64, 1, 0])?;
        let root_len = self.root.len();
        let configured = self.word(device) == Some(base + DEVICE_RELATIVE_VTABLE)
            && self.word(device + 8) == Some(local)
            && storage.0[16..16 + root_len] == self.root[..]
            && storage.0[0x114] == 1;
        if !configured {
            let _ = self.call(base + DEVICE_DTOR, &[device as u64]);
            return Err("configuration mismatch".into());
        }
        let lock = (base + MOUNT_LOCK) as u64;
        self.call(base + LOCK, &[lock])?;
        let slot = self.slot_available_locked(log);
        let prefix = cstr(PREFIX);
        let mounted = slot
            && self.call(base + DEVICE_MOUNT_AS, &[device as u64, prefix.as_ptr() as u64])
                .is_ok_and(|r| r as u8 != 0);
        let skip = u32::from_le_bytes(storage.0[0x110..0x114].try_into().unwrap());
        self.call(base + UNLOCK, &[lock])?;
        if !mounted {
            let _ = self.call(base + DEVICE_DTOR, &[device as u64]);
            return Err(if slot { "mount rejected" } else { "slot unavailable" }.into());
        }
        // From here the device stays published for the life of the process, as in VISE.
        if self.resolve(FALLBACK)? != original {
            return Err("fallback changed".into());
        }
        if skip as usize != PREFIX.len() - 1 {
            return Err(format!("prefix mismatch {skip}"));
        }
        let _ = writeln!(log, "published device={device:#x} root={}", String::from_utf8_lossy(&self.root[..root_len - 1]));
        Ok(device)
    }

    /// `seh_find_existing_slot`: (local index, streaming index) or `None` when unavailable.
    fn find_slot(&self, type_id: u32, h32: u32, h64: u64) -> Result<(u32, u32), String> {
        let module = self.call(self.base + GET_MODULE, &[type_id.into()])? as usize;
        if module == 0 {
            return Err(format!("no streaming module for type {type_id}"));
        }
        let table = self.word(module).ok_or("module unreadable")?;
        let base_index = self.u32_at(module + 8).ok_or("module unreadable")?;
        let uses64 = self.call(self.word(table + 0xc8).ok_or("module vtable")?, &[module as u64])? as u8;
        #[repr(C)]
        struct Key {
            kind: u32,
            pad: u32,
            hash: u64,
        }
        let key = if uses64 != 0 { Key { kind: 4, pad: 0, hash: h64 } } else { Key { kind: 3, pad: 0, hash: h32.into() } };
        let mut local = INVALID_LOCAL;
        self.call(self.word(table + 0x10).ok_or("module vtable")?,
                  &[module as u64, (&raw mut local) as u64, (&raw const key) as u64])?;
        let mut index = INVALID_STR;
        if local != INVALID_LOCAL {
            self.call(self.base + MAKE_STR_INDEX, &[base_index.into(), (&raw mut index) as u64, local.into()])?;
        }
        Ok((local, index))
    }

    /// Asks the title to load the definitions of the far shapes and to keep them. `None`: too early.
    fn keep_definitions(&self) -> Option<Result<String, String>> {
        if self.word(self.base + STREAMING_MANAGER).unwrap_or(0) == 0 {
            return None;
        }
        Some((|| {
            for (rva, bytes) in DEFINITION_CODE {
                let mut got = vec![0u8; bytes.len()];
                if !self.host.memory().read(self.base + rva, &mut got) || got != bytes {
                    return Err(format!("code differs at {rva:#x}"));
                }
            }
            let store = self.call(self.base + GET_MODULE, &[DEFINITION_TYPE.into()])? as usize;
            if store != self.base + DEFINITIONS || self.word(store) != Some(self.base + DEFINITIONS_VTABLE) {
                return Err("not the store of definitions".into());
            }
            let raw = self.word(self.base + RAW_STREAMER).filter(|&r| r != 0).ok_or("RawStreamer not ready")? as u64;
            let mut line = String::from("definitions of far shapes kept:");
            for f in self.fragments.iter().filter(|f| f.type_id == DEFINITION_TYPE) {
                // This store finds its files by the 32-bit hash of the name.
                let path = cstr(&format!("common:/sdk_addons/{}", f.name));
                let entry = u64::from(self.call(self.base + RAW_ENTRY_INDEX.1, &[raw, path.as_ptr() as u64])? as u16);
                if entry == INVALID_ENTRY.into() || self.call(self.base + RAW_HASH64.1, &[raw, entry])? != f.expected {
                    return Err(format!("{}: not our file at entry {entry}", f.name));
                }
                let short = self.call(self.base + RAW_HASH32.1, &[raw, entry])? as u32;
                let (local, index) = self.find_slot(f.type_id, short, f.expected)?;
                let slot = self.call(self.base + MODULE_SLOT, &[store as u64, local.into()])? as usize;
                if local == INVALID_LOCAL || slot == 0 {
                    let field = |at: usize| self.word(store + at).unwrap_or(0);
                    let used = self.word(field(0x60)).unwrap_or(0);
                    return Err(format!("{}: local={local:#x} index={index} slot={slot:#x} base/pool={:#x} slots={:#x} size={:#x} used={used:#x}",
                        f.name, field(8), field(0x38), field(0x40)));
                }
                // SAFETY: the title's own slot of our file; its loader sets the same bit before the same call.
                unsafe { *((slot + 0xc) as *mut u8) |= 1 };
                #[repr(C)]
                struct Lookup {
                    table: u64,
                    at: [u32; 2],
                    inserted: u64,
                }
                let mut found = Lookup { table: 0, at: [0; 2], inserted: 0xff };
                let flags = 2u16;
                self.call(self.base + KEEP_DEFINITION, &[(&raw mut found) as u64, (&raw const local) as u64, (&raw const index) as u64, (&raw const flags) as u64])?;
                let _ = write!(line, " {}={index}/{}", f.name, found.inserted as u8);
            }
            Ok(line)
        })())
    }

    /// The number and the record of a model by its name, as IS_MODEL_VALID looks it up.
    fn model(&self, name: u64) -> Option<(u32, usize)> {
        let mut id = NO_MODEL;
        let info = self.call(self.base + MODEL_BY_NAME, &[name, (&raw mut id) as u64, 0]).ok()? as usize;
        if id & NO_MODEL == NO_MODEL {
            self.call(self.base + MODEL_BY_NAME_2, &[(&raw mut id) as u64, name]).ok()?;
        }
        (id & NO_MODEL != NO_MODEL).then_some((id, info))
    }

    /// Fills the batches of our own cars' far shapes. `None`: a car or its shape isn't a model yet.
    fn fill_batches(&self) -> Option<Result<String, String>> {
        let mut head = [0u8; 24];
        for (rva, bytes) in MODEL_CODE.into_iter().chain(BATCH_CODE) {
            if !self.host.memory().read(self.base + rva, &mut head) || !head.starts_with(bytes) {
                return Some(Err(format!("code differs at {rva:#x}")));
            }
        }
        let mut cars = Vec::new();
        for shape in self.fragments.iter().filter(|f| f.type_id == FAR_TYPE) {
            let Some(car) = shape.name.strip_suffix(FAR) else { continue };
            let Some(body) = self.fragments.iter().find(|f| f.name.strip_suffix(".zft") == Some(car)) else { continue };
            let (_, record) = self.model(body.expected)?;
            self.model(shape.expected).filter(|m| m.1 != 0)?;
            if self.word(record + FAR_NAME) != Some(shape.expected as usize) {
                return Some(Err(format!("{car}: its record names another far shape")));
            }
            cars.push((car, record as u64));
        }
        Some((|| {
            let mut line = String::from("batches of far shapes:");
            let lock = (self.base + BATCH_LOCK) as u64;
            self.call(self.base + LOCK, &[lock])?;
            let done = cars.iter().try_for_each(|&(car, record)| {
                let at = self.call(self.base + BATCH_OF, &[record, 0, 0])? as u32;
                let count = self.u32_at(self.base + BATCH_COUNT).unwrap_or(0);
                let batch = (at < count).then(|| self.word(self.base + BATCHES)).flatten()
                    .and_then(|list| self.word(list + at as usize * 0x40)).filter(|&b| b != 0)
                    .ok_or_else(|| format!("{car}: batch {} of {count}", at as i32))?;
                if self.word(batch + 0x30) != self.word(record as usize + FAR_NAME) {
                    return Err(format!("{car}: batch {at} has another name"));
                }
                let before = self.word(batch + 0x38).unwrap_or(0);
                if before == 0 {
                    self.call(self.base + FILL_BATCH, &[batch as u64, 2, 1])?;
                }
                let model = self.word(batch + 0x38).unwrap_or(0);
                if before == 0 && model != 0 {
                    let kept = self.word(model + 0x20).filter(|&k| k != 0).ok_or("batch model without data")?;
                    let far = self.u32_at(record as usize + 0x3c).ok_or("record unreadable")?;
                    // SAFETY: the same field the title's walk writes, under its lock.
                    unsafe { *((kept + 0x7c) as *mut u32) = far };
                    self.call(self.base + LINK_BATCH, &[model as u64])?;
                }
                let _ = write!(line, " {car}={at}/{count} model {before:#x}->{model:#x}");
                Ok::<(), String>(())
            });
            self.call(self.base + UNLOCK, &[lock])?;
            done.map(|()| line)
        })())
    }

    /// `register_startup_fragments_1021`: every file is checked first, then all are registered.
    fn register_fragments(&self, device: usize, log: &mut String) -> Result<(), String> {
        let base = self.base;
        let raw = self.word(base + RAW_STREAMER).filter(|&r| r != 0).ok_or("RawStreamer not ready")?;
        if self.word(raw) != Some(base + RAW_STREAMER_VTABLE) {
            return Err("RawStreamer vtable mismatch".into());
        }
        for (slot, f) in [RAW_ENTRY_INDEX, RAW_HASH32, RAW_HASH64, RAW_TYPE, RAW_IS_RESOURCE] {
            if self.word(base + RAW_STREAMER_VTABLE + slot) != Some(base + f) {
                return Err(format!("RawStreamer slot {slot:#x} mismatch"));
            }
        }
        // The staged hook's trampoline runs the original body without re-entering our hook.
        let original = self.host.hooks().trampoline_for(base + REGISTER).ok_or("no trampoline")?;
        let mut bound = Vec::new();
        let mut rt_bound = Vec::new();
        let mut rt_error = None;
        for f in &self.fragments {
            let path = format!("common:/sdk_addons/{}", f.name);
            if self.resolve(&path)? != device {
                return Err(format!("{path} not served by our device"));
            }
            let c = cstr(&path);
            let entry = self.call(base + RAW_ENTRY_INDEX.1, &[raw as u64, c.as_ptr() as u64])? as u16;
            if entry == INVALID_ENTRY {
                if f.type_id == RT_TYPE {
                    rt_error = rt_error.or(Some(format!("{path}: no raw entry")));
                    continue;
                }
                return Err(format!("{path}: no raw entry"));
            }
            let h = u64::from(entry);
            let type_id = self.call(base + RAW_TYPE.1, &[raw as u64, h])? as u32;
            let h32 = self.call(base + RAW_HASH32.1, &[raw as u64, h])? as u32;
            let h64 = self.call(base + RAW_HASH64.1, &[raw as u64, h])?;
            let resource = self.call(base + RAW_IS_RESOURCE.1, &[raw as u64, h])? as u8 != 0;
            let observed = if f.type_id == 11 { u64::from(h32) } else { h64 };
            let _ = writeln!(log, "prepare {path} entry={entry} type={type_id} resource={resource} hash={observed:x}");
            let checked = if type_id != f.type_id || !resource || observed != f.expected {
                Err(format!("{path}: type/resource/hash mismatch"))
            } else {
                match self.find_slot(type_id, h32, h64) {
                    Ok((local, _)) if local != INVALID_LOCAL => Err(format!("{path}: a stock slot already uses this identity")),
                    Ok(_) => Ok(()),
                    Err(e) => Err(e),
                }
            };
            match (checked, f.type_id == RT_TYPE) {
                (Ok(()), false) => bound.push((f, entry, h32, h64)),
                (Ok(()), true) => rt_bound.push((f, entry, h32, h64)),
                (Err(e), false) => return Err(e),
                (Err(e), true) => rt_error = rt_error.or(Some(e)),
            }
        }
        if let Some(e) = rt_error {
            let _ = writeln!(log, "raytrace skipped: {e}");
        } else {
            bound.extend(rt_bound);
        }
        for (f, entry, h32, h64) in bound {
            let mut assigned = INVALID_STR;
            self.call(original, &[(&raw mut assigned) as u64, entry.into()])?;
            let (local, index) = self.find_slot(f.type_id, h32, h64)?;
            let _ = writeln!(log, "fragment {} assigned={assigned} local={local} lookup={index}", f.name);
            if assigned == INVALID_STR || local == INVALID_LOCAL || index != assigned {
                return Err(format!("{}: registration not confirmed", f.name));
            }
        }
        Ok(())
    }
}

/// VISE `slot_available_locked` mount-table rule (without the lock-owner part).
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
        return (false, format!("mount table capacity={capacity} count={count}"));
    }
    let prefix = PREFIX.as_bytes();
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
            return (false, format!("mount {i} shares the common prefix"));
        }
        let ok = u16_at(entry + 8) == Some(1) && u32_at(entry + 16) == Some(2)
            && u32_at(entry + 20) == Some(2) && u64_at(entry + 24).is_some_and(|l| l != 0);
        if !ok {
            return (false, "common:/ is not one read-only entry with 2/2 providers".into());
        }
        found += 1;
    }
    if found == 1 {
        (true, format!("ok (count {count}/{capacity})"))
    } else {
        (false, "no common:/ mount".into())
    }
}

// --- process state -------------------------------------------------------------------------
struct State {
    started: AtomicBool,
    registered: AtomicBool,
    override_handle: AtomicU64,
    register_calls: AtomicU64,
    body_reads: AtomicU64,
    body_served_ours: AtomicU32,
    frame: AtomicU32,
}

static STATE: State = State {
    started: AtomicBool::new(false),
    registered: AtomicBool::new(false),
    override_handle: AtomicU64::new(0),
    register_calls: AtomicU64::new(0),
    body_reads: AtomicU64::new(0),
    body_served_ours: AtomicU32::new(0),
    frame: AtomicU32::new(0),
};
static REGISTRAR: OnceLock<Registrar> = OnceLock::new();
static LOG: Mutex<String> = Mutex::new(String::new());
/// SHA-256 of the decoded add-on body, to confirm what the title actually received.
static ADDON_DECODED: OnceLock<String> = OnceLock::new();
static LABELS_STAGED: AtomicBool = AtomicBool::new(false);

fn note(text: &str) {
    if let Ok(mut log) = LOG.lock() {
        log.push_str(text);
        if !text.ends_with('\n') {
            log.push('\n');
        }
    }
}

fn withdraw_override(reason: &str) {
    let handle = STATE.override_handle.swap(0, Ordering::AcqRel);
    if let Some(r) = REGISTRAR.get()
        && handle != 0
    {
        let removed = r.host.world().unregister_vfs_override(handle);
        note(&format!("override withdrawn ({reason}) removed={removed}"));
    }
}

unsafe extern "C" fn before_register(_user: usize, _regs: *mut Regs) {
    STATE.register_calls.fetch_add(1, Ordering::Relaxed);
    if STATE.started.swap(true, Ordering::AcqRel) {
        return;
    }
    let Some(r) = REGISTRAR.get() else { return };
    let mut log = format!("first RegisterStreamingFile on tid {}\n", tid());
    let result = r.publish(&mut log).and_then(|device| r.register_fragments(device, &mut log));
    match result {
        Ok(()) => {
            STATE.registered.store(true, Ordering::Release);
            log.push_str("add-on set registered\n");
            if LABELS_STAGED.load(Ordering::Acquire) {
                labels::GATE.store(1, Ordering::Release);
                log.push_str("label service enabled\n");
            }
        }
        Err(e) => {
            let _ = writeln!(log, "FAILED: {e}");
        }
    }
    note(&log);
    if !STATE.registered.load(Ordering::Acquire) {
        withdraw_override("registration failed");
    }
}

const PACKS_TOKEN: u64 = 0x7061_636b;
/// Observe-only tokens for the add-on files: base + 3*kind + lod (kind 0 `.zft`, 1 `.zbft`), then the far shape and its definition.
const ADDON_TOKEN: u64 = 0x6164_0000;
/// Reads and bytes per add-on file (zft base/hi/mid, zbft base/hi/mid, far shape, its definition), counted only.
static ADDON_READS: [AtomicU64; 8] = [const { AtomicU64::new(0) }; 8];
static ADDON_BYTES: [AtomicU64; 8] = [const { AtomicU64::new(0) }; 8];
const ADDON_NAMES: [&str; 8] = ["zft", "zft_hi", "zft_mid", "zbft", "zbft_hi", "zbft_mid", "far", "definition"];

/// Observe-only: reads of `core_bvh4.rpf` (ray-tracing structures), in total and inside the stock
/// Phoenix entries (nested archive at 0x1defbe000, rows 81, 24, 53), to compare with the add-on.
const BVH_TOKEN: u64 = 0x6276_6834;
static BVH_READS: AtomicU64 = AtomicU64::new(0);
const PHOENIX_RT: [(u64, u64); 3] = [
    (0x1_defb_e000 + 0x7b_5000, 9072), (0x1_defb_e000 + 0x7b_8000, 467_440), (0x1_defb_e000 + 0x82_b000, 327_840),
];
static PHOENIX_RT_READS: [AtomicU64; 3] = [const { AtomicU64::new(0) }; 3];

fn addon_token(p: &str) -> u64 {
    let Some(name) = p.rsplit('/').next().filter(|_| p.contains("/sdk_addons/")) else { return 0 };
    if name.ends_with(FAR) {
        return ADDON_TOKEN + 6;
    }
    if name.ends_with(DEFINITION) {
        return ADDON_TOKEN + 7;
    }
    let (stem, kind) = if let Some(s) = name.strip_suffix(".zbft") { (s, 1) }
                       else if let Some(s) = name.strip_suffix(".zft") { (s, 0) } else { return 0 };
    let lod = if stem.ends_with("_hi") { 1 } else if stem.ends_with("_mid") { 2 } else { 0 };
    ADDON_TOKEN + 3 * kind + lod
}

unsafe extern "C" fn on_open(_user: usize, path: *const u8, len: usize, _file_len: u64) -> u64 {
    if path.is_null() {
        return 0;
    }
    // SAFETY: lent for this call.
    let p = String::from_utf8_lossy(unsafe { std::slice::from_raw_parts(path, len) }).to_ascii_lowercase();
    let p = p.replace('\\', "/");
    if p.ends_with("/packs.rpf") { PACKS_TOKEN }
    else if p.ends_with("/core_bvh4.rpf") { BVH_TOKEN }
    else if p.ends_with("/data.rpf") && std::env::var_os("PHOENIX_STREETS").is_some() { streets::opened(); streets::TOKEN }
    else { addon_token(&p) }
}

unsafe extern "C" fn before_read(_user: usize, _token: u64, _read: *const ReadInfo) -> ReadPlan {
    ReadPlan::as_usual(0)
}

/// Observes what the title received for the body. Always serves `filled` bytes unchanged.
unsafe extern "C" fn after_read(
    _user: usize, token: u64, read: *const ReadInfo, out: *mut u8, _len: usize, filled: usize, _c: u64,
) -> i64 {
    if token == streets::TOKEN {
        if let Some(read) = unsafe { read.as_ref() } {
            // SAFETY: the host lends `filled` bytes at `out` for this call.
            unsafe { streets::read(read, out, filled) };
        }
        return filled as i64;
    }
    if token == BVH_TOKEN {
        BVH_READS.fetch_add(1, Ordering::Relaxed);
        if let Some(read) = unsafe { read.as_ref() } {
            for (i, (at, len)) in PHOENIX_RT.iter().enumerate() {
                if read.offset < at + len && read.offset + read.source_size.max(1) > *at {
                    PHOENIX_RT_READS[i].fetch_add(1, Ordering::Relaxed);
                }
            }
        }
        return filled as i64;
    }
    if (ADDON_TOKEN..ADDON_TOKEN + 8).contains(&token) {
        let i = (token - ADDON_TOKEN) as usize;
        ADDON_READS[i].fetch_add(1, Ordering::Relaxed);
        ADDON_BYTES[i].fetch_add(filled as u64, Ordering::Relaxed);
        return filled as i64;
    }
    // For zlib requests PengVIn hands watchers the decoded destination.
    if token == PACKS_TOKEN
        && let Some(read) = unsafe { read.as_ref() }
        && read.offset == BODY_OFFSET
        && !out.is_null()
    {
        STATE.body_reads.fetch_add(1, Ordering::Relaxed);
        let kind = if filled == BODY_PLAIN {
            // SAFETY: the host lends `filled` bytes at `out` for this call.
            let got = sha_hex(unsafe { std::slice::from_raw_parts(out, filled) });
            if ADDON_DECODED.get() == Some(&got) { 1 } else if got == STOCK_DECODED_SHA256 { 2 } else { 3 }
        } else {
            4
        };
        STATE.body_served_ours.store(kind, Ordering::Relaxed);
    }
    filled as i64
}

struct Stage3 {
    host: Host,
    logged_reads: AtomicU64,
    panel_asked: AtomicU64,
    init: String,
    reported: AtomicU32,
    ready_frame: AtomicU32,
}

fn sha_hex(data: &[u8]) -> String {
    sha256::digest(data).iter().map(|b| format!("{b:02x}")).collect()
}

/// Everything that must hold before the title is touched. Returns the registrar and override.
fn prepare(host: &Host, init: &mut String) -> Result<(Registrar, Vec<u8>), String> {
    let base = host.title_base();
    for &(rva, bytes) in CODE {
        let mut got = vec![0u8; bytes.len()];
        if !host.memory().read(base + rva, &mut got) || got != bytes {
            return Err(format!("prologue mismatch at {rva:#x}"));
        }
    }
    let dir = std::path::Path::new(host.mod_dir());
    let cfg = std::fs::read_to_string(dir.join("addon.cfg")).map_err(|e| format!("addon.cfg: {e}"))?;
    let (packs, override_sha, body_sha) = parse_config(&cfg)?;
    let _ = ADDON_DECODED.set(body_sha);
    let provider = dir.join("provider");
    let mut fragments = parse_resources(
        &std::fs::read_to_string(provider.join("resources.tsv")).map_err(|e| format!("resources.tsv: {e}"))?,
    )?;
    for f in &fragments {
        if !provider.join("sdk_addons").join(&f.name).is_file() {
            return Err(format!("missing sdk_addons/{}", f.name));
        }
    }
    lids::install(lids::wanted(&cfg).iter().map(|m| {
        fragments.iter().find(|f| f.name == format!("{m}.zft")).map(|f| f.expected).ok_or(format!("relatch: no {m}.zft"))
    }).collect::<Result<_, _>>()?);
    let sounds = sound::wanted(&cfg).into_iter().map(|(m, car)| {
        fragments.iter().find(|f| f.name == format!("{m}.zft")).map(|f| (f.expected, car)).ok_or(format!("sound: no {m}.zft"))
    }).collect::<Result<_, _>>()?;
    if let Some(staged) = sound::install(host, sounds) {
        let _ = writeln!(init, "sound hook staged={staged}");
    }
    let meta = std::fs::read(provider.join("changesets/ccs_core_vehicle_nonrpf.meta"))
        .map_err(|e| format!("changeset: {e}"))?;
    let undeclared = left_out(&cfg, "undeclared");
    let declared = fragments.iter().filter(|f| [3, FAR_TYPE].contains(&f.type_id) && !undeclared.contains(&&*f.name))
        .all(|f| meta.windows(f.name.len() + 19).any(|w| w == format!("common:/sdk_addons/{}", f.name).as_bytes()));
    if !declared {
        return Err("changeset does not declare every fragment".into());
    }
    let skip = left_out(&cfg, "unregistered");
    fragments.retain(|f| !skip.contains(&&*f.name));
    if !skip.is_empty() || !undeclared.is_empty() {
        let _ = writeln!(init, "experiment: not registered {skip:?}, not in the changeset {undeclared:?}");
    }
    let body = std::fs::read(provider.join("startup.deflate")).map_err(|e| format!("startup.deflate: {e}"))?;
    if body.len() != BODY_STORED || sha_hex(&body) != override_sha {
        return Err("startup.deflate size or hash mismatch".into());
    }
    // The stock entry must be exactly the one Vehicle Forge rebuilt from.
    use std::os::unix::fs::FileExt;
    let file = std::fs::File::open(&packs).map_err(|e| format!("packs.rpf: {e}"))?;
    if file.metadata().map_err(|e| e.to_string())?.len() != PACKS_SIZE {
        return Err("packs.rpf size differs from 1.0.2.1".into());
    }
    let mut stock = vec![0u8; BODY_STORED];
    file.read_exact_at(&mut stock, BODY_OFFSET).map_err(|e| format!("packs.rpf read: {e}"))?;
    let stock_sha = sha_hex(&stock);
    let _ = writeln!(init, "stock entry sha256={stock_sha}");
    if stock_sha != STOCK_BODY_SHA256 {
        return Err("stock metadata entry differs; refusing to override".into());
    }
    let root = title_root(provider.to_str().ok_or("non-UTF-8 path")?).ok_or("provider path too long")?;
    let _ = writeln!(init, "provider root {root}, {} fragments", fragments.len());
    Ok((Registrar { host: *host, base, root: cstr(&root), fragments }, body))
}

/// Labels for the registered stems, and the code the label hook relies on. Failure only
/// disables display names; registration is unaffected.
fn prepare_labels(host: &Host, r: &Registrar) -> Result<Vec<labels::Label>, String> {
    let base = host.title_base();
    for (rva, bytes) in [
        (labels::GETTER, &labels::GETTER_BYTES[..]),
        (labels::LOOKUP, &labels::LOOKUP_PROLOGUE[..]),
        (labels::PLAIN_GET, &labels::PLAIN_GET_BYTES[..]),
    ] {
        let mut got = vec![0u8; bytes.len()];
        if !host.memory().read(base + rva, &mut got) || got != bytes {
            return Err(format!("text code differs at {rva:#x}"));
        }
    }
    let mut head = [0u8; 7];
    let _ = host.memory().read(base + 0x0375_d280, &mut head);
    note(&format!("CText::Get head {head:02x?} (7 bytes before the hooked call)"));
    let stems: Vec<&str> = r.fragments.iter().filter_map(|f| f.name.strip_suffix("_vehicleinfostr.zmt")).collect();
    let path = std::path::Path::new(host.mod_dir()).join("provider/vehicles.lang");
    let text = std::fs::read_to_string(&path).map_err(|e| format!("vehicles.lang: {e}"))?;
    labels::parse_lang(&text, &stems)
}

/// The texture names of the registered models, once the two title functions match. Failure only leaves the textures out.
fn prepare_textures(host: &Host, r: &Registrar) -> Result<usize, String> {
    for (rva, bytes) in textures::CODE {
        let mut got = vec![0u8; bytes.len()];
        if !host.memory().read(host.title_base() + rva, &mut got) || got != bytes {
            return Err(format!("texture code differs at {rva:#x}"));
        }
    }
    let text = std::fs::read_to_string(std::path::Path::new(host.mod_dir()).join("provider/textures.tsv")).map_err(|e| format!("textures.tsv: {e}"))?;
    let models: Vec<&str> = r.fragments.iter().filter_map(|f| f.name.strip_suffix("_vehicleinfostr.zmt")).collect();
    let list = textures::parse(&text, &models)?;
    let count = list.len();
    let list = list.into_iter().map(|(m, names)| {
        let key = r.fragments.iter().find(|f| f.name == format!("{m}.zft")).ok_or(format!("textures.tsv: no {m}.zft"))?.expected;
        Ok((m, key, names))
    }).collect::<Result<_, String>>()?;
    textures::install(list);
    Ok(count)
}

impl NativeMod for Stage3 {
    fn init(host: Host) -> Result<Self, String> {
        if host.title_timestamp() != TIMESTAMP || host.title_image_size() != IMAGE_SIZE {
            return Err("Expected build 1.0.2.1".into());
        }
        let mut init = String::from("stage3 init\n");
        match prepare(&host, &mut init) {
            Err(e) => {
                let _ = writeln!(init, "NOT ACTIVE: {e}");
            }
            Ok((registrar, body)) => {
                let base = host.title_base();
                let _ = REGISTRAR.set(registrar);
                let hooked = unsafe {
                    host.hooks().stage_entry(base + REGISTER, &REGISTER_PROLOGUE, Some(before_register),
                                             None, 0, None)
                };
                let handle = if hooked {
                    host.world().register_vfs_override("packs.rpf", BODY_OFFSET, &body).unwrap_or(0)
                } else {
                    0
                };
                STATE.override_handle.store(handle, Ordering::Release);
                if let Some(done) = streets::install(&host) {
                    let _ = writeln!(init, "street groups: {done:?}");
                    host.log(LogLevel::Info, &format!("street groups: {done:?}"));
                }
                match REGISTRAR.get().ok_or_else(|| "no registrar".to_string()).and_then(|r| prepare_labels(&host, r)) {
                    Err(e) => {
                        let _ = writeln!(init, "labels off: {e}");
                    }
                    Ok(list) => {
                        // SAFETY: GET_CALL_SITE is the verified `call LOOKUP` inside the checked getter;
                        // callbacks and gate are process-lifetime statics.
                        let staged = hooked && labels::install(&list) && unsafe {
                            host.hooks().stage_call(base + labels::GET_CALL_SITE, base + labels::LOOKUP,
                                                    Some(labels::before_lookup), Some(labels::after_lookup), 0,
                                                    Some(&labels::GATE), false)
                        };
                        LABELS_STAGED.store(staged, Ordering::Release);
                        if staged {
                            labels::LOOKUP_AT.store(base + labels::LOOKUP, Ordering::Release);
                        }
                        // A mismatch here turns off only this second hook.
                        let mut got = [0u8; labels::PANEL_BYTES.len()];
                        let known = host.memory().read(base + labels::PANEL, &mut got) && got == labels::PANEL_BYTES;
                        // SAFETY: as above, for the checked `call LOOKUP` at PANEL_CALL_SITE.
                        let panel = staged && known && unsafe {
                            host.hooks().stage_call(base + labels::PANEL_CALL_SITE, base + labels::LOOKUP,
                                                    Some(labels::before_lookup), Some(labels::after_lookup),
                                                    labels::AT_PANEL, Some(&labels::GATE), false)
                        };
                        let _ = writeln!(init, "panel label hook staged={panel} bytes={known}");
                        for l in &list {
                            let _ = writeln!(init, "label {} {:#010x} {:?}", l.label, l.hash, l.text);
                        }
                        let _ = writeln!(init, "label hook staged={staged}");
                    }
                }
                let _ = writeln!(init, "removal of records with a twin: {}", match twins::install(&host) {
                    None => "left to the game",
                    Some(true) => "ours",
                    Some(false) => "NOT ours, the place is not 1.0.2.1's: designs can lose their pattern",
                });
                let _ = match REGISTRAR.get().ok_or_else(|| "no registrar".to_string()).and_then(|r| prepare_textures(&host, r)) {
                    Ok(n) => writeln!(init, "textures of {n} models"),
                    Err(e) => writeln!(init, "textures off: {e}"),
                };
                let watcher = FileWatcher {
                    on_open: Some(on_open),
                    before_read: Some(before_read),
                    after_read: Some(after_read),
                    ..FileWatcher::default()
                };
                let watching = host.world().watch_files(&watcher, 0).is_some();
                let _ = writeln!(init, "hook staged={hooked} override={handle} observer={watching}");
                if !hooked || handle == 0 {
                    withdraw_override("init incomplete");
                    let _ = writeln!(init, "NOT ACTIVE: hook or override unavailable");
                }
            }
        }
        host.log(LogLevel::Info, init.lines().last().unwrap_or(""));
        let _ = std::fs::write(std::path::Path::new(host.data_dir()).join("stage3-init.txt"), &init);
        Ok(Self { host, init, reported: AtomicU32::new(0), ready_frame: AtomicU32::new(0),
                  logged_reads: AtomicU64::new(0), panel_asked: AtomicU64::new(0) })
    }

    fn tick(&self, frame: u32, _dt: f64, ready: bool) {
        STATE.frame.store(frame, Ordering::Relaxed);
        if frame % 300 == 0 && std::env::var_os("PHOENIX_STREETS").is_some() {
            let (lines, [opened, reads, ours]) = streets::news();
            for line in &lines {
                self.host.log(LogLevel::Info, line);
            }
            if !lines.is_empty() || frame == 3000 {
                self.host.log(LogLevel::Info, &format!("street reads so far: data.rpf opened={opened} reads={reads} of the entry={ours}"));
            }
        }
        // Log add-on file reads whenever the totals change (observation only).
        let stock: Vec<u64> = PHOENIX_RT_READS.iter().map(|r| r.load(Ordering::Relaxed)).collect();
        let reads: u64 = ADDON_READS.iter().map(|r| r.load(Ordering::Relaxed)).sum::<u64>()
            + stock.iter().sum::<u64>() * 1_000_000;
        if reads != self.logged_reads.swap(reads, Ordering::Relaxed) {
            let detail: Vec<String> = (0..8).map(|i| format!("{}={}/{}", ADDON_NAMES[i],
                ADDON_READS[i].load(Ordering::Relaxed), ADDON_BYTES[i].load(Ordering::Relaxed))).collect();
            self.host.log(LogLevel::Info, &format!("addon_reads frame={frame} {} | core_bvh4 reads={} phoenix_rt base/hi/mid={stock:?}",
                detail.join(" "), BVH_READS.load(Ordering::Relaxed)));
        }
        if ready && self.ready_frame.load(Ordering::Relaxed) == 0 {
            self.ready_frame.store(frame.max(1), Ordering::Relaxed);
        }
        let ready_frame = self.ready_frame.load(Ordering::Relaxed);
        if ready_frame != 0 && frame.wrapping_sub(ready_frame) >= SETTLE_FRAMES {
            let n = self.host.natives();
            if let Some(line) = sound::news() {
                self.host.log(LogLevel::Info, &line);
            }
            if n.on_script_thread() && let Some(line) = lids::tick(&n) {
                self.host.log(LogLevel::Info, &line);
            }
        }
        static REFUSED: std::sync::Mutex<String> = std::sync::Mutex::new(String::new());
        // Tried again every half second, in case the title isn't ready.
        if ready && frame % 30 == 0 && STATE.registered.load(Ordering::Acquire) && !KEPT.load(Ordering::Relaxed) && self.host.natives().on_script_thread()
            && let Some(r) = REGISTRAR.get().filter(|r| r.fragments.iter().any(|f| f.type_id == DEFINITION_TYPE))
            && let Some(done) = r.keep_definitions()
        {
            KEPT.store(done.is_ok(), Ordering::Relaxed);
            let line = done.unwrap_or_else(|e| format!("far shapes still unknown: {e}"));
            let mut last = REFUSED.lock().unwrap();
            if *last != line {
                self.host.log(LogLevel::Info, &format!("frame={frame} {line}"));
                *last = line;
            }
        }
        // Once, and never again after a failure.
        if ready && frame % 30 == 0 && KEPT.load(Ordering::Relaxed) && !BATCHED.load(Ordering::Relaxed) && self.host.natives().on_script_thread()
            && let Some(done) = REGISTRAR.get().and_then(|r| r.fill_batches())
        {
            BATCHED.store(true, Ordering::Relaxed);
            self.host.log(LogLevel::Info, &format!("frame={frame} {}", done.unwrap_or_else(|e| format!("no batches of far shapes: {e}"))));
        }
        if frame.is_multiple_of(60)
            && let Some(line) = twins::news() {
            self.host.log(LogLevel::Info, &line);
        }
        if ready && STATE.registered.load(Ordering::Acquire) && self.host.natives().on_script_thread()
            && let Some(line) = textures::tick(self.host.title_base()) {
            self.host.log(LogLevel::Info, &line);
        }
        if ready && frame % 15 == 0 && self.host.natives().on_script_thread() {
            textures::follow(self.host.title_base(), lids::players_car(&self.host.natives()).map(|c| c.1));
        }
        if ready && frame % 60 == 0 && std::env::var_os("PHOENIX_TEXTURE_LOG").is_some() {
            for line in textures::watch(&|at, b| self.host.memory().read(at, b), self.host.title_base()) {
                self.host.log(LogLevel::Info, &line);
            }
        }
        if ready && frame % 30 == 0 && std::env::var_os("PHOENIX_PICTURE_WATCH").is_some() {
            for line in textures::pictures(&|at, b| self.host.memory().read(at, b), self.host.title_base()) {
                self.host.log(LogLevel::Info, &line);
            }
        }
        let asked = labels::panel_asked();
        if asked != self.panel_asked.swap(asked, Ordering::Relaxed) {
            let ms = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_millis());
            self.host.log(LogLevel::Info, &format!("panel_labels frame={frame} ms={ms} asked={asked} {:x?} main={:x?}",
                labels::stats().1, labels::stats().0));
        }
        let phase = match self.reported.load(Ordering::Acquire) {
            0 => 1,
            1 if ready_frame != 0 && frame.wrapping_sub(ready_frame) >= SETTLE_FRAMES => 2,
            _ => return,
        };
        let n = self.host.natives();
        if phase == 2 && !n.on_script_thread() {
            return;
        }
        if self.reported.fetch_max(phase, Ordering::AcqRel) >= phase {
            return;
        }
        let mut body = format!("stage3 phase={phase} frame={frame}\n{}", self.init);
        let _ = writeln!(
            body,
            "registered={} override_active={} RegisterStreamingFile calls={} body_reads={} body_served={}",
            STATE.registered.load(Ordering::Acquire),
            STATE.override_handle.load(Ordering::Acquire) != 0,
            STATE.register_calls.load(Ordering::Relaxed),
            STATE.body_reads.load(Ordering::Relaxed),
            match STATE.body_served_ours.load(Ordering::Relaxed) {
                1 => "add-on body (decoded sha matches)", 2 => "STOCK body", 3 => "UNKNOWN body", 4 => "unexpected size", _ => "not seen" },
        );
        if let Ok(log) = LOG.lock() {
            body.push_str(&log);
        }
        if phase == 2 {
            if let Some(r) = REGISTRAR.get() {
                for path in [CHANGESET, FALLBACK] {
                    let _ = writeln!(body, "resolve {path} -> {:?}", r.resolve(path).map(|d| format!("{d:#x}")));
                }
            }
            // Does the title know far shapes as files only, or also as models of their own?
            if let Some(r) = REGISTRAR.get().filter(|r| r.fragments.iter().any(|f| f.type_id == FAR_TYPE)) {
                let own = r.fragments.iter().filter(|f| f.type_id == FAR_TYPE).map(|f| (&*f.name, f.expected));
                for (name, key) in FAR_STOCK.into_iter().chain(own) {
                    // SAFETY: script thread; one u64 argument; boolean in the low byte.
                    let valid = n.exists(IS_MODEL_VALID).then(|| unsafe { n.call::<1>(IS_MODEL_VALID, &[key]) }).flatten().map(|v| v[0] as u8 != 0);
                    let _ = writeln!(body, "far shape {name}: IS_MODEL_VALID={valid:?} slot={:?}", r.find_slot(FAR_TYPE, 0, key));
                }
            }
            let gt = REGISTRAR.get().and_then(|r| {
                let stem = r.fragments.iter().find_map(|f| f.name.strip_suffix("_vehicleinfostr.zmt"))?;
                r.fragments.iter().find(|f| f.name == format!("{stem}.zft")).map(|f| f.expected)
            }).unwrap_or(0);
            let (rows, unpaired) = labels::stats();
            let _ = writeln!(body, "labels gate={} unpaired={unpaired}", labels::GATE.load(Ordering::Acquire));
            for (hash, hits) in rows {
                // SAFETY: script thread; u32 label hash in the low dword; boolean in the low byte.
                let exists = n.exists(DOES_TEXT_LABEL_EXIST)
                    .then(|| unsafe { n.call::<1>(DOES_TEXT_LABEL_EXIST, &[u64::from(hash)]) }).flatten()
                    .map(|v| v[0] as u8 != 0);
                let _ = writeln!(body, "label {hash:#010x} DOES_TEXT_LABEL_EXIST={exists:?} served={hits}");
            }
            for (name, key) in [("addon", gt), ("phoenix", STOCK_PHOENIX), ("blista2", STOCK_BLISTA)] {
                // SAFETY: script thread; one u64 argument; boolean in the low byte.
                let check = |h: u64| n.exists(h).then(|| unsafe { n.call::<1>(h, &[key]) }).flatten().map(|v| v[0] as u8 != 0);
                let _ = writeln!(body, "{name} {key:#018x} IS_MODEL_VALID={:?} IS_MODEL_A_VEHICLE={:?}",
                                 check(IS_MODEL_VALID), check(IS_MODEL_A_VEHICLE));
            }
        }
        let path = std::path::Path::new(self.host.data_dir()).join(format!("stage3-phase{phase}.txt"));
        let _ = std::fs::write(path, &body);
        self.host.log(LogLevel::Info, &format!("stage3 phase {phase} report written"));
    }
}

declare_mod!(Stage3);

#[cfg(test)]
mod tests {
    use super::*;

    const TSV: &str = "phoenix77gt.zft\te9b6581308773ed5\nphoenix77gt_hi.zft\t70e6e847fa3edf17\n\
                       phoenix77gt_mid.zft\tf0a5b9caf6f4ebf8\nphoenix77gt_handlinginfo.zmt\t80b97656\n\
                       phoenix77gt_vehicleinfostr.zmt\t8140a6c1\n";

    #[test]
    fn resources_follow_vise_rules() {
        let set = parse_resources(TSV).unwrap();
        assert_eq!(set.len(), 5);
        assert_eq!(set[0], Fragment { name: "phoenix77gt.zft".into(), expected: 0xe9b6581308773ed5, type_id: 3 });
        assert_eq!(set[4].type_id, 11);
        // Missing LOD, stray file, bad hash width, uppercase, duplicate, empty.
        assert!(parse_resources(&TSV.replace("phoenix77gt_mid.zft\tf0a5b9caf6f4ebf8\n", "")).is_err());
        assert!(parse_resources(&format!("{TSV}other.zft\t0000000000000001\n")).is_err());
        let part = parse_resources(&format!("{TSV}phoenix77gt_spoiler_a.zft\t0000000000000001\n")).unwrap();
        assert_eq!((part.len(), part[5].type_id), (6, 3));
        let far = parse_resources(&format!("{TSV}phoenix77gt_batchlod.zdr\t0000000000000001\n")).unwrap();
        assert_eq!((far.len(), far[5].type_id), (6, FAR_TYPE));
        let known = parse_resources(&format!("{TSV}phoenix77gt_batchlod.zdr\t0000000000000001\nphoenix77gt_batchlod.ztyp\t0000000000000001\n")).unwrap();
        assert_eq!((known.len(), known[6].type_id), (7, DEFINITION_TYPE));
        assert!(parse_resources(&format!("{TSV}phoenix77gt_batchlod.ztyp\t0000000000000001\n")).is_err());
        assert!(parse_resources(&format!("{TSV}other_batchlod.zdr\t0000000000000001\n")).is_err());
        assert!(parse_resources(&format!("{TSV}phoenix77gt.zdr\te9b6581308773ed5\n")).is_err());
        assert!(parse_resources(&TSV.replace("8140a6c1", "08140a6c1")).is_err());
        assert!(parse_resources(&TSV.replace("phoenix77gt.zft", "Phoenix77gt.zft")).is_err());
        assert!(parse_resources(&format!("{TSV}phoenix77gt.zft\te9b6581308773ed5\n")).is_err());
        assert!(parse_resources("").is_err());
        // Ray-tracing structures: all three or none, only for a complete set.
        let rt = "phoenix77gt.zbft\te9b6581308773ed5\nphoenix77gt_hi.zbft\t70e6e847fa3edf17\n\
                  phoenix77gt_mid.zbft\tf0a5b9caf6f4ebf8\n";
        let full = parse_resources(&format!("{TSV}{rt}")).unwrap();
        assert_eq!(full.len(), 8);
        assert_eq!(full[5], Fragment { name: "phoenix77gt.zbft".into(), expected: 0xe9b6581308773ed5, type_id: RT_TYPE });
        assert!(parse_resources(&format!("{TSV}phoenix77gt.zbft\te9b6581308773ed5\n")).is_err());
        assert!(parse_resources(&format!("{TSV}{}", rt.replace("phoenix77gt", "other"))).is_err());
        assert!(parse_resources(&format!("{TSV}{}", rt.replace("70e6e847fa3edf17", "70e6"))).is_err());
    }

    /// The set a run is about to use: a set the loader refuses stops the run here (E080: thirteen runs without an active set).
    #[test]
    fn the_set_of_this_run_is_accepted() {
        let Some(set) = std::env::var_os("PHOENIX_STARTUP") else { return };
        let file = std::path::Path::new(&set).join("resources.tsv");
        let text = std::fs::read_to_string(&file).unwrap_or_else(|e| panic!("{}: {e}", file.display()));
        if let Err(e) = parse_resources(&text) { panic!("the loader would refuse {}: {e}", file.display()) }
    }

    #[test]
    fn texture_names_belong_to_registered_models() {
        let list = textures::parse("a1\t791610a0630895eb\na1\t00000000000000ff\nb2\ta636be2395781aba\n", &["a1", "b2"]).unwrap();
        assert_eq!(list, [("a1".to_string(), vec![0x7916_10a0_6308_95eb, 0xff]), ("b2".into(), vec![0xa636_be23_9578_1aba])]);
        assert!(textures::parse("c3\t791610a0630895eb\n", &["a1"]).is_err());
        assert!(textures::parse("a1\t0000000000000000\n", &["a1"]).is_err());
        assert!(textures::parse("a1\t791610a0\n", &["a1"]).is_err());
        assert!(textures::parse("", &["a1"]).unwrap().is_empty());
    }

    #[test]
    fn addon_tokens_only_for_our_files() {
        assert_eq!(addon_token("z:/x/provider/sdk_addons/phoenix77gt_hi.zbft"), ADDON_TOKEN + 4);
        assert_eq!(addon_token("z:/x/provider/sdk_addons/phoenix77gt.zft"), ADDON_TOKEN);
        assert_eq!(addon_token("z:/x/provider/sdk_addons/phoenix77gt_mid.zft"), ADDON_TOKEN + 2);
        assert_eq!(addon_token("z:/x/provider/sdk_addons/phoenix77gt_batchlod.zdr"), ADDON_TOKEN + 6);
        assert_eq!(addon_token("z:/x/provider/sdk_addons/vehiclehandling.zmt"), 0);
        assert_eq!(addon_token("z:/x/pack/phoenix_hi.zft"), 0);
    }

    #[test]
    fn config_and_root() {
        let (p, s, b) = parse_config(&format!("packs=/g/packs.rpf\noverride_sha256={}\nbody_sha256={}\n",
                                              "A".repeat(64), "b".repeat(64))).unwrap();
        assert_eq!((p.as_str(), s, b), ("/g/packs.rpf", "a".repeat(64), "b".repeat(64)));
        assert!(parse_config("packs=relative\noverride_sha256=00").is_err());
        assert!(parse_config("evil=1").is_err());
        assert_eq!(left_out("packs=/g\nunregistered=a_hi.zft\nundeclared=b.zft\n", "unregistered"), ["a_hi.zft"]);
        assert_eq!(lids::wanted("packs=/g\nrelatch=dyfurai\n relatch=b\n"), ["dyfurai", "b"]);
        assert_eq!(title_root("/srv/x/provider/").as_deref(), Some("Z:/srv/x/provider"));
        assert_eq!(title_root("relative"), None);
        assert_eq!(title_root(&format!("/{}", "a".repeat(300))), None);
    }

    #[test]
    fn sha256_known_vectors() {
        assert_eq!(sha_hex(b""), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
        assert_eq!(sha_hex(b"abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
        let long = vec![b'a'; 1_000_000];
        assert_eq!(sha_hex(&long), "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0");
    }
}
