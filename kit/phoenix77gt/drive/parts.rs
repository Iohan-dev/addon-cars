//! Shop rows for add-ons' own workshop parts: a name, a price and the permission to be sold (vehicle-research E077).
//! PHOENIX_ITEMS_FILE names a file `own-items.tsv` that addparts.py wrote into the startup set; one line per part:
//!   item, stock item it follows, part, model, price, label of its name (all but the price in hex)
//! The item itself is answered at the game's lookup from the start on (item.rs), so that a save with the part loads. Once the
//! lists of the shops are loaded, longer copies of three of their tables stand in for them until the game closes: names, costs,
//! what an item consists of. And a row in the table of unlocks. Every row is a copy of the stock item's; nothing else changes.
use super::buy::{Lent, key, kept, priced, print, rows, word};
use super::unlock;
use pengvin_mod::Host;
use std::fmt::Write;
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};

#[derive(Clone, Debug, PartialEq)]
pub struct Own {
    pub item: u32,
    pub like: u32,
    pub part: u32,
    pub model: u64,
    pub price: u32,
    pub label: u32,
}

pub fn parse(text: &str) -> Result<Vec<Own>, String> {
    let mut all: Vec<Own> = Vec::new();
    for line in text.lines().filter(|l| !l.is_empty()) {
        let bad = || format!("own item: bad line {line:?}");
        let w: Vec<&str> = line.split('\t').collect();
        let hex = |i: usize| u32::from_str_radix(w.get(i)?, 16).ok().filter(|h| *h != 0);
        let one = || Some(Own {
            item: hex(0)?, like: hex(1)?, part: hex(2)?, model: u64::from_str_radix(w.get(3)?, 16).ok()?, price: w.get(4)?.parse().ok().filter(|p| (1..=100_000_000).contains(p))?, label: hex(5)?,
        });
        let own = one().filter(|o| w.len() == 6 && o.item != o.like).ok_or_else(bad)?;
        if all.iter().any(|o| o.item == own.item) {
            return Err(bad());
        }
        all.push(own);
    }
    Ok(all)
}
/// The parts of the set, if there are any. An unreadable file counts as none; `start` says so.
pub fn wanted() -> Result<Vec<Own>, String> {
    let Ok(path) = std::env::var("PHOENIX_ITEMS_FILE") else { return Ok(Vec::new()) };
    parse(&std::fs::read_to_string(&path).map_err(|e| format!("{path}: {e}"))?)
}

/// The list with more rows, still in order; None when it isn't in order, a key is there already, or it gets too long.
fn with<const N: usize>(old: &[[u8; N]], new: Vec<[u8; N]>) -> Option<Vec<[u8; N]>> {
    let mut all = [old, &new].concat();
    all.sort_by_key(|r| key(r));
    (all.len() <= usize::from(u16::MAX) && old.windows(2).all(|w| key(&w[0]) < key(&w[1])) && all.windows(2).all(|w| key(&w[0]) < key(&w[1]))).then_some(all)
}
fn like<const N: usize>(rows: &[[u8; N]], item: u32) -> Option<[u8; N]> {
    rows.binary_search_by_key(&item, |r| key(r)).ok().map(|i| rows[i])
}
fn put(b: &mut [u8], at: usize, v: &[u8]) {
    b[at..at + v.len()].copy_from_slice(v);
}

/// The items' own file: where it is, and in it the table of names, 22,412 rows of 0x30 bytes. Read with tools/catalog.py.
const NAMES: usize = 0xabb_75a0;
const NAME_ROWS: (usize, usize) = (0x110, 0x118);
const STOCK_NAMES: usize = 22_412;
/// The costs and what an item consists of, in the file with the prices.
const PRICES: usize = 0xabb_9aa8;
const COST_ROWS: (usize, usize) = (0x30, 0x38);
const CONTENT_ROWS: (usize, usize) = (0x18, 0x20);
const STOCK_COSTS: usize = 25_064;
const STOCK_CONTENT: (usize, u64) = (26_696, 0xc4a4_2655_997a_4364);

fn read(host: &Host, at: u64, n: usize) -> Option<Vec<u8>> {
    let mut b = vec![0; n];
    host.memory().read(at as usize, &mut b).then_some(b)
}

/// The two uses of a text that name an item; a third, on some items, describes it and stays the stock item's.
const NAME_USES: [u32; 2] = [0x7318_6832, 0x1e32_a1bb];

/// The row of a name: the key twice, then a list of (use, list of labels).
fn named(host: &Host, row: [u8; 0x30], own: &Own) -> Option<[u8; 0x30]> {
    let (mut row, n) = (row, usize::from(row[0x18]));
    let mut uses = read(host, word(&row, 0x10), n * 0x18).filter(|_| (1..=8).contains(&n) && key(&row[8..]) == own.like)?;
    let labels = kept(&own.label.to_le_bytes());
    for one in uses.chunks_exact_mut(0x18).filter(|u| NAME_USES.contains(&key(u))) {
        if one[0x10] != 1 {
            return None;
        }
        put(one, 8, &labels.to_le_bytes());
    }
    put(&mut row, 0, &own.item.to_le_bytes());
    put(&mut row, 8, &own.item.to_le_bytes());
    put(&mut row, 0x10, &kept(&uses).to_le_bytes());
    Some(row)
}
/// The row of what an item consists of: the key twice, then the record that names it once more.
fn content(host: &Host, row: [u8; 0x40], own: &Own) -> Option<[u8; 0x40]> {
    let mut row = row;
    let mut record = read(host, word(&row, 0x20), 0x30).filter(|r| key(&row[8..]) == own.like && row[0x28] == 1 && key(r) == own.like)?;
    put(&mut record, 0, &own.item.to_le_bytes());
    put(&mut row, 0, &own.item.to_le_bytes());
    put(&mut row, 8, &own.item.to_le_bytes());
    put(&mut row, 0x20, &kept(&record).to_le_bytes());
    Some(row)
}

static DONE: AtomicBool = AtomicBool::new(false);

pub fn done() -> bool {
    DONE.load(Ordering::Acquire)
}
/// The items whose rows are in the lists by now; empty when nothing was changed.
static ADDED: Mutex<Vec<u32>> = Mutex::new(Vec::new());
pub fn added() -> usize {
    ADDED.lock().map_or(0, |a| a.len())
}
pub fn is_own(item: u32) -> bool {
    ADDED.lock().is_ok_and(|a| a.contains(&item))
}
/// Once, on the script thread with the world loaded: lines for the log.
pub fn once(host: &Host) -> Vec<String> {
    if DONE.swap(true, Ordering::AcqRel) {
        return Vec::new();
    }
    match wanted() {
        Ok(own) if own.is_empty() => Vec::new(),
        Ok(own) => {
            let mut say = lists(host, &own).map_or_else(|e| vec![format!("own parts: {e}; nothing changed")], |s| vec![s]);
            for o in &own {
                // The row stays until the game closes; dropping it changes nothing.
                say.push(unlock::Row::add(host, o.item, o.like).map_or_else(|e| format!("own part {:08x}: not for sale, {e}", o.item), |(_, m)| format!("own part {:08x}: marks {m:#04x}, price {}", o.item, o.price)));
            }
            say
        }
        Err(e) => vec![e],
    }
}

fn lists(host: &Host, own: &[Own]) -> Result<String, String> {
    let (names, at_names, n_names, old_names) = rows::<0x30>(host, NAMES, NAME_ROWS).ok_or("no list of names")?;
    let (costs, at_costs, n_costs, old_costs) = rows::<0x28>(host, PRICES, COST_ROWS).ok_or("no list of costs")?;
    let (things, at_things, n_things, old_things) = rows::<0x40>(host, PRICES, CONTENT_ROWS).ok_or("no list of items")?;
    let found = (old_names.len(), old_costs.len(), (old_things.len(), print(old_things.iter().map(|r| key(r)))));
    if found != (STOCK_NAMES, STOCK_COSTS, STOCK_CONTENT) {
        return Err(format!("the lists aren't those of this build: {found:?}"));
    }
    let missing = |o: &Own, what: &str| format!("item {:08x} has no usable {what}", o.like);
    let (mut a, mut b, mut c) = (Vec::new(), Vec::new(), Vec::new());
    for o in own {
        a.push(like(&old_names, o.like).and_then(|r| named(host, r, o)).ok_or_else(|| missing(o, "name"))?);
        let mut cost = like(&old_costs, o.like).and_then(|r| priced(host, &r, o.price)).ok_or_else(|| missing(o, "price"))?;
        put(&mut cost, 0, &o.item.to_le_bytes());
        b.push(cost);
        c.push(like(&old_things, o.like).and_then(|r| content(host, r, o)).ok_or_else(|| missing(o, "content"))?);
    }
    let taken = "one of our keys is in a list already";
    let (a, b, c) = (with(&old_names, a).ok_or(taken)?, with(&old_costs, b).ok_or(taken)?, with(&old_things, c).ok_or(taken)?);
    // Everything fits: only now the lists are exchanged.
    Lent::lend(names, NAME_ROWS, at_names, n_names, a);
    Lent::lend(costs, COST_ROWS, at_costs, n_costs, b);
    Lent::lend(things, CONTENT_ROWS, at_things, n_things, c);
    if let Ok(mut all) = ADDED.lock() {
        all.extend(own.iter().map(|o| o.item));
    }
    Ok(format!("own parts: {} rows more in names, costs and items", own.len()))
}

/// Parts for stock cars. A stock car's record comes from a file of its own that the game loads again and again, so its list of parts
/// is made longer in the running game, in the table of all families (E080). `own-lists.tsv` beside the items: family, number and
/// fingerprint of the stock list, part. Only a list that is still the stock one is touched, and nothing else of the record.
const FAMILIES: usize = 0xa92_2f20;
const HEAP: usize = 0xab8_3ec0;
/// Where the pointers to the tables of the other kinds of records lie, FAMILIES among them.
const TABLES: std::ops::Range<usize> = 0xa92_2e00..0xa92_3100;
/// Every record has its name here, families and parts alike.
const RECORD_NAME: usize = 0x20;
const FAMILY_SIZE: usize = 0x80;

#[derive(Clone, Debug, PartialEq)]
pub struct Longer {
    family: u32,
    stock: (usize, u64),
    parts: Vec<u32>,
}
pub fn parse_lists(text: &str) -> Result<Vec<Longer>, String> {
    let mut all: Vec<Longer> = Vec::new();
    for line in text.lines().filter(|l| !l.is_empty()) {
        let w: Vec<&str> = line.split('\t').collect();
        let hex = |i: usize| u32::from_str_radix(w.get(i)?, 16).ok().filter(|h| *h != 0);
        let one = || Some((hex(0)?, (w.get(1)?.parse::<usize>().ok().filter(|n| (1..4096).contains(n))?, u64::from_str_radix(w.get(2)?, 16).ok()?), hex(3)?));
        let (family, stock, part) = one().filter(|_| w.len() == 4).ok_or_else(|| format!("own list: bad line {line:?}"))?;
        match all.iter_mut().find(|l| l.family == family) {
            Some(l) if l.stock == stock && !l.parts.contains(&part) => l.parts.push(part),
            Some(_) => return Err(format!("own list: bad line {line:?}")),
            None => all.push(Longer { family, stock, parts: vec![part] }),
        }
    }
    Ok(all)
}
/// The names of a longer list, if this is the stock one; None if ours are in already or it is another list.
fn longer(have: &[u32], want: &Longer) -> Result<Option<Vec<u32>>, String> {
    if want.parts.iter().all(|p| have.contains(p)) {
        return Ok(None);
    }
    let found = (have.len(), print(have.iter().copied()));
    if found != want.stock {
        return Err(format!("family {:08x}: not the stock list, {found:x?}; left as it is", want.family));
    }
    Ok(Some([have, &want.parts].concat()))
}
fn lists_wanted() -> Result<Vec<Longer>, String> {
    let Some(path) = std::env::var_os("PHOENIX_ITEMS_FILE").map(|p| std::path::Path::new(&p).with_file_name("own-lists.tsv")).filter(|p| p.exists()) else { return Ok(Vec::new()) };
    parse_lists(&std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?)
}
/// Address of a family's record in the running game.
fn family(host: &Host, name: u32) -> Option<usize> {
    let m = host.memory();
    // SAFETY: plain numbers, read through the host, which checks that the memory is there.
    unsafe {
        let table = m.read_val::<usize>(host.title_base() + FAMILIES).filter(|t| *t != 0)?;
        let (n, refs, heap) = (m.read_val::<u32>(table + 0x14)?.min(4096), m.read_val::<usize>(table + 0x18)?, m.read_val::<usize>(host.title_base() + HEAP)?);
        (0..n as usize).filter_map(|i| m.read_val::<u32>(refs + 4 * i).filter(|r| *r != 0)).map(|r| heap + r as usize).find(|r| m.read_val::<u32>(r + RECORD_NAME) == Some(name))
    }
}
/// Now and then on the script thread: the game may have loaded a car's record anew. Lines for the log.
pub fn keep_lists(host: &Host) -> Vec<String> {
    static WANT: std::sync::OnceLock<Result<Vec<Longer>, String>> = std::sync::OnceLock::new();
    static SAID: Mutex<Vec<String>> = Mutex::new(Vec::new());
    // After a failure not again at once: going through all parts takes time.
    static PAUSE: AtomicU32 = AtomicU32::new(0);
    if PAUSE.try_update(Ordering::Relaxed, Ordering::Relaxed, |n| n.checked_sub(1)).is_ok() {
        return Vec::new();
    }
    let mut say = Vec::new();
    match WANT.get_or_init(lists_wanted) {
        Err(e) => say.push(e.clone()),
        Ok(all) => for want in all {
            match lengthen(host, want) {
                Ok(Some(line)) => return vec![line],
                Ok(None) => {}
                Err(e) => {
                    PAUSE.store(20, Ordering::Relaxed);
                    say.push(e);
                }
            }
        },
    }
    // A complaint once only.
    let Ok(mut said) = SAID.lock() else { return Vec::new() };
    say.retain(|l| !said.contains(l));
    said.extend(say.iter().cloned());
    say
}
fn lengthen(host: &Host, want: &Longer) -> Result<Option<String>, String> {
    let Some(record) = family(host, want.family) else { return Ok(None) };
    look(host, want.family, record);
    // The record's lists are {place, number, room}, the parts' one holds places of their records; which of them holds the parts, the fingerprint tells.
    let fields = read(host, record as u64, FAMILY_SIZE).ok_or_else(|| format!("family {:08x}: its record {record:#x} can't be read", want.family))?;
    let lists: Vec<(usize, usize, [u32; 2])> = lists_in(&fields);
    let sizes = [want.stock.0, want.stock.0 + want.parts.len()];
    let mut seen = String::new();
    for &(field, at, [n, room]) in &lists {
        let _ = write!(seen, " {field:#x}:{n}/{room}");
        if !sizes.contains(&(n as usize)) {
            continue;
        }
        let Some(records) = read(host, at as u64, 8 * n as usize) else { continue };
        let mut records: Vec<u64> = records.chunks_exact(8).filter_map(|c| c.try_into().ok().map(u64::from_le_bytes)).collect();
        let Some(have) = records.iter().map(|r| name(host, *r)).collect::<Option<Vec<u32>>>() else {
            // Only looks: which places give no name, and what stands at the first few.
            let bad: Vec<(usize, u64)> = records.iter().enumerate().filter(|(_, r)| name(host, **r).is_none()).map(|(i, r)| (i, *r)).collect();
            let look: Vec<_> = records.iter().take(3).map(|r| read(host, *r, 64).map(|b| b.chunks_exact(4).map(key).collect::<Vec<u32>>())).collect();
            let _ = write!(seen, " (no names behind {} of {n}: {:x?}; first ones {look:x?})", bad.len(), &bad[..bad.len().min(4)]);
            continue;
        };
        match longer(&have, want) {
            Ok(None) => return Ok(None),
            Ok(Some(_)) => records.extend(part_records(host, records[0], &want.parts)?),
            Err(e) => {
                let _ = write!(seen, " ({e}; starts {:x?})", &have[..have.len().min(6)]);
                continue;
            }
        }
        let new: &'static [u64] = Box::leak(records.into_boxed_slice());
        // SAFETY: the list's own three fields, on the script thread. The longer list first, so that the old number still finds what it found; it stays for good.
        unsafe {
            ((record + field) as *mut usize).write_volatile(new.as_ptr() as usize);
            ((record + field + 8) as *mut [u32; 2]).write_volatile([new.len() as u32; 2]);
        }
        return Ok(Some(format!("own parts: family {:08x} at {record:#x}+{field:#x} lists {} parts instead of {n} (room {room})", want.family, new.len())));
    }
    Err(format!("family {:08x}: no stock list of parts at {record:#x}; left as it is; lists:{seen}", want.family))
}
/// PHOENIX_LOOK_FAMILY=NAME (hex): writes this family's record and the wanted one's into the log, once. Only reads.
static LOOKS: Mutex<Vec<String>> = Mutex::new(Vec::new());
pub fn looks() -> Vec<String> {
    LOOKS.lock().map(|mut l| std::mem::take(&mut *l)).unwrap_or_default()
}
fn look(host: &Host, wanted: u32, at: usize) {
    static DONE: AtomicBool = AtomicBool::new(false);
    let Some(other) = std::env::var("PHOENIX_LOOK_FAMILY").ok().and_then(|n| u32::from_str_radix(&n, 16).ok()) else { return };
    let second = family(host, other).unwrap_or(0);
    if DONE.swap(true, Ordering::Relaxed) {
        return;
    }
    let Ok(mut out) = LOOKS.lock() else { return };
    for (f, r) in [(wanted, at), (other, second)] {
        let Some(b) = read(host, r as u64, 0x100) else { continue };
        let words: Vec<u64> = b.chunks_exact(8).filter_map(|c| c.try_into().ok().map(u64::from_le_bytes)).collect();
        out.push(format!("look {f:08x} at {r:#x}: {words:x?}"));
        for (i, w) in words.iter().enumerate().filter(|(_, w)| (0x1_0000_0000..1 << 47).contains(*w)) {
            let Some(b) = read(host, *w, 1200) else { continue };
            let first: Vec<u32> = b.chunks_exact(4).take(300).map(key).collect();
            let names: Vec<String> = b.chunks_exact(8).filter_map(|c| c.try_into().ok().map(u64::from_le_bytes)).map(|p| if p > 0xffff_ffff { name(host, p).map_or("-".into(), |n| format!("{n:x}")) } else { "-".into() }).collect();
            out.push(format!("look {f:08x}+{:#x} -> {first:x?}", 8 * i));
            out.push(format!("look {f:08x}+{:#x} names {}", 8 * i, names.join(" ")));
        }
    }
}
fn name(host: &Host, record: u64) -> Option<u32> {
    read(host, record.checked_add(RECORD_NAME as u64)?, 4).map(|b| key(&b))
}
/// The records of our own parts, out of the table in which a stock part's record stands.
fn part_records(host: &Host, stock: u64, parts: &[u32]) -> Result<Vec<u64>, String> {
    let m = host.memory();
    let word = |at: usize| read(host, at as u64, 8).and_then(|b| b.try_into().ok()).map(u64::from_le_bytes);
    let heap = word(host.title_base() + HEAP).ok_or("no heap of records")?;
    let want = stock.checked_sub(heap).and_then(|r| u32::try_from(r).ok()).ok_or("a part's record outside the heap")?;
    for global in TABLES.step_by(8) {
        // SAFETY: a plain number, read through the host, which checks that the memory is there.
        let Some((n, refs)) = word(host.title_base() + global).filter(|t| *t != 0).and_then(|t| unsafe { m.read_val::<u32>(t as usize + 0x14) }.zip(word(t as usize + 0x18))) else { continue };
        let Some(refs) = (1..200_000).contains(&n).then(|| read(host, refs, 4 * n as usize)).flatten() else { continue };
        let refs: Vec<u32> = refs.chunks_exact(4).map(key).collect();
        if !refs.contains(&want) {
            continue;
        }
        let names: Vec<(u32, u64)> = refs.iter().filter(|r| **r != 0).map(|r| heap + u64::from(*r)).filter_map(|r| Some((name(host, r)?, r))).collect();
        return parts.iter().map(|p| names.iter().find(|(n, _)| n == p).map(|(_, r)| *r).ok_or_else(|| format!("own part {p:08x} isn't in the table of {} parts at +{global:#x}", names.len()))).collect();
    }
    Err("no table holds the stock parts".into())
}
/// Everything in a record that looks like a list: place in the record, place in memory, number and room.
fn lists_in(record: &[u8]) -> Vec<(usize, usize, [u32; 2])> {
    (0..record.len().saturating_sub(15)).step_by(8).filter_map(|i| {
        let at = usize::from_le_bytes(record[i..i + 8].try_into().ok()?);
        let [n, room] = [key(&record[i + 8..i + 12]), key(&record[i + 12..i + 16])];
        ((0x10000..1 << 47).contains(&at) && at % 4 == 0 && (1..4096).contains(&n) && (n..8192).contains(&room)).then_some((i, at, [n, room]))
    }).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn a_line_per_part() {
        let ok = "0a\t0b\t0c\tff00000000000001\t1500\t0d\n";
        assert_eq!(parse(ok).unwrap(), [Own { item: 10, like: 11, part: 12, model: 0xff00_0000_0000_0001, price: 1500, label: 13 }]);
        for bad in ["0a\t0a\t0c\t1\t5\t1", "0a\t0b\t0c\t1\t0\t1", "0a\t0b\t0c\t1\t5", "zz\t0b\t0c\t1\t5\t1", "0a\t0b\t0c\t1\t5\t1\n0a\t0b\t0c\t1\t5\t1"] {
            assert!(parse(bad).is_err(), "{bad:?}");
        }
    }
    #[test]
    fn only_the_stock_list_gets_longer() {
        let stock = [3, 9, 4];
        let line = |p: u32| format!("0a\t3\t{:016x}\t{p:08x}\n", print(stock.iter().copied()));
        let want = parse_lists(&(line(7) + &line(8))).unwrap();
        assert_eq!((want.len(), &want[0].parts), (1, &vec![7, 8]));
        assert_eq!(longer(&stock, &want[0]).unwrap(), Some(vec![3, 9, 4, 7, 8]));
        assert_eq!(longer(&[3, 9, 4, 7, 8], &want[0]).unwrap(), None);
        assert!(longer(&[3, 9, 5], &want[0]).is_err() && longer(&[3, 9, 4, 7], &want[0]).is_err());
        assert!(parse_lists(&(line(7) + &line(7))).is_err() && parse_lists("0a\t3\t1").is_err() && parse_lists("0a\t0\t1\t2").is_err());
    }
    #[test]
    fn lists_of_a_record() {
        let words: [u64; 5] = [7, 0xd_a8a5_1680, 0x2_0000_0002, 0xd_a8a5_1700, 0x8c_0000_008a];
        let bytes: Vec<u8> = words.iter().flat_map(|w| w.to_le_bytes()).collect();
        assert_eq!(lists_in(&bytes), [(8, 0xd_a8a5_1680, [2, 2]), (24, 0xd_a8a5_1700, [138, 140])]);
    }
    #[test]
    fn rows_stay_in_order() {
        let r = |k: u32| k.to_le_bytes();
        assert_eq!(with(&[r(1), r(5), r(9)], vec![r(7), r(2)]).unwrap(), [r(1), r(2), r(5), r(7), r(9)]);
        assert!(with(&[r(1), r(5)], vec![r(5)]).is_none() && with(&[r(5), r(1)], vec![r(7)]).is_none());
        assert_eq!(like(&[r(1), r(5)], 5), Some(r(5)));
    }
}
