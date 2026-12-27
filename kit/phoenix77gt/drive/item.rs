//! Shop items the game does not know, answered at its item lookup (+0xb1ed80: item table, 32-bit key -> record or null).
//! PHOENIX_ITEM_AS=key=donor,... makes an unknown key a copy of a known item's record under its own name. No archive is
//! touched and the game's own table stays as it is. The idea and the record's layout are from VISE (native_items.cpp).
use pengvin_mod::Host;
use std::sync::atomic::{AtomicU32, AtomicU64, AtomicUsize, Ordering};
use std::sync::{Mutex, OnceLock};

const LOOKUP: usize = 0xb1_ed80;
const START: [u8; 8] = [0x56, 0x57, 0x48, 0x83, 0xec, 0x28, 0x89, 0xd6];
/// A row of the table: key, then the record the lookup answers with, whose +8 is the key again.
const ROW: usize = 0x68;
/// Cells of a row: the model of a workshop part, and the part's key.
const MODEL: usize = 5;
const PART: usize = 6;

struct Item {
    key: u32,
    donor: u32,
    /// Workshop parts: the part this item fits, and its model.
    fits: Option<(u32, u64)>,
    /// Our row, in u64 cells: written once under the lock, before `ready` says so.
    row: [AtomicU64; ROW / 8],
    from: AtomicU64,
    lock: Mutex<()>,
    asked: AtomicU32,
    said: AtomicU32,
}

static ITEMS: OnceLock<Vec<Item>> = OnceLock::new();
static ORIGINAL: AtomicUsize = AtomicUsize::new(0);

type Lookup = unsafe extern "win64" fn(usize, u32) -> usize;

unsafe extern "win64" fn lookup(table: usize, key: u32) -> usize {
    // SAFETY: the trampoline of the function this one stands in for, with the same arguments.
    let original: Lookup = unsafe { std::mem::transmute(ORIGINAL.load(Ordering::Acquire)) };
    let found = unsafe { original(table, key) };
    if found != 0 {
        return found;
    }
    let Some(item) = ITEMS.get().and_then(|l| l.iter().find(|i| i.key == key)) else { return 0 };
    // SAFETY: as above. The donor's row starts 8 bytes before its record.
    let donor = unsafe { original(table, item.donor) };
    if donor == 0 {
        return 0;
    }
    item.asked.fetch_add(1, Ordering::Relaxed);
    if item.from.load(Ordering::Acquire) != donor as u64 {
        let _guard = item.lock.lock();
        for (i, cell) in item.row.iter().enumerate() {
            cell.store(unsafe { *((donor - 8 + 8 * i) as *const u64) }, Ordering::Relaxed);
        }
        let named = |at: usize| {
            let old = item.row[at].load(Ordering::Relaxed);
            item.row[at].store(old & !0xffff_ffff | u64::from(key), Ordering::Relaxed);
        };
        named(0);
        named(2);
        if let Some((part, model)) = item.fits {
            item.row[MODEL].store(model, Ordering::Relaxed);
            item.row[PART].store(u64::from(part), Ordering::Relaxed);
        }
        item.from.store(donor as u64, Ordering::Release);
    }
    item.row[1].as_ptr() as usize
}

pub fn wanted(text: &str) -> Vec<(u32, u32)> {
    let hex = |s: &str| u32::from_str_radix(s.trim_start_matches("0x"), 16).ok();
    text.split(',').filter_map(|p| p.split_once('=')).filter_map(|(k, v)| Some((hex(k)?, hex(v)?))).filter(|(k, v)| k != v && *k != 0).collect()
}

/// Puts our function in front of the lookup, if any item is asked for. None: nothing to do.
pub fn start(host: &Host) -> Option<Result<usize, String>> {
    let mut list: Vec<_> = wanted(&std::env::var("PHOENIX_ITEM_AS").unwrap_or_default()).into_iter().map(|(k, d)| (k, d, None)).collect();
    list.extend(super::parts::wanted().unwrap_or_default().into_iter().map(|o| (o.item, o.like, Some((o.part, o.model)))));
    if list.is_empty() || ORIGINAL.load(Ordering::Acquire) != 0 {
        return None;
    }
    let n = list.len();
    let _ = ITEMS.set(list.into_iter().map(|(key, donor, fits)| Item {
        key, donor, fits, row: [const { AtomicU64::new(0) }; ROW / 8], from: AtomicU64::new(0), lock: Mutex::new(()), asked: AtomicU32::new(0), said: AtomicU32::new(0),
    }).collect());
    // SAFETY: the start of the function is compared by the host; the trampoline is stored before the jump goes live.
    let ok = unsafe { host.hooks().install_detour_into(host.title_base() + LOOKUP, Some(&START), lookup as *const () as usize, &ORIGINAL) };
    Some(if ok { Ok(n) } else { Err("the item lookup is not 1.0.2.1's".into()) })
}

/// A line for the log whenever one of our keys was asked for again, at doubling counts.
pub fn news() -> Vec<String> {
    let Some(items) = ITEMS.get() else { return Vec::new() };
    items.iter().filter_map(|i| {
        let (n, said) = (i.asked.load(Ordering::Relaxed), i.said.load(Ordering::Relaxed));
        (n > said * 2).then(|| {
            i.said.store(n, Ordering::Relaxed);
            format!("own item {:08x} as {:08x}: asked for {n} times", i.key, i.donor)
        })
    }).collect()
}

#[cfg(test)]
mod tests {
    #[test]
    fn a_key_never_stands_for_itself() {
        assert_eq!(super::wanted("a8b2c974=fc4e8c1a,1=1,0=2,zz=1"), [(0xa8b2_c974, 0xfc4e_8c1a)]);
    }
}
