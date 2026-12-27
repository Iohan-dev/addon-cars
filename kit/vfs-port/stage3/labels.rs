//! In-memory display names for add-on vehicles (Vehicle Forge `vehicles.lang`).
//!
//! The title resolves a text label through `CText::Get` (RVA `0x0375D280`), which calls the
//! table lookup `0x037580D0` at the call site `0x0375D28C` and then asks the returned entry
//! (vtable slot 1) for its string. Add-on labels (`vsdk_name_<stem>`, `vsdk_make_<stem>`) are in
//! no loaded table, so that lookup misses. We hook only that one call site: when the stock lookup
//! returns null for one of our label hashes, we return an entry we own. A stock hit always wins.
//! No title table or file is written. Finding LOA-007, checked again with objdump
//! on 21 Dec 2026.
use pengvin_mod::hooks::Regs;
use std::cell::Cell;
use std::ffi::CString;
use std::sync::OnceLock;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};

/// `call 0x037580D0` inside `CText::Get` (inside `GETTER_BYTES`).
pub const GET_CALL_SITE: usize = 0x0375_d28c;
pub const LOOKUP: usize = 0x0375_80d0;
pub const LOOKUP_PROLOGUE: [u8; 16] = [
    0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x78,
];
/// `CText::Get` (`0x0375D280`) from after its 7-byte prologue through the hooked call and the
/// use of its result: `xor r9d,r9d; xor esi,esi; call lookup; test rax,rax; je; lea rbx,[rsp+0x20]`.
/// The prologue itself is not checked: PengVIn's menu hooks it (`apps/pengvin/src/pengvin_menu/
/// page.rs`), which leaves this call site untouched.
pub const GETTER: usize = 0x0375_d287;
pub const GETTER_BYTES: [u8; 20] = [
    0x45, 0x31, 0xc9, 0x31, 0xf6, 0xe8, 0x3f, 0xae, 0xff, 0xff, 0x48, 0x85, 0xc0, 0x74, 0x29, 0x48, 0x8d,
    0x5c, 0x24, 0x20,
];
/// The only other direct caller of the lookup, `0x00C3F5D0`: takes a lock, looks the label up and hands
/// the entry itself to its caller. Checked from `mov rcx,rbx` through the call and `mov rsi,rax`.
pub const PANEL_CALL_SITE: usize = 0x00c3_f5fb;
pub const PANEL: usize = 0x00c3_f5f0;
pub const PANEL_BYTES: [u8; 22] = [
    0x48, 0x89, 0xd9, 0x89, 0xfa, 0x45, 0x31, 0xc0, 0x49, 0x89, 0xf1, 0xe8, 0xd0, 0x8a, 0xb1, 0x02, 0x4c, 0x89,
    0xf1, 0x48, 0x89, 0xc6,
];
/// `user` value of the hooks at the second call site. The stats panel (hood open) asks here for the
/// name and make (counted in game, 22 Dec 2026).
pub const AT_PANEL: usize = 1;
static PANEL_ASKED: AtomicU64 = AtomicU64::new(0);

/// Address of the title's lookup, set at init once `LOOKUP_PROLOGUE` matched (0 = off).
pub static LOOKUP_AT: AtomicUsize = AtomicUsize::new(0);
/// A stock label of the global text table (the Vitello's name). Callers of the second site also want to
/// know which table the text came from and draw nothing while that reference is unset (seen 22 Dec 2026:
/// `0:45a` for ours, `db982272:3c4` for every drawn text). Looking this label up lets the title itself
/// fill in the reference and count it, so it is released like any other.
pub const TABLE_LABEL: u32 = 0x7852_9595;
type Lookup = unsafe extern "win64" fn(*mut u64, u32, u32, *mut u64) -> usize;

/// Misses for our labels at the second call site.
pub fn panel_asked() -> u64 {
    PANEL_ASKED.load(Ordering::Relaxed)
}
/// The title's plain entry `get` (vtable `0x06501A20` slot 1), which ours reproduces.
pub const PLAIN_GET: usize = 0x0375_6770;
pub const PLAIN_GET_BYTES: [u8; 16] = [
    0x48, 0x8b, 0x41, 0x08, 0xc5, 0xf8, 0x57, 0xc0, 0x49, 0x89, 0x40, 0x18, 0xc4, 0xc1, 0x78, 0x11,
];

const MAX_TEXT: usize = 64;

/// Jenkins one-at-a-time, zero seed, no case folding (Vehicle Forge `hash32`).
pub fn joaat(s: &str) -> u32 {
    let mut h: u32 = 0;
    for &b in s.as_bytes() {
        h = h.wrapping_add(u32::from(b));
        h = h.wrapping_add(h << 10);
        h ^= h >> 6;
    }
    h = h.wrapping_add(h << 3);
    h ^= h >> 11;
    h.wrapping_add(h << 15)
}

/// One accepted label.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Label {
    pub hash: u32,
    pub label: String,
    pub text: String,
}

/// Parses `vehicles.lang` (`label<TAB>text` lines). Only `vsdk_name_<stem>`,
/// `vsdk_make_<stem>` and `vsdk_part_<stem>_<part>` for the given add-on stems, each at most once, with non-empty bounded
/// UTF-8 text without control characters. Anything else rejects the whole file.
pub fn parse_lang(text: &str, stems: &[&str]) -> Result<Vec<Label>, String> {
    let mut out: Vec<Label> = Vec::new();
    for line in text.lines().filter(|l| !l.trim().is_empty()) {
        let (label, value) = line.split_once('\t').ok_or_else(|| format!("malformed line {line:?}"))?;
        let stem = label.strip_prefix("vsdk_name_").or_else(|| label.strip_prefix("vsdk_make_"));
        let part = label.strip_prefix("vsdk_part_").is_some_and(|p| stems.iter().any(|s| p.strip_prefix(s).is_some_and(|r| r.len() > 1 && r.starts_with('_'))));
        if !part && !stem.is_some_and(|s| stems.contains(&s)) {
            return Err(format!("unexpected label {label:?}"));
        }
        if value.is_empty() || value.len() > MAX_TEXT || value.chars().any(char::is_control) {
            return Err(format!("bad text for {label}"));
        }
        let hash = joaat(label);
        if out.iter().any(|l| l.label == label || l.hash == hash) {
            return Err(format!("duplicate {label}"));
        }
        out.push(Label { hash, label: label.into(), text: value.into() });
    }
    if out.is_empty() {
        return Err("no labels".into());
    }
    Ok(out)
}

// --- the entries we hand to the title ------------------------------------------------------

/// Layout of the title's plain text entry: vtable pointer, then the string pointer at +8.
#[repr(C)]
pub struct Entry {
    vtable: &'static VTable,
    words: *const u8,
}

#[repr(C)]
pub struct VTable {
    release: unsafe extern "win64" fn(*mut Entry, u32) -> *mut Entry,
    get: unsafe extern "win64" fn(*const Entry, u32, *mut u8) -> bool,
    zero: [unsafe extern "win64" fn() -> u64; 4],
}

/// Slot 0. The title's version frees the words and, with flags, the entry. Ours are
/// process-lifetime and mod-owned, so nothing is ever freed.
unsafe extern "win64" fn release(this: *mut Entry, _flags: u32) -> *mut Entry {
    this
}

/// Slot 1, same effect as `0x03756770`: record[0..16] = 0, record.u16[+0x10] = 0,
/// record[+0x18] = words; returns words != null.
unsafe extern "win64" fn get(this: *const Entry, _variant: u32, record: *mut u8) -> bool {
    // SAFETY: called by the title with our entry and its 0x20-byte stack record.
    unsafe {
        let words = (*this).words;
        std::ptr::write_bytes(record, 0, 16);
        record.add(0x10).cast::<u16>().write_unaligned(0);
        record.add(0x18).cast::<*const u8>().write_unaligned(words);
        !words.is_null()
    }
}

/// Slots 2–5, as `0x00004810` (`xor eax,eax; ret`).
unsafe extern "win64" fn zero() -> u64 {
    0
}

static VTABLE: VTable = VTable { release, get, zero: [zero; 4] };

struct Served {
    hash: u32,
    entry: usize,
    hits: AtomicU64,
}

static SERVED: OnceLock<Vec<Served>> = OnceLock::new();
/// Gate for the call-site hook; set once the add-on set is registered.
pub static GATE: AtomicU64 = AtomicU64::new(0);
static UNPAIRED: AtomicU64 = AtomicU64::new(0);

/// Builds the process-lifetime entries. Call once at init, before the hook is staged.
pub fn install(labels: &[Label]) -> bool {
    let mut served = Vec::new();
    for l in labels {
        let Ok(text) = CString::new(l.text.as_str()) else { return false };
        let words = Box::leak(text.into_boxed_c_str()).as_ptr().cast::<u8>();
        let entry: &'static mut Entry = Box::leak(Box::new(Entry { vtable: &VTABLE, words }));
        served.push(Served { hash: l.hash, entry: std::ptr::from_mut(entry) as usize, hits: AtomicU64::new(0) });
    }
    SERVED.set(served).is_ok()
}

/// `(hash, hits)` for each served label, plus calls that could not be paired.
pub fn stats() -> (Vec<(u32, u64)>, u64) {
    let rows = SERVED.get().map_or_else(Vec::new, |s| {
        s.iter().map(|x| (x.hash, x.hits.load(Ordering::Relaxed))).collect()
    });
    (rows, UNPAIRED.load(Ordering::Relaxed))
}

// --- the call-site hook --------------------------------------------------------------------

const DEPTH: usize = 8;

thread_local! {
    /// Index+1 of the served label asked for by each in-flight lookup on this thread (0 = not ours).
    static PENDING: Cell<[u8; DEPTH]> = const { Cell::new([0; DEPTH]) };
    static DEPTH_NOW: Cell<usize> = const { Cell::new(0) };
}

fn index_of(hash: u32) -> u8 {
    SERVED.get().and_then(|s| s.iter().position(|x| x.hash == hash)).map_or(0, |i| (i + 1) as u8)
}

/// Before `call lookup`: remember whether EDX is one of ours. PengVIn runs the matching `after`
/// on the same thread in LIFO order, so a per-thread stack pairs them.
pub unsafe extern "C" fn before_lookup(_user: usize, regs: *mut Regs) {
    // SAFETY: the host passes this thread's saved frame.
    let Some(regs) = (unsafe { regs.as_ref() }) else { return };
    let idx = index_of(regs.rdx as u32);
    let _ = DEPTH_NOW.try_with(|d| {
        let n = d.get();
        if n < DEPTH {
            let _ = PENDING.try_with(|p| {
                let mut a = p.get();
                a[n] = idx;
                p.set(a);
            });
        }
        d.set(n + 1);
    });
}

/// After `call lookup`: on a miss for one of ours, return our entry instead of null.
pub unsafe extern "C" fn after_lookup(user: usize, regs: *mut Regs) {
    // SAFETY: the host passes this thread's saved frame; RAX is the lookup's return value.
    let Some(regs) = (unsafe { regs.as_mut() }) else { return };
    let idx = DEPTH_NOW
        .try_with(|d| {
            let n = d.get();
            if n == 0 {
                UNPAIRED.fetch_add(1, Ordering::Relaxed);
                return 0;
            }
            d.set(n - 1);
            if n - 1 < DEPTH { PENDING.try_with(|p| p.get()[n - 1]).unwrap_or(0) } else { 0 }
        })
        .unwrap_or(0);
    if idx == 0 || regs.rax != 0 {
        return;
    }
    if user == AT_PANEL {
        PANEL_ASKED.fetch_add(1, Ordering::Relaxed);
        let at = LOOKUP_AT.load(Ordering::Acquire);
        if at != 0 && regs.rsi != 0 && regs.rbx != 0 {
            // SAFETY: the checked title function with the caller's own arguments (RBX = preferred table,
            // RSI = where the reference goes), on its thread and inside the lock it holds here.
            unsafe {
                let lookup: Lookup = std::mem::transmute(at);
                lookup(regs.rbx as *mut u64, TABLE_LABEL, 0, regs.rsi as *mut u64);
            }
        }
    }
    if let Some(s) = SERVED.get().and_then(|s| s.get(usize::from(idx) - 1)) {
        s.hits.fetch_add(1, Ordering::Relaxed);
        regs.rax = s.entry as u64;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hashes_match_the_compiled_metadata() {
        // Probe run build/stage5-labels-oaljfalq: display and make hashes of phoenix77gt.
        assert_eq!(joaat("vsdk_name_phoenix77gt"), 0x02d4_337d);
        assert_eq!(joaat("vsdk_make_phoenix77gt"), 0x238f_6001);
    }

    #[test]
    fn lang_is_strict() {
        let ok = "vsdk_name_phoenix77gt\tPhoenix GT (1977)\nvsdk_make_phoenix77gt\tImponte\n";
        let l = parse_lang(ok, &["phoenix77gt"]).unwrap();
        assert_eq!(l.len(), 2);
        assert_eq!((l[0].hash, l[0].text.as_str()), (0x02d4_337d, "Phoenix GT (1977)"));
        assert_eq!(parse_lang("vsdk_part_phoenix77gt_wing\tTall Wing\n", &["phoenix77gt"]).unwrap().len(), 1);
        for bad in [
            "vsdk_part_phoenix77gt\tX\n",                           // no part
            "vsdk_part_other_wing\tX\n",                            // not our stem
            "vsdk_name_other\tX\n",                                  // not our stem
            "vsdk_name_phoenix77gt\t\n",                             // empty
            "vsdk_name_phoenix77gt Phoenix\n",                       // no tab
            "vsdk_name_phoenix77gt\tA\nvsdk_name_phoenix77gt\tB\n",  // duplicate
            "phoenix\tStock name\n",                                 // stock label
            "vsdk_name_phoenix77gt\tline\u{7}bell\n",                // control char
            "",                                                      // nothing
        ] {
            assert!(parse_lang(bad, &["phoenix77gt"]).is_err(), "{bad:?}");
        }
        assert!(parse_lang(&format!("vsdk_name_phoenix77gt\t{}\n", "x".repeat(65)), &["phoenix77gt"]).is_err());
    }

    #[test]
    fn entry_get_matches_the_title_contract() {
        let text = CString::new("Phoenix GT (1977)").unwrap();
        let e = Entry { vtable: &VTABLE, words: text.as_ptr().cast() };
        let mut record = [0xaau8; 0x20];
        // SAFETY: test-owned entry and record.
        let ok = unsafe { (e.vtable.get)(&e, 0, record.as_mut_ptr()) };
        assert!(ok);
        assert!(record[..0x12].iter().all(|&b| b == 0));
        assert_eq!(u64::from_le_bytes(record[0x18..0x20].try_into().unwrap()), text.as_ptr() as u64);
        let mut e2 = Entry { vtable: &VTABLE, words: std::ptr::null() };
        // SAFETY: as above; release never frees.
        assert!(!unsafe { (e2.vtable.get)(&e2, 0, record.as_mut_ptr()) });
        assert_eq!(unsafe { (e2.vtable.release)(&mut e2, 1) }, std::ptr::from_mut(&mut e2));
    }

    #[test]
    fn hook_serves_only_misses_for_our_hashes() {
        let labels = parse_lang("vsdk_name_phoenix77gt\tPhoenix GT (1977)\nvsdk_make_phoenix77gt\tImponte\n",
                                &["phoenix77gt"]).unwrap();
        assert!(install(&labels));
        let ours = SERVED.get().unwrap()[0].entry as u64;
        let call = |hash: u32, stock: u64| {
            let mut r = Regs { rdx: u64::from(hash) | 0xdead_0000_0000_0000, ..Regs::default() };
            unsafe { before_lookup(0, &mut r) };
            r.rax = stock;
            unsafe { after_lookup(0, &mut r) };
            r.rax
        };
        assert_eq!(call(0x02d4_337d, 0), ours); // miss for ours -> our entry
        assert_eq!(call(0x02d4_337d, 0x1234), 0x1234); // stock hit wins
        // The second call site gets the same entry and is counted apart.
        let mut r = Regs { rdx: 0x02d4_337d, ..Regs::default() };
        unsafe { before_lookup(AT_PANEL, &mut r) };
        r.rax = 0;
        unsafe { after_lookup(AT_PANEL, &mut r) };
        assert_eq!((r.rax, panel_asked()), (ours, 1));
        // It also gets the reference of the table a stock label is in, from the title's own lookup.
        unsafe extern "win64" fn fake(key: *mut u64, label: u32, _: u32, table: *mut u64) -> usize {
            assert_eq!((label, unsafe { *key }), (TABLE_LABEL, 7));
            unsafe { *table = 0x3c4_db98_2272 };
            1
        }
        LOOKUP_AT.store(fake as *const () as usize, Ordering::Release);
        let (mut key, mut table) = (7u64, 0x45a_0000_0000u64);
        let mut ask = |rax: u64| {
            let mut r = Regs { rdx: 0x02d4_337d, rbx: &raw mut key as u64, rsi: &raw mut table as u64, ..Regs::default() };
            unsafe { before_lookup(AT_PANEL, &mut r) };
            r.rax = rax;
            unsafe { after_lookup(AT_PANEL, &mut r) };
            (r.rax, table)
        };
        assert_eq!(ask(0x1234), (0x1234, 0x45a_0000_0000)); // stock hit: untouched
        assert_eq!(ask(0), (ours, 0x3c4_db98_2272));
        LOOKUP_AT.store(0, Ordering::Release);
        assert_eq!(call(0x831a_21d5, 0), 0); // stock '77 Phoenix label: untouched
        // Nested lookups pair LIFO.
        let mut outer = Regs { rdx: 0x238f_6001, ..Regs::default() };
        let mut inner = Regs { rdx: 0x1111_1111, ..Regs::default() };
        unsafe {
            before_lookup(0, &mut outer);
            before_lookup(0, &mut inner);
            after_lookup(0, &mut inner);
            after_lookup(0, &mut outer);
        }
        assert_eq!(inner.rax, 0);
        assert_eq!(outer.rax, SERVED.get().unwrap()[1].entry as u64);
        let (rows, unpaired) = stats();
        assert_eq!((rows[0].1, rows[1].1, unpaired), (3, 1, 0));
        unsafe { after_lookup(0, &mut outer) };
        assert_eq!(stats().1, 1);
    }
}
