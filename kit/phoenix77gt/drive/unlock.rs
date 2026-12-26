//! One more row in the game's table of unlocks, for an item it does not know (vehicle-research E071, third list).
//! The purchase asks this table for mark 8, "may be bought"; a key without a row is refused with code b1362542.
//! The table: capacity (a power of two), number of rows, rows of 16 bytes (key, address of a record whose first byte holds
//! the marks), a lock at +0x28. A key stands at `key & (capacity - 1)` or in the next free place after it.
//! The row is added by the game's own function. The marks are written without its messages to the rest of the game, so that
//! nothing is counted as newly unlocked. Loading a save skips keys without a row, writing one stores every row: take it out first.
use pengvin_mod::Host;

const TABLE: usize = 0xa92_2f90;
const LOCK: usize = 0x28;
/// The game's functions, and how each starts in build 1.0.2.1.
const ADD: (usize, u64) = (0x2b2_4f80, 0x5756_5441_5641_5741);
const ENTER: (usize, u64) = (0x4b40, 0x5355_5756_5641_5741);
const LEAVE: (usize, u64) = (0x4d9_dab0, 0x2a75_1049_ff01_8b48);
/// Does an item have a mark: table, key, mark -> bool.
const HAS: (usize, u64) = (0x61_32b0, 0x0479_8320_ec83_4853);
pub const BUYABLE: u8 = 8;

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq)]
struct Slot {
    key: u32,
    _pad: u32,
    record: usize,
}

/// Takes `key` out and closes the gap, so that every other key is still found from its own place on.
fn remove(slots: &mut [Slot], key: u32) -> bool {
    let Some(last) = slots.len().checked_sub(1) else { return false };
    let next = |i: usize| (i + 1) & last;
    let mut gap = key as usize & last;
    let mut seen = 0;
    while slots[gap].key != key {
        if slots[gap].key == 0 || seen == last {
            return false;
        }
        (gap, seen) = (next(gap), seen + 1);
    }
    let mut at = next(gap);
    while slots[at].key != 0 && at != gap {
        let home = slots[at].key as usize & last;
        // How far each is from home, counted around the end: it may move only if the gap isn't before its home.
        if at.wrapping_sub(home) & last >= at.wrapping_sub(gap) & last {
            slots[gap] = slots[at];
            gap = at;
        }
        at = next(at);
    }
    slots[gap] = Slot::default();
    true
}

/// Every key with its marks, in order.
pub type Marks = Vec<(u32, u8)>;

pub fn marks(host: &Host) -> Option<Marks> {
    let m = host.memory();
    // SAFETY: plain numbers, read through the host, which checks that the memory is there.
    let (rows, size, count) = unsafe {
        let table = m.read_val::<usize>(host.title_base() + TABLE).filter(|t| *t != 0)?;
        (m.read_val::<usize>(table + 8)?, m.read_val::<u32>(table)?, m.read_val::<u32>(table + 4)?)
    };
    if !size.is_power_of_two() || size > 1 << 20 || count >= size {
        return None;
    }
    let mut raw = vec![0; size as usize * 16];
    if !m.read(rows, &mut raw) {
        return None;
    }
    let mut all = Vec::with_capacity(count as usize);
    for r in raw.chunks_exact(16).filter(|r| r[..4] != [0; 4]) {
        // SAFETY: as above.
        let marks = unsafe { m.read_val::<u8>(super::buy::word(r, 8) as usize) }?;
        all.push((super::buy::key(r), marks));
    }
    all.sort_unstable();
    (all.len() == count as usize).then_some(all)
}
pub fn of(marks: &Marks, key: u32) -> Option<u8> {
    marks.binary_search_by_key(&key, |m| m.0).ok().map(|i| marks[i].1)
}
/// What differs between two readings: key, marks before, marks after.
pub fn changes(a: &Marks, b: &Marks) -> Vec<(u32, Option<u8>, Option<u8>)> {
    let gone = a.iter().filter(|(k, m)| of(b, *k) != Some(*m)).map(|(k, m)| (*k, Some(*m), of(b, *k)));
    gone.chain(b.iter().filter(|(k, _)| of(a, *k).is_none()).map(|(k, m)| (*k, None, Some(*m)))).collect()
}

/// Our row while it is in the table.
pub struct Row {
    base: usize,
    key: u32,
}

/// The game's function at `f`, if it starts as in this build.
fn there(host: &Host, f: (usize, u64)) -> Option<usize> {
    // SAFETY: a number, read through the host.
    (unsafe { host.memory().read_val::<u64>(host.title_base() + f.0) } == Some(f.1)).then_some(host.title_base() + f.0)
}

/// The game's own answer to "may this item be bought?".
pub fn buyable(host: &Host, key: u32) -> Option<bool> {
    let f = there(host, HAS)?;
    // SAFETY: a lookup that only reads and takes the table's lock itself, on the script thread.
    unsafe {
        let table = host.memory().read_val::<usize>(host.title_base() + TABLE).filter(|t| *t != 0)?;
        Some(std::mem::transmute::<usize, extern "win64" fn(usize, u32, u8) -> u8>(f)(table, key, BUYABLE) != 0)
    }
}

impl Row {
    /// Puts `own` into the table with the marks of `donor`. On the script thread.
    pub fn add(host: &Host, own: u32, donor: u32) -> Result<(Self, u8), String> {
        for f in [ADD, ENTER, LEAVE, HAS] {
            there(host, f).ok_or_else(|| format!("the function at {:#x} isn't this build's", f.0))?;
        }
        let all = marks(host).ok_or("the table of unlocks can't be read")?;
        let marks = of(&all, donor).ok_or("the donor has no row")?;
        if own == 0 || of(&all, own).is_some() {
            return Err("our key has a row already".into());
        }
        let row = Self { base: host.title_base(), key: own };
        // SAFETY: the game's own function with the arguments it uses itself, under the table's lock; it answers with the new
        // record of one byte or nothing.
        let done = unsafe {
            row.locked(|table| {
                let add = std::mem::transmute::<usize, extern "win64" fn(usize, u32) -> *mut u8>(row.base + ADD.0);
                let record = add(table, own);
                if !record.is_null() {
                    record.write_volatile(marks);
                }
                !record.is_null()
            })
        };
        if done { Ok((row, marks)) } else { Err("the game has no room for another row".into()) }
    }
    /// SAFETY: only for a build whose functions were compared, on the script thread. `f` gets the table's address.
    unsafe fn locked(&self, f: impl FnOnce(usize) -> bool) -> bool {
        unsafe {
            let table = ((self.base + TABLE) as *const usize).read_volatile();
            if table == 0 {
                return false;
            }
            let door = |at: usize| std::mem::transmute::<usize, extern "win64" fn(usize)>(self.base + at)(table + LOCK);
            door(ENTER.0);
            let done = f(table);
            door(LEAVE.0);
            done
        }
    }
    /// Takes the row out again; false when it wasn't there any more.
    // shortcut: the row's record, one byte of the game's pool, stays taken until the game closes. Its free list has no function
    // to call, only inlined code. Give it back if rows are ever added more than once per start.
    pub fn take_out(self) -> bool {
        // SAFETY: the table's own three fields and rows, under its lock; `add` compared the functions.
        unsafe {
            self.locked(|table| {
                let (size, count) = (*(table as *const u32), (table + 4) as *mut u32);
                let rows = *((table + 8) as *const *mut Slot);
                if rows.is_null() || !size.is_power_of_two() {
                    return false;
                }
                let found = remove(std::slice::from_raw_parts_mut(rows, size as usize), self.key);
                if found {
                    count.write_volatile(count.read_volatile() - 1);
                }
                found
            })
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// The game's way to add: the first free place from home on.
    fn put(slots: &mut [Slot], key: u32) {
        let last = slots.len() - 1;
        let mut i = key as usize & last;
        while slots[i].key != 0 {
            i = (i + 1) & last;
        }
        slots[i] = Slot { key, _pad: 0, record: key as usize * 10 };
    }
    fn find(slots: &[Slot], key: u32) -> Option<usize> {
        let last = slots.len() - 1;
        let mut i = key as usize & last;
        while slots[i].key != 0 {
            if slots[i].key == key {
                return Some(slots[i].record);
            }
            i = (i + 1) & last;
        }
        None
    }
    #[test]
    fn the_last_row_added_goes_without_a_trace() {
        let mut t = [Slot::default(); 16];
        [3, 19, 35, 4, 15, 31].into_iter().for_each(|k| put(&mut t, k));
        let before = t;
        put(&mut t, 47); // home 15: goes around the end
        assert!(remove(&mut t, 47));
        assert_eq!(t, before);
        assert!(!remove(&mut t, 47), "it is gone");
    }
    #[test]
    fn every_other_key_is_still_found() {
        // Many tables of all fillings the game allows (3/4), each key taken out once.
        let mut n = 1u32;
        for round in 0..400 {
            let mut keys = Vec::new();
            while keys.len() < 1 + round % 24 {
                n = n.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
                let k = (n >> 12) % 400 + 1;
                if !keys.contains(&k) {
                    keys.push(k);
                }
            }
            let mut full = [Slot::default(); 32];
            keys.iter().for_each(|k| put(&mut full, *k));
            for out in &keys {
                let mut t = full;
                assert!(remove(&mut t, *out));
                assert_eq!(find(&t, *out), None);
                assert_eq!(t.iter().filter(|s| s.key != 0).count(), keys.len() - 1);
                for k in keys.iter().filter(|k| *k != out) {
                    assert_eq!(find(&t, *k), Some(*k as usize * 10), "{k} lost with {out}");
                }
            }
        }
    }
    #[test]
    fn a_missing_key_and_a_full_table_end() {
        let mut t: Vec<Slot> = (1..=8).map(|key| Slot { key, _pad: 0, record: 0 }).collect();
        assert!(!remove(&mut t, 99));
        assert!(!remove(&mut [], 1));
    }
    #[test]
    fn changes_name_new_gone_and_other_marks() {
        let (a, b) = (vec![(1, 8), (2, 8), (3, 0)], vec![(1, 8), (3, 2), (4, 6)]);
        assert_eq!(changes(&a, &b), [(2, Some(8), None), (3, Some(0), Some(2)), (4, None, Some(6))]);
        assert!(changes(&a, &a).is_empty());
    }
}
