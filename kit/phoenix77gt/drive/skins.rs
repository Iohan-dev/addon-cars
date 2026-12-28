//! What stripes of the workshop are made of, only read (vehicle-research E087). PHOENIX_LOOK_SKINS=1 writes into the log, at every change:
//! how many records of a kind the game knows, and for each name that more than one of them carries, which are loaded and
//! which one the game's own search takes (+0x49890: halving; a record that isn't loaded counts as none).
use super::buy::{key, word};
use pengvin_mod::Host;
use std::collections::BTreeMap;
use std::sync::Mutex;
use std::sync::atomic::{AtomicU32, Ordering};

/// Two tables: of the records with the masks, and of a second kind the game asks when the first has none.
const TABLES: [usize; 2] = [0x856_81b0, 0x856_81a8];
const HEAP: usize = 0xab8_3ec0;

/// The entry the game's search takes for a name in a sorted table.
fn found(names: &[u32], wanted: u32) -> Option<usize> {
    let (mut low, mut high) = (0, names.len().checked_sub(1)?);
    while low <= high {
        let middle = (low + high) / 2;
        match names[middle].cmp(&wanted) {
            std::cmp::Ordering::Equal => return Some(middle),
            std::cmp::Ordering::Greater => high = middle.checked_sub(1)?,
            std::cmp::Ordering::Less => low = middle + 1,
        }
    }
    None
}
fn read(host: &Host, at: u64, n: usize) -> Option<Vec<u8>> {
    let mut b = vec![0; n];
    (at >= 0x10000 && host.memory().read(at as usize, &mut b)).then_some(b)
}
fn table(host: &Host, at: usize) -> Option<String> {
    let base = host.title_base() as u64;
    let heap = word(&read(host, base + HEAP as u64, 8)?, 0);
    let header = read(host, word(&read(host, base + at as u64, 8)?, 0), 0x28)?;
    let n = (key(&header[0x14..]) as usize).min(0x4_0000);
    let places: Vec<u32> = read(host, word(&header, 0x18), 4 * n)?.chunks_exact(4).map(key).collect();
    let records: Vec<_> = places.iter().map(|p| read(host, if *p == 0 { 0 } else { heap + u64::from(*p) }, 0x28)).collect();
    let names: Vec<u32> = records.iter().map(|r| r.as_ref().map_or(0, |r| key(&r[0x20..]))).collect();
    let mut groups: BTreeMap<u32, Vec<usize>> = BTreeMap::new();
    names.iter().enumerate().filter(|(_, n)| **n != 0).for_each(|(i, n)| groups.entry(*n).or_default().push(i));
    let loaded = |i: usize| records[i].as_ref().is_some_and(|r| r[0x19] != 0);
    let sorted = names.is_sorted();
    let mut out = format!("table {at:#x}: {n} records, {} loaded, sorted={} settled={} really sorted={sorted}, {} names with more than one:", (0..n).filter(|i| loaded(*i)).count(), header[0x20], header[0x21], groups.values().filter(|g| g.len() > 1).count());
    for (name, group) in groups.iter().filter(|(_, g)| g.len() > 1) {
        let took = if header[0x20] == 1 && header[0x21] != 1 { found(&names, *name) } else { group.first().copied() };
        let masks = group.iter().find(|i| loaded(**i)).and_then(|i| read(host, word(records[*i].as_ref()?, 0x10), 0x28)).map(|b| [0x10, 0x18, 0x20].map(|o| word(&b, o)));
        out += &format!(" {name:08x}={}->{}", group.iter().map(|i| format!("{i}{}", if loaded(*i) { "+" } else { "-" })).collect::<Vec<_>>().join(","), took.map_or("none".into(), |i| format!("{i}{}", if loaded(i) { "+" } else { "- MISSING" })));
        if let Some([a, b, c]) = masks { out += &format!("({a:x} {b:x} {c:x})"); }
    }
    Some(out)
}
/// The Vitello's 48 records; the Furai's and the i8's files carry them under the same names.
const NAMES: [u32; 48] = [
0x0ff0_c222, 0x1773_018b, 0x21a9_bbbd, 0x365e_7ad2, 0x3bc9_9f08, 0x4405_0425, 0x47f3_dd1d, 0x4a39_d285,
    0x50b3_4501, 0x5425_c613, 0x54c9_c73b, 0x5a3c_12ee, 0x603b_0b9e, 0x61fd_d1a8, 0x6298_347a, 0x6e04_14e9,
    0x6ec8_73ee, 0x7057_135d, 0x745c_f1dc, 0x749c_7919, 0x7694_de07, 0x7c9e_ce38, 0x8f92_07f6, 0x9791_91c3,
    0x9811_866b, 0xb151_9fd2, 0xbdbb_ad3f, 0xbf24_2a52, 0xbfd0_d329, 0xc60b_b304, 0xc8cd_743e, 0xca54_4d4f,
    0xca8e_711e, 0xcff5_cc6a, 0xd68d_0ff9, 0xd9ce_2e3a, 0xde13_382a, 0xde2f_a3cd, 0xe05e_2593, 0xe487_4bdf,
    0xe4b5_f202, 0xe5e5_5d99, 0xe80b_79a2, 0xe80c_9288, 0xed9f_d64a, 0xf435_2e84, 0xf666_c939, 0xfe4e_0892,
];
/// Which of the 48 the game knows just now: name, loaded, and where the record lies, one letter for each file (a gap of 1 MB starts a new one).
fn known(host: &Host) -> Option<String> {
    let base = host.title_base() as u64;
    let heap = word(&read(host, base + HEAP as u64, 8)?, 0);
    let header = read(host, word(&read(host, base + TABLES[0] as u64, 8)?, 0), 0x28)?;
    let n = (key(&header[0x14..]) as usize).min(0x4_0000);
    let mut here = BTreeMap::new();
    for p in read(host, word(&header, 0x18), 4 * n)?.chunks_exact(4).map(key).filter(|p| *p != 0) {
        if let Some(r) = read(host, heap + u64::from(p), 0x28) {
            here.insert(key(&r[0x20..]), (word(&r, 0x10), r[0x19]));
        }
    }
    let mut files: Vec<u64> = Vec::new();
    let mut out = String::new();
    for name in NAMES {
        match here.get(&name) {
            None => out += &format!(" {name:08x}=NONE"),
            Some((data, loaded)) => {
                let page = data >> 18;
                let i = files.iter().position(|f| f.abs_diff(page) < 2).unwrap_or_else(|| { files.push(page); files.len() - 1 });
                out += &format!(" {name:08x}={i}{}", if *loaded != 0 { "" } else { "-" });
            }
        }
    }
    let missing = NAMES.iter().filter(|n| !here.contains_key(n)).count();
    Some(format!("48: {missing} missing, files {files:x?};{out}"))
}
pub fn look(host: &Host) -> Vec<String> {
    static LAST: Mutex<[String; 3]> = Mutex::new([String::new(), String::new(), String::new()]);
    static TURN: AtomicU32 = AtomicU32::new(0);
    if std::env::var_os("PHOENIX_LOOK_SKINS").is_none() || TURN.fetch_add(1, Ordering::Relaxed) % 2 != 0 {
        return Vec::new();
    }
    let Ok(mut last) = LAST.lock() else { return Vec::new() };
    let ms = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_millis());
    [table(host, TABLES[0]), table(host, TABLES[1]), known(host)].into_iter().zip(last.iter_mut()).filter_map(|(now, last)| {
        let now = now?;
        (*last != now).then(|| { last.clone_from(&now); format!("skins ms={ms} {now}") })
    }).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn search_takes_any_of_the_equal_names() {
        assert_eq!(found(&[1, 5, 5, 5, 9], 5), Some(2));
        assert_eq!(found(&[5, 5, 5, 6, 7, 8, 9], 5), Some(1));
        assert_eq!(found(&[1, 2, 3], 5), None);
        assert_eq!(found(&[6, 7], 5), None);
        assert_eq!(found(&[], 5), None);
    }
}
