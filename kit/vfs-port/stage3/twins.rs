//! Records of the same name in two cars' files (vehicle-research E087, the workshop's stripes).
//! An add-on made from a donor carries the donor's 48 (Phoenix: 33) records of designs in its `_vehicleinfostr` file under the
//! donor's names. The game lists every loaded record in one table (+0x85681b0) and doesn't mind two of a name, but when a file is
//! unloaded it takes the entry out BY NAME (+0xed14d0): with two of a name that can be the other car's. What stays then points into the
//! unloaded file, the design has no mask, and the car is painted in one colour.
//! Ours stands in front: with two or more of a name it takes out the entry that belongs to the unloaded record. Otherwise the game's own
//! function runs. PHOENIX_TWINS=0 leaves the game's function alone.
use pengvin_mod::Host;
use std::sync::atomic::{AtomicU32, AtomicUsize, Ordering};

const REMOVE: usize = 0xed_14d0;
const START: [u8; 10] = [0x41, 0x56, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x20];
const TABLE: usize = 0x856_81b0;
/// Entries of the table are 32-bit distances from this place.
const HEAP: usize = 0xab8_3ec0;
/// Fields of the table: number, places, "kept sorted", "to be sorted again", "changed". Of an entry: data, loaded, name. Of a record: name.
const COUNT: usize = 0x14;
const PLACES: usize = 0x18;
const SORTED: usize = 0x20;
const UNSETTLED: usize = 0x21;
const CHANGED: usize = 0x22;
const DATA: usize = 0x10;
const LOADED: usize = 0x19;
const NAME: usize = 0x20;
const RECORD_NAME: usize = 8;
const MOST: usize = 0x4_0000;

static ORIGINAL: AtomicUsize = AtomicUsize::new(0);
static BASE: AtomicUsize = AtomicUsize::new(0);
/// Taken out by us; of those, the times the game would have taken another car's; records that weren't in the table.
static COUNTS: [AtomicU32; 3] = [const { AtomicU32::new(0) }; 3];
static SAID: AtomicU32 = AtomicU32::new(0);

type Remove = unsafe extern "win64" fn(usize);
type Delete = unsafe extern "win64" fn(usize, u32) -> usize;

/// The entry the game's own search takes, as in +0xed14d0.
fn hit(names: impl Fn(usize) -> u32, n: usize, sorted: bool, name: u32) -> Option<usize> {
    if !sorted {
        return (0..n).find(|i| names(*i) == name);
    }
    let (mut low, mut high) = (0i64, n as i64 - 1);
    while low <= high {
        let middle = ((low + high) / 2) as usize;
        match names(middle).cmp(&name) {
            std::cmp::Ordering::Equal => return Some(middle),
            std::cmp::Ordering::Greater => high = middle as i64 - 1,
            std::cmp::Ordering::Less => low = middle as i64 + 1,
        }
    }
    None
}

#[derive(Debug, PartialEq)]
enum Done {
    /// Not our business: the game's function has to run.
    Stock,
    /// Taken out: the entry, and whether the game would have taken another one.
    Out(usize, bool),
    /// Two or more of the name, but none of this record: nothing was changed.
    Unknown,
}

/// # Safety
/// `table` and `heap` are the game's (or a test's) table and the place its entries count from; `record` is the record that goes.
unsafe fn take_out(table: usize, heap: usize, record: usize) -> Done {
    unsafe {
        let name = *((record + RECORD_NAME) as *const u32);
        let n = *((table + COUNT) as *const u32) as usize;
        let places = *((table + PLACES) as *const usize) as *mut u32;
        if name == 0 || places.is_null() || n > MOST {
            return Done::Stock;
        }
        let entry = |i: usize| match *places.add(i) { 0 => 0, d => heap + d as usize };
        let names = |i: usize| match entry(i) { 0 => 0, e => *((e + NAME) as *const u32) };
        let mut same = (0..n).filter(|i| names(*i) == name);
        let (first, second) = (same.next(), same.next());
        if first.is_none() || second.is_none() {
            return Done::Stock;
        }
        let Some(ours) = first.into_iter().chain(second).chain(same).find(|i| *((entry(*i) + DATA) as *const usize) == record) else { return Done::Unknown };
        let sorted = *((table + SORTED) as *const u8) == 1;
        let stock = hit(names, n, sorted && *((table + UNSETTLED) as *const u8) != 1, name);
        let gone = entry(ours);
        // From here on as the game does it after its search.
        std::ptr::copy(places.add(ours + 1), places.add(ours), n - ours - 1);
        *((table + COUNT) as *mut u32) = n as u32 - 1;
        *((table + CHANGED) as *mut u8) = 1;
        *((table + UNSETTLED) as *mut u8) = *((table + SORTED) as *const u8);
        Done::Out(gone, stock != Some(ours))
    }
}

unsafe extern "win64" fn remove(record: usize) {
    let base = BASE.load(Ordering::Acquire);
    // SAFETY: called by the game in place of its own function, on its thread and with its argument; the two places are checked with the build.
    unsafe {
        let (table, heap) = (*((base + TABLE) as *const usize), *((base + HEAP) as *const usize));
        match if table == 0 || record == 0 { Done::Stock } else { take_out(table, heap, record) } {
            Done::Stock => std::mem::transmute::<usize, Remove>(ORIGINAL.load(Ordering::Acquire))(record),
            Done::Out(entry, other) => {
                COUNTS[0].fetch_add(1, Ordering::Relaxed);
                COUNTS[1].fetch_add(u32::from(other), Ordering::Relaxed);
                if *((entry + LOADED) as *const u8) != 0 {
                    let delete: Delete = std::mem::transmute(*(*(entry as *const usize) as *const usize));
                    delete(entry, 1);
                }
            }
            Done::Unknown => { COUNTS[2].fetch_add(1, Ordering::Relaxed); }
        }
    }
}

/// None: switched off.
pub fn install(host: &Host) -> Option<bool> {
    if std::env::var("PHOENIX_TWINS").is_ok_and(|v| v == "0") {
        return None;
    }
    BASE.store(host.title_base(), Ordering::Release);
    // SAFETY: the start of the function is compared by the host; the trampoline is stored before the jump goes live.
    Some(unsafe { host.hooks().install_detour_into(host.title_base() + REMOVE, Some(&START), remove as *const () as usize, &ORIGINAL) })
}

/// A line for the log when more was taken out since the last one.
pub fn news() -> Option<String> {
    let [n, other, unknown] = [0, 1, 2].map(|i| COUNTS[i].load(Ordering::Relaxed));
    (SAID.swap(n + unknown, Ordering::Relaxed) != n + unknown)
        .then(|| format!("design records with a twin: {n} taken out, the game would have taken another car's {other} times, {unknown} not in the table"))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A heap with entries for (name, data) pairs, the table over it, and records of 16 bytes: number i is data i.
    struct World { heap: Vec<u64>, places: Vec<u32>, table: Vec<u64>, records: Vec<u64> }
    fn world(rows: &[(u32, usize)], sorted: [u8; 2]) -> World {
        let mut records = vec![0u64; 2 * 16];
        rows.iter().for_each(|(name, i)| records[2 * i + 1] = u64::from(*name));
        let at = records.as_ptr() as usize;
        let mut heap = vec![0u64; 5 * (rows.len() + 1)];
        for (k, (name, i)) in rows.iter().enumerate() {
            let e = 5 * (k + 1);
            heap[e + 2] = (at + 16 * i) as u64;
            heap[e + 3] = 0x100;
            heap[e + 4] = u64::from(*name);
        }
        let places: Vec<u32> = (1..=rows.len() as u32).map(|k| 40 * k).collect();
        let table = vec![0, 0, (rows.len() as u64) << 32 | rows.len() as u64, places.as_ptr() as u64, u64::from(u16::from_le_bytes(sorted)), 0];
        World { heap, places, table, records }
    }
    impl World {
        fn go(&mut self, record: usize) -> Done {
            unsafe { take_out(self.table.as_mut_ptr() as usize, self.heap.as_ptr() as usize, self.records.as_ptr() as usize + 16 * record) }
        }
        fn left(&self) -> Vec<u32> {
            self.places[..(self.table[2] >> 32) as usize].iter().map(|p| p / 40 - 1).collect()
        }
        fn entry(&self, k: usize) -> usize { self.heap.as_ptr() as usize + 40 * (k + 1) }
    }

    #[test]
    fn a_single_name_is_left_to_the_game() {
        let mut w = world(&[(3, 0), (5, 1), (9, 2)], [1, 0]);
        assert_eq!(w.go(1), Done::Stock);
        assert_eq!(w.left(), [0, 1, 2]);
        w.records[2 * 7 + 1] = 77;
        assert_eq!(w.go(7), Done::Stock);
    }
    #[test]
    fn of_two_the_right_one_goes() {
        // Three entries: the search hits number 1 first. Record 0 belongs to entry 1, record 1 to entry 2.
        for (record, entry, other) in [(0, 1, false), (1, 2, true)] {
            let mut w = world(&[(3, 5), (5, 0), (5, 1)], [1, 0]);
            assert_eq!(w.go(record), Done::Out(w.entry(entry), other));
            assert_eq!(w.left(), [vec![0, 2], vec![0, 1]][record]);
            assert_eq!(w.table[4] & 0xff_ffff, 0x01_0101);
        }
    }
    #[test]
    fn an_unsorted_table_and_three_of_a_name() {
        let mut w = world(&[(5, 0), (3, 1), (5, 2), (5, 3)], [1, 1]);
        assert_eq!(w.go(3), Done::Out(w.entry(3), true));
        assert_eq!(w.left(), [0, 1, 2]);
        assert_eq!(w.go(0), Done::Out(w.entry(0), false));
        assert_eq!(w.left(), [1, 2]);
        assert_eq!(w.go(2), Done::Stock);
    }
    #[test]
    fn a_record_that_is_not_in_the_table_changes_nothing() {
        let mut w = world(&[(5, 0), (5, 1)], [1, 0]);
        w.records[2 * 9 + 1] = 5;
        assert_eq!(w.go(9), Done::Unknown);
        assert_eq!(w.left(), [0, 1]);
    }
}
