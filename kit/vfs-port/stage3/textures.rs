//! Asks the title for the textures that add-on models name.
//!
//! A model names its textures by 64-bit hash; the pixels lie in the title's texture databases. For a file from
//! one of its archives the title reads a list of these names from the archive's table of contents
//! (`0x0518C4C0` counts, `0x004657A0` reads) and requests them while the model loads (`0x0528F2E0`). It does that
//! only for archives, so an add-on's leather, dials, screens and badges stay blank unless a stock car needs the
//! same textures. Here the title's own request function (`0x002EAEB0`, 41 callers) is called once per add-on with
//! the names from `provider/textures.tsv` (written by vehicle-research/tools/texturelist.py), and the request is
//! kept until the title ends. Nothing of the title is changed.
//!
//! A request also says how much detail is wanted, 0 to 3, and 0 is the coarsest version, not the finest. For its own
//! cars the title asks for 3 while the player sits inside and for 1 otherwise, so `follow` does the same with the
//! title's own function (`0x051AC2B0`). With 0 the dials can't be read (vehicle-research E048).
use std::collections::BTreeMap;
use std::sync::{Mutex, OnceLock};
use std::sync::atomic::{AtomicBool, Ordering};

const REQUEST: usize = 0x002e_aeb0;
const WEIGHT: usize = 0x0528_f760;
const DETAIL: usize = 0x051a_c2b0;
/// Wanted detail of a car the player sits in, and of any other.
const INSIDE: u8 = 3;
const OUTSIDE: u8 = 1;
/// Start of each function, checked before any is called.
pub const CODE: [(usize, &[u8]); 3] = [
    (DETAIL, &[0x80, 0xfa, 0x03, 0x77, 0x5e, 0xf7, 0x01, 0xff, 0xff, 0xff, 0x1f, 0x74, 0x56, 0x48, 0x83, 0x3d]),
    (REQUEST, &[0x41, 0x56, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x30, 0x40, 0x8a, 0xac, 0x24, 0x80, 0]),
    (WEIGHT, &[0x81, 0xe1, 0xff, 0xff, 0xff, 0x1f, 0x74, 0x1c, 0x48, 0x8b, 0x05]),
];
/// "No request", what the title itself puts into the variable first.
const NONE: u32 = 0x8000_0000;
/// The group the title uses for requests without a special owner (its table at `0x0655BCF0`).
const GROUP: u32 = 9;
/// Limit of one model; stock vehicles name up to 60.
const MAX: usize = 512;

#[repr(C)]
struct Names {
    first: *const u64,
    count: u32,
}
type Request = unsafe extern "win64" fn(*mut u32, *const Names, u8, u32, u8);
type Weight = unsafe extern "win64" fn(u32, f32);
type Detail = unsafe extern "win64" fn(*mut u32, u8);

/// Model, its key in the title, the names of its textures.
type Wanted = (String, u64, Vec<u64>);
static WANTED: OnceLock<Vec<Wanted>> = OnceLock::new();
static DONE: AtomicBool = AtomicBool::new(false);
/// Model, key, the title's handle; its upper three bits are the wanted detail.
static HANDLES: Mutex<Vec<(String, u64, u32)>> = Mutex::new(Vec::new());

/// `model<TAB>16 hex digits` per line, lines of one model together; only registered models.
pub fn parse(text: &str, models: &[&str]) -> Result<Vec<(String, Vec<u64>)>, String> {
    let mut out: Vec<(String, Vec<u64>)> = Vec::new();
    for line in text.lines() {
        let (model, name) = line.split_once('\t').ok_or("textures.tsv: no tab")?;
        if !models.contains(&model) {
            return Err(format!("textures.tsv: unknown model {model:?}"));
        }
        let name = (name.len() == 16).then(|| u64::from_str_radix(name, 16).ok()).flatten()
            .filter(|&n| n != 0).ok_or(format!("textures.tsv: bad name {name:?}"))?;
        match out.last_mut() {
            Some((m, names)) if m == model => names.push(name),
            _ => out.push((model.into(), vec![name])),
        }
    }
    if let Some((m, _)) = out.iter().find(|(_, n)| n.len() > MAX) {
        return Err(format!("textures.tsv: too many names for {m}"));
    }
    Ok(out)
}
pub fn install(list: Vec<Wanted>) {
    let _ = WANTED.set(list);
}

/// `PHOENIX_TEXTURE_LEVEL=0..3`: this detail for good, for tests.
fn fixed() -> Option<u8> {
    static LEVEL: OnceLock<Option<u8>> = OnceLock::new();
    *LEVEL.get_or_init(|| std::env::var("PHOENIX_TEXTURE_LEVEL").ok()?.parse().ok().filter(|&v| v <= 3))
}

/// The detail a request should ask for, if it asks for another now.
fn change(handle: u32, inside: bool) -> Option<u8> {
    let want = if inside { INSIDE } else { OUTSIDE };
    (handle & 0x1fff_ffff != 0 && (handle >> 29) as u8 != want).then_some(want)
}

/// All detail for the add-on the player sits in, less for the others. Script thread only, after `CODE` matched.
pub fn follow(base: usize, players: Option<u64>) {
    if fixed().is_some() {
        return;
    }
    // SAFETY: the start was compared with `CODE`. It swaps the handle's upper bits and moves its count at the request.
    let detail = unsafe { std::mem::transmute::<usize, Detail>(base + DETAIL) };
    for (_, key, handle) in HANDLES.lock().unwrap().iter_mut() {
        if let Some(want) = change(*handle, players == Some(*key)) {
            unsafe { detail(handle, want) };
        }
    }
}

/// Requests everything once. Script thread only, after `CODE` matched; `base` is the title's image.
pub fn tick(base: usize) -> Option<String> {
    let list = WANTED.get().filter(|l| !l.is_empty())?;
    if DONE.swap(true, Ordering::AcqRel) {
        return None;
    }
    // SAFETY: both starts were compared with `CODE`. The request copies the names; its first act is to release
    // the handle it is given, which NONE makes a no-op. The weight function ignores a zero handle.
    let (request, weight) = unsafe {
        (std::mem::transmute::<usize, Request>(base + REQUEST), std::mem::transmute::<usize, Weight>(base + WEIGHT))
    };
    let level = fixed().unwrap_or(OUTSIDE);
    let mut line = format!("textures requested, detail {level}:");
    for (model, key, names) in list {
        let mut handle = NONE;
        let names = Names { first: names.as_ptr(), count: names.len() as u32 };
        unsafe {
            request(&mut handle, &names, level, GROUP, 0);
            weight(handle, 1.);
        }
        HANDLES.lock().unwrap().push((model.clone(), *key, handle));
        line += &format!(" {model}={}/{handle:#x}", names.count);
    }
    Some(line)
}

/// Tables of the texture loader (vehicle-research E048): requests, their name trees, one object per texture, the
/// banks of loaded textures and what is loaded of each. Only read, and only with `PHOENIX_TEXTURE_LOG=1`.
const REQUESTS: usize = 0x098c_c2c8;
const OBJECTS: usize = 0x098c_c2d0;
const NODES: usize = 0x098c_c2d8;
const BANKS: usize = 0x098d_4b40;
const VIEWS: usize = 0x09c3_e108;

/// Of one texture: the level the loader works towards (0 = coarsest, 3 = finest, 4 = none) and two bytes of the loaded one.
type State = (u8, u8, u8);

/// (wanted level, granted level, group, state of each texture) of one request.
fn states(read: &dyn Fn(usize, &mut [u8]) -> bool, base: usize, handle: u32) -> Option<(u8, u8, u8, BTreeMap<u64, State>)> {
    let u64_at = |at: usize| { let mut b = [0; 8]; read(at, &mut b).then(|| u64::from_le_bytes(b)) };
    let table = |rva: usize| u64_at(base + rva).filter(|&p| p != 0).map(|p| p as usize);
    let (requests, objects, nodes, views) = (table(REQUESTS)?, table(OBJECTS)?, table(NODES)?, table(VIEWS)?);
    let mut r = [0u8; 16];
    let number = (handle & 0x1fff_ffff).checked_sub(1)? as usize;
    if !read(requests + number * 16, &mut r) { return None }
    let word = |b: &[u8], at: usize| u32::from_le_bytes(b[at..at + 4].try_into().unwrap());
    let half = |b: &[u8], at: usize| u32::from(u16::from_le_bytes([b[at], b[at + 1]]));
    let (mut todo, mut out) = (vec![word(&r, 8) & 0x3_ffff], BTreeMap::new());
    while let Some(n) = todo.pop() {
        if n == 0 || out.len() > MAX { continue }
        let mut b = [0u8; 0x30];
        if !read(nodes + (n as usize - 1) * 0x30, &mut b) { return None }
        todo.push(half(&b, 0x20) | (u32::from(b[0x24]) & 3) << 16);
        todo.push(half(&b, 0x22) | (u32::from(b[0x24]) & 12) << 14);
        for i in 0..=usize::from(b[0x25]).min(3) {
            let name = u64::from_le_bytes(b[8 * i..8 * i + 8].try_into().unwrap());
            let id = half(&b, 0x26 + 2 * i) as usize;
            let mut o = [0u8; 16];
            if id == 0 || !read(objects + (id - 1) * 16, &mut o) { continue }
            let v = word(&o, 4);
            let mut state = ((v >> 26) as u8 & 7, 0xff, 0xff);
            let (mut e, mut w) = ([0u8; 8], [0u8; 16]);
            if let Some(bank) = u64_at(base + BANKS + 8 * (v as usize >> 15 & 0xff)).filter(|&p| p != 0)
                && read(bank as usize + 8 * (v as usize & 0x7fff), &mut e)
                && read(views + 16 * half(&e, 6) as usize, &mut w) {
                (state.1, state.2) = (w[12], w[14]);
            }
            out.insert(name, state);
        }
    }
    Some((r[13] >> 1 & 7, r[14] >> 1 & 7, r[14] >> 4, out))
}

/// What changed since the last call, one line per add-on.
pub fn watch(read: &dyn Fn(usize, &mut [u8]) -> bool, base: usize) -> Vec<String> {
    static LAST: Mutex<BTreeMap<String, BTreeMap<u64, State>>> = Mutex::new(BTreeMap::new());
    let ms = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_millis());
    let mut last = LAST.lock().unwrap();
    HANDLES.lock().unwrap().iter().filter_map(|(model, _, handle)| {
        let (wanted, granted, group, now) = states(read, base, *handle)?;
        let old = last.entry(model.clone()).or_default();
        let line: String = now.iter().filter(|(k, v)| old.get(*k) != Some(*v)).map(|(k, v)| format!(" {k:016x}={}/{}/{}", v.0, v.1, v.2)).collect();
        *old = now;
        (!line.is_empty()).then(|| format!("texture_levels ms={ms} {model} wanted={wanted} granted={granted} group={group} of={}{line}", old.len()))
    }).collect()
}

/// `PHOENIX_PICTURE_WATCH=FILE` (names, 16 hex digits a line): every request of the title that holds one of these
/// pictures, with the state of the picture; what changed since the last call (E087). Only reads.
pub fn pictures(read: &dyn Fn(usize, &mut [u8]) -> bool, base: usize) -> Vec<String> {
    static NAMES: OnceLock<std::collections::BTreeSet<u64>> = OnceLock::new();
    static LAST: Mutex<BTreeMap<u64, String>> = Mutex::new(BTreeMap::new());
    let names = NAMES.get_or_init(|| std::env::var("PHOENIX_PICTURE_WATCH").ok().and_then(|f| std::fs::read_to_string(f).ok())
        .map(|t| t.lines().filter_map(|l| u64::from_str_radix(l.trim(), 16).ok()).collect()).unwrap_or_default());
    if names.is_empty() { return Vec::new() }
    let u64_at = |at: usize| { let mut b = [0; 8]; read(at, &mut b).then(|| u64::from_le_bytes(b)) };
    let table = |rva: usize| u64_at(base + rva).filter(|&p| p != 0).map(|p| p as usize);
    let (Some(requests), Some(objects), Some(nodes), Some(views)) = (table(REQUESTS), table(OBJECTS), table(NODES), table(VIEWS)) else { return Vec::new() };
    // Both tables in pieces, up to the first piece that can't be read.
    let copy = |at: usize, most: usize| {
        let mut all = Vec::new();
        while all.len() < most {
            let mut b = vec![0u8; 0x1_0000];
            if !read(at + all.len(), &mut b) { break }
            all.append(&mut b);
        }
        all
    };
    let (r, n) = (copy(requests, 0x4_0000 * 16), copy(nodes, 0x4_0000 * 0x30));
    let word = |b: &[u8], at: usize| u32::from_le_bytes(b[at..at + 4].try_into().unwrap());
    let half = |b: &[u8], at: usize| u32::from(u16::from_le_bytes([b[at], b[at + 1]]));
    // Nodes with one of the names, then every way up from each to the requests: trees share nodes, so one node can have many above it.
    let mut holds: BTreeMap<u32, Vec<(u64, usize)>> = BTreeMap::new();
    let count = n.len() / 0x30 + 1;
    let (mut above, mut links) = (vec![0u32; count], vec![(0u32, 0u32)]);
    for (i, b) in n.chunks_exact(0x30).enumerate() {
        let me = i as u32 + 1;
        for child in [half(b, 0x20) | (u32::from(b[0x24]) & 3) << 16, half(b, 0x22) | (u32::from(b[0x24]) & 12) << 14] {
            if child != 0 && (child as usize) < count {
                links.push((me, above[child as usize]));
                above[child as usize] = links.len() as u32 - 1;
            }
        }
        for k in 0..=usize::from(b[0x25]).min(3) {
            let name = u64::from_le_bytes(b[8 * k..8 * k + 8].try_into().unwrap());
            if names.contains(&name) { holds.entry(me).or_default().push((name, half(b, 0x26 + 2 * k) as usize)) }
        }
    }
    let mut roots: std::collections::HashMap<u32, Vec<usize>> = std::collections::HashMap::new();
    for (i, b) in r.chunks_exact(16).enumerate() {
        let root = word(b, 8) & 0x3_ffff;
        if root != 0 { roots.entry(root).or_default().push(i) }
    }
    let mut now = BTreeMap::new();
    for (node, all) in holds {
        let (mut todo, mut seen, mut asks) = (vec![node], std::collections::HashSet::new(), Vec::new());
        while let Some(x) = todo.pop() {
            if seen.len() > 20_000 || !seen.insert(x) { continue }
            asks.extend(roots.get(&x).into_iter().flatten().copied());
            let mut l = above.get(x as usize).copied().unwrap_or(0) as usize;
            while l != 0 { todo.push(links[l].0); l = links[l].1 as usize }
        }
        if asks.is_empty() { continue }
        for (name, id) in all {
            let mut o = [0u8; 16];
            if id == 0 || !read(objects + (id - 1) * 16, &mut o) { continue }
            let v = word(&o, 4);
            let (mut e, mut w) = ([0u8; 8], [0u8; 16]);
            let loaded = u64_at(base + BANKS + 8 * (v as usize >> 15 & 0xff)).filter(|&p| p != 0).is_some_and(|bank|
                read(bank as usize + 8 * (v as usize & 0x7fff), &mut e) && read(views + 16 * half(&e, 6) as usize, &mut w));
            let one: &mut (String, BTreeMap<String, usize>) = now.entry(name).or_default();
            one.0 = format!("level={} bank={:#x} view={:#x} size={}/{} loaded={loaded} head={:08x}", v >> 26 & 7, v & 0x3ff_ffff, half(&e, 6), w[12], w[14], word(&o, 0));
            for q in &asks {
                let b = &r[16 * q..16 * q + 16];
                *one.1.entry(format!("{}/{}/{}", b[13] >> 1 & 7, b[14] >> 1 & 7, b[14] >> 4)).or_default() += 1;
            }
        }
    }
    let ms = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_millis());
    let mut last = LAST.lock().unwrap();
    let now: BTreeMap<u64, String> = now.into_iter().map(|(k, (state, asked))| (k, format!("{state} requests(wants/gets/group)={asked:?}"))).collect();
    let mut out: Vec<String> = now.iter().filter(|(k, v)| last.get(*k) != Some(*v)).map(|(k, v)| format!("picture ms={ms} {k:016x} {v}")).collect();
    out.extend(last.keys().filter(|k| !now.contains_key(*k)).map(|k| format!("picture ms={ms} {k:016x} gone")));
    *last = now;
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detail_changes_only_when_needed() {
        assert_eq!(change(1 << 29 | 7, false), None);
        assert_eq!(change(1 << 29 | 7, true), Some(3));
        assert_eq!(change(3 << 29 | 7, true), None);
        assert_eq!(change(3 << 29 | 7, false), Some(1));
        assert_eq!(change(NONE, true), None);
    }

    #[test]
    fn levels_are_read_through_the_tables() {
        let mut m = vec![0u8; 0x4000];
        let put = |m: &mut Vec<u8>, at: usize, b: &[u8]| m[at..at + b.len()].copy_from_slice(b);
        // Pointers of the image live at 0x0..0x900 of the fake memory, the tables behind them.
        let image = |at: usize| match at { REQUESTS => 0, OBJECTS => 8, NODES => 16, VIEWS => 24, x if (BANKS..BANKS + 0x800).contains(&x) => 0x100 + x - BANKS, _ => usize::MAX };
        for (at, p) in [(0, 0x1000u64), (8, 0x1100), (16, 0x1200), (24, 0x1400), (0x100 + 8, 0x1600)] { put(&mut m, at, &p.to_le_bytes()) }
        put(&mut m, 0x1010 + 8, &1u32.to_le_bytes()); put(&mut m, 0x1010 + 13, &[1 << 1, 3 << 1 | 9 << 4]);
        // First node: two names, right child is node 2 with one name.
        put(&mut m, 0x1200, &5u64.to_le_bytes()); put(&mut m, 0x1208, &6u64.to_le_bytes());
        put(&mut m, 0x1222, &[2, 0, 0, 1, 1, 0, 2, 0]);
        put(&mut m, 0x1230, &9u64.to_le_bytes()); put(&mut m, 0x1230 + 0x26, &[0, 0]);
        put(&mut m, 0x1100 + 4, &(2u32 << 26 | 1 << 15 | 3).to_le_bytes()); put(&mut m, 0x1110 + 4, &(4u32 << 26).to_le_bytes());
        put(&mut m, 0x1600 + 8 * 3 + 6, &[2, 0]); put(&mut m, 0x1400 + 32 + 12, &[7, 0, 5]);
        let base = 0x1_4000_0000;
        let read = |at: usize, b: &mut [u8]| {
            let at = if at >= base { image(at - base) } else { at };
            if at == usize::MAX || at + b.len() > m.len() { return false }
            b.copy_from_slice(&m[at..at + b.len()]); true
        };
        let (wanted, granted, group, all) = states(&read, base, 2).unwrap();
        assert_eq!((wanted, granted, group), (1, 3, 9));
        assert_eq!(all.into_iter().collect::<Vec<_>>(), [(5, (2, 7, 5)), (6, (4, 255, 255))]);
        assert!(states(&read, base, NONE).is_none());
    }
}
