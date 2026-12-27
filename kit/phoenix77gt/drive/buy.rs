//! A price for an item the game does not know, and one purchase of it with the game's own requests (vehicle-research E071).
//! PHOENIX_BUY=look|row|buy|owned|keep, for the first pair of PHOENIX_ITEM_AS (item.rs answers the item lookup for it).
//!   look   reads the list of costs and the player's inventory. Changes nothing.
//!   row    puts a longer copy of the list in place, with the donor's costs under our key; the game's own list goes back at the end.
//!          The same for the list of what an item consists of: without a row there the game refuses to sell it (code 1ae73071).
//!          And a row in the table of unlocks (unlock.rs, code b1362542), which goes out again before the save.
//!   buy    row, then the purchase and a save.   owned   only looks for the car, after such a save was loaded.
//!   keep   the same, and saves: to see whether a car the game does not know outlives that.
//! PHOENIX_BUY_PART=place:item (hex) buys a workshop part for the new car, before the save.
//! PHOENIX_PRICE=N names the full price of our row; otherwise it is the donor's.
//! Layouts of the list and the requests: read in PandaMart 7 (Leering, MIT) and checked in the program; the code is our own.
use super::{parts, unlock};
use pengvin_mod::{Host, hooks::Natives};
use std::time::Instant;

const LIST: usize = 0xabb_9aa8;
const ROWS: usize = 0x30;
const COUNT: usize = 0x38;
const STOCK_ROWS: usize = 25_064;
/// The list of items in the same file: what each consists of. Its number of rows and the fingerprint of its keys, from the file (catalog.py).
const ITEMS: usize = 0x18;
const ITEM_COUNT: usize = 0x20;
const STOCK_ITEMS: (usize, u64) = (26_696, 0xc4a4_2655_997a_4364);
/// In a row of it: the key once more, and the record that names the item's places (0x30 bytes, the key first).
const SECOND_KEY: usize = 8;
const RECORD: usize = 0x20;
const CASH: u32 = 0x7c40_7083;
const FULL: u32 = 0xc96f_ec6b;
/// The third way to have a car, the one PandaMart asks for when the game takes the money.
const OTHER: u32 = 0xf845_93a4;
/// Where a request's record is kept: all inventories, the one with a number, the request with a number (PandaMart 7, read for facts).
const INVENTORIES: usize = 0xa92_2bd8;
const FIND_INVENTORY: usize = 0xb4_4d50;
const FIND_REQUEST: usize = 0xc3_8260;
const REFUSED: i32 = 6;

const INVENTORY: u64 = 0x5c09_919c_ec2d_cb5d;
const CHILD: u64 = 0xd4c7_c4bb_3265_b7a0;
const ITEM: u64 = 0x3b54_6f76_68ff_1710;
const FIND: u64 = 0xe7a3_7576_7792_02c1;
const COSTS: u64 = 0x6d2f_bebb_fe02_252c;
const VALID: u64 = 0x77cc_c02e_92a2_ae4e;
const ADD: u64 = 0xfe42_d314_ae5b_fd32;
const MOVE: u64 = 0x6b17_f62d_4aaf_7658;
const ATTACH: u64 = 0x14cf_9c31_6067_69b5;
const SAVE: u64 = 0xc558_fb94_2845_f764;

/// Garage items with the number of places each has, and the names of those places.
const GARAGES: [(u32, usize); 3] = [(0xb614_395b, 1), (0x87d5_5cde, 2), (0xfb90_4456, 3)];
const PROPERTY: u32 = 0xe99f_1e83;

type Row = [u8; 0x28];
type ItemRow = [u8; 0x40];
type Guid = [u32; 4];

const fn joaat(name: &str) -> u32 {
    let (b, mut h, mut i) = (name.as_bytes(), 0u32, 0);
    while i < b.len() {
        h = h.wrapping_add(b[i] as u32);
        h = h.wrapping_add(h << 10);
        h ^= h >> 6;
        i += 1;
    }
    h = h.wrapping_add(h << 3);
    h ^= h >> 11;
    h.wrapping_add(h << 15)
}
fn places(n: usize) -> impl Iterator<Item = u32> {
    [joaat("slotid_vehicle_0"), joaat("slotid_vehicle_1"), joaat("slotid_vehicle_2")].into_iter().take(n)
}

pub fn key(row: &[u8]) -> u32 {
    u32::from_le_bytes([row[0], row[1], row[2], row[3]])
}
pub fn word(b: &[u8], at: usize) -> u64 {
    u64::from_le_bytes(b[at..at + 8].try_into().unwrap_or_default())
}

/// The list with one more row, `own` with the costs of `donor`; None when the list is not what the file says.
fn longer<const N: usize>(old: &[[u8; N]], own: u32, donor: u32) -> Option<Vec<[u8; N]>> {
    if old.len() + 1 > usize::from(u16::MAX) || !old.windows(2).all(|w| key(&w[0]) < key(&w[1])) {
        return None;
    }
    let mut new = old[old.binary_search_by_key(&donor, |r| key(r)).ok()?];
    let at = old.binary_search_by_key(&own, |r| key(r)).err()?;
    new[..4].copy_from_slice(&own.to_le_bytes());
    let mut all = old.to_vec();
    all.insert(at, new);
    Some(all)
}

/// FNV-1a over the keys, to compare the loaded list with the file (tools/pricelist.py).
pub fn print(keys: impl Iterator<Item = u32>) -> u64 {
    keys.flat_map(u32::to_le_bytes).fold(0xcbf2_9ce4_8422_2325, |h, b| (h ^ u64::from(b)).wrapping_mul(0x100_0000_01b3))
}

#[derive(Clone, Copy, Debug, PartialEq)]
struct Thing {
    guid: Guid,
    id: u32,
    parent: Guid,
    slot: u32,
    count: i64,
}
fn thing(o: &[u32; 64]) -> Option<Thing> {
    (o[0] == 0x8000_0000).then(|| Thing {
        guid: [o[0], o[1], o[2], o[3]], id: o[4], parent: [o[5], o[6], o[7], o[8]], slot: o[9], count: i64::from(o[12]) | i64::from(o[13]) << 32,
    })
}

/// Requests are read after the call returns, so what they point to stays for good.
fn cells(n: usize) -> &'static mut [u64] {
    Box::leak(vec![0; n].into_boxed_slice())
}
/// A copy that stays for good, at an address the game can read.
pub fn kept(bytes: &[u8]) -> u64 {
    let c = cells(bytes.len().div_ceil(8));
    for (to, from) in c.iter_mut().zip(bytes.chunks(8)) {
        *to = from.iter().rev().fold(0, |n, b| n << 8 | u64::from(*b));
    }
    c.as_ptr() as u64
}
fn pair(a: u32, b: u32) -> u64 {
    u64::from(a) | u64::from(b) << 32
}
/// A script's array: number twice at +8, size of one at +0x10, the first at +0x28.
fn array(size: usize, data: &[u32]) -> u64 {
    let n = (data.len() * 4 / size) as u32;
    let a = cells(5 + data.len().div_ceil(2));
    (a[1], a[2]) = (pair(n, n), size as u64);
    for (i, w) in data.chunks(2).enumerate() {
        a[5 + i] = pair(w[0], w.get(1).copied().unwrap_or(0));
    }
    a.as_ptr() as u64
}
fn request(kind: u64, words: &[(usize, u32)]) -> &'static mut [u64] {
    let (k, s) = (cells(4), cells(16));
    k[2] = kind;
    s[0] = k.as_ptr() as u64;
    for &(i, w) in words {
        s[i / 2] |= u64::from(w) << (32 * (i % 2));
    }
    s
}
fn guid(at: usize, g: Guid) -> [(usize, u32); 4] {
    std::array::from_fn(|i| (at + i, g[i]))
}
/// One of `item` into `parent` at `slot`, at the cost called `cost`, paid from the stack `payer`.
fn add(item: u32, parent: Guid, slot: u32, cost: u32, payer: Guid) -> u64 {
    let place = array(0x14, &[parent[0], parent[1], parent[2], parent[3], slot]);
    let to = array(0x10, &[0, 0, place as u32, (place >> 32) as u32]);
    let from = array(0x10, &payer);
    let pays = array(0x10, &[CASH, 0, from as u32, (from >> 32) as u32]);
    let s = request(0xf6d4_fcb9_b1a6_f05f, &[(2, 0x05a6_c39d), (5, item), (6, 1), (7, cost)]);
    (s[5], s[7]) = (to, pays);
    s.as_ptr() as u64
}
fn shift(item: Guid, parent: Guid, slot: u32) -> u64 {
    let mut w = vec![(2, 0xdfad_cfb3), (4, 0x74b3_1be3), (13, slot), (14, 1)];
    w.extend(guid(5, item));
    w.extend(guid(9, parent));
    request(0x9d55_8bed_baf4_7087, &w).as_ptr() as u64
}
/// The record a parked car carries: kind of record, place, serial number, "parked", property.
fn attach(item: Guid, slot: u32, property: u32) -> u64 {
    let (kind, data) = (cells(8), cells(14));
    (kind[1], kind[2], kind[3]) = (0x1a1, 0x97d4_e296_cbed_e33a, 0x0972_8d11_0abc);
    data[0] = kind.as_ptr() as u64;
    (data[1], data[2], data[4], data[5], data[6]) = (pair(0, slot), pair(0, item[3] ^ 0x5bd1_e995), pair(0, 0x60), u64::from(property), pair(0, 1));
    let mut w = vec![(2, 0x5fc0_cebb), (4, 0x74b3_1be3)];
    w.extend(guid(5, item));
    let s = request(0x7945_8ebd_7706_446f_u64.wrapping_neg(), &w);
    s[5] = data.as_ptr() as u64;
    s.as_ptr() as u64
}

fn wanted_part() -> Option<(u32, u32)> {
    let text = std::env::var("PHOENIX_BUY_PART").ok()?;
    let (slot, item) = text.split_once(':')?;
    Some((u32::from_str_radix(slot, 16).ok()?, u32::from_str_radix(item, 16).ok()?))
}

struct Bay {
    garage: Guid,
    slot: u32,
    property: u32,
}
struct Seen {
    inventory: u32,
    cash: Vec<Thing>,
    /// Every item in a garage or in the personal storage: cars.
    cars: Vec<Thing>,
    free: Option<Bay>,
    /// A full garage of the player's, and the car that stands there.
    taken: Option<(Bay, Guid)>,
    garages: Vec<String>,
    storage: Option<Guid>,
}

struct Asker<'a>(&'a Natives);
impl Asker<'_> {
    fn one(&self, f: u64, args: &[u64]) -> u64 {
        // SAFETY: the callers pass what the game's scripts pass; buffers are larger than what is written.
        unsafe { self.0.call::<1>(f, args) }.map_or(0, |v| v[0])
    }
    fn thing(&self, f: u64, inventory: u32, of: Guid, more: &[u64]) -> Option<Thing> {
        let (mut g, mut out) = ([0u32; 16], [0u32; 64]);
        g[..4].copy_from_slice(&of);
        let mut args = vec![u64::from(inventory), g.as_mut_ptr() as u64];
        args.extend(more);
        args.push(out.as_mut_ptr() as u64);
        if f == ITEM {
            args.push(0);
        }
        let ok = self.one(f, &args) & 0xff != 0;
        if f == FIND { (ok && out[0] == 0x8000_0000).then(|| Thing { guid: [out[0], out[1], out[2], out[3]], id: 0, parent: [0; 4], slot: 0, count: 0 }) } else { ok.then(|| thing(&out))? }
    }
    fn below(&self, inventory: u32, of: Guid) -> Vec<Thing> {
        (0..1024).map_while(|i| self.thing(CHILD, inventory, of, &[i])).collect()
    }
    fn inventory(&self) -> Option<Seen> {
        // SAFETY: no arguments, a pair as answer.
        let me = unsafe { self.0.call::<2>(super::PLAYER, &[]) }.filter(|p| *p != super::NONE)?;
        let inventory = self.one(INVENTORY, &me) as u32;
        let find = |of: Guid, id: u32, slot: u32| self.thing(FIND, inventory, of, &[u64::from(id), u64::from(slot)]).map(|t| t.guid);
        let top = find([0; 4], 0x48c5_8e62, 0xa121_2100)?;
        let storage = find(top, 0x87c3_67a9, 0x5495_2067).and_then(|m| find(m, 0x9d96_6c16, 0x55a2_1112));
        let mut seen = Seen { inventory, cash: Vec::new(), cars: storage.map(|s| self.below(inventory, s)).unwrap_or_default(), free: None, taken: None, garages: Vec::new(), storage };
        self.walk(inventory, top, 5, &mut seen);
        Some(seen)
    }
    fn walk(&self, inventory: u32, of: Guid, depth: usize, seen: &mut Seen) {
        for t in self.below(inventory, of) {
            if t.id == CASH {
                seen.cash.push(t);
            } else if let Some(&(_, n)) = GARAGES.iter().find(|g| g.0 == t.id) {
                let cars = self.below(inventory, t.guid);
                // A property has a second, equal garage for the scenery; only this holder is the player's.
                let holder = self.thing(ITEM, inventory, t.parent, &[]).filter(|h| h.slot == joaat("slotid_garage_container") && t.slot == joaat("slotid_garage"));
                let home = holder.and_then(|h| self.thing(ITEM, inventory, h.parent, &[])).filter(|p| p.slot == PROPERTY);
                seen.garages.push(format!("{:08x} cars={} of {n} mine={}", t.id, cars.len(), home.is_some()));
                if let Some(p) = home {
                    if let (None, Some(c)) = (&seen.taken, cars.first()) {
                        seen.taken = Some((Bay { garage: t.guid, slot: c.slot, property: p.id }, c.guid));
                    }
                    if seen.free.is_none() && cars.len() < n {
                        seen.free = places(n).find(|s| cars.iter().all(|c| c.slot != *s)).map(|slot| Bay { garage: t.guid, slot, property: p.id });
                    }
                    seen.cars.extend(cars);
                }
            } else if depth > 0 {
                self.walk(inventory, t.guid, depth - 1, seen);
            }
        }
    }
}

/// A list of the game's that a longer copy stands in for: where its two fields are, and what they said.
pub struct Lent {
    rows_at: usize,
    count_at: usize,
    rows: usize,
    count: [u16; 2],
}
impl Lent {
    /// Puts `new` in the place of a list. On the script thread, which searches it.
    pub fn lend<const N: usize>(root: usize, at: (usize, usize), rows: usize, count: [u16; 2], new: Vec<[u8; N]>) -> Self {
        let new: &'static [[u8; N]] = Box::leak(new.into_boxed_slice());
        let n = new.len() as u16;
        let lent = Self { rows_at: root + at.0, count_at: root + at.1, rows, count };
        // SAFETY: the list's own two fields; the longer list first, so that the old number still finds what it found. It stays for good.
        unsafe {
            (lent.rows_at as *mut usize).write_volatile(new.as_ptr() as usize);
            (lent.count_at as *mut [u16; 2]).write_volatile([n, n]);
        }
        lent
    }
}

/// Where a list is, and a copy of it.
pub fn rows<const N: usize>(host: &Host, file: usize, at: (usize, usize)) -> Option<(usize, usize, [u16; 2], Vec<[u8; N]>)> {
    let m = host.memory();
    // SAFETY: plain numbers, read through the host, which checks that the memory is there.
    let (root, rows, count) = unsafe {
        let root = m.read_val::<usize>(host.title_base() + file).filter(|r| *r != 0)?;
        (root, m.read_val::<usize>(root + at.0)?, m.read_val::<[u16; 2]>(root + at.1)?)
    };
    let mut raw = vec![0; usize::from(count[0]) * N];
    m.read(rows, &mut raw).then(|| (root, rows, count, raw.chunks_exact(N).map(|r| r.try_into().unwrap_or([0; N])).collect()))
}
/// The row with costs of its own, in which both prices in cash are `price`. The donor's stay as they are.
pub fn priced(host: &Host, row: &Row, price: u32) -> Option<Row> {
    let m = host.memory();
    let read = |at: u64, n: usize| { let mut b = vec![0; n]; m.read(at as usize, &mut b).then_some(b) };
    let mut costs = read(word(row, 0x18), usize::from(row[0x20]).min(16) * 0x30)?;
    for cost in costs.chunks_exact_mut(0x30).filter(|c| [FULL, OTHER].contains(&key(c))) {
        let mut paid = read(word(cost, 0x10), usize::from(cost[0x18]).min(8) * 8)?;
        paid.chunks_exact_mut(8).find(|p| key(p) == CASH)?[4..].copy_from_slice(&price.to_le_bytes());
        cost[0x10..0x18].copy_from_slice(&kept(&paid).to_le_bytes());
    }
    let mut new = *row;
    new[0x18..0x20].copy_from_slice(&kept(&costs).to_le_bytes());
    Some(new)
}

pub struct Buyer {
    mode: String,
    own: u32,
    donor: u32,
    step: u32,
    next: Option<Instant>,
    lent: Vec<Lent>,
    /// Our row in the table of unlocks, and what stood in the table before.
    unlocked: Option<unlock::Row>,
    marks: unlock::Marks,
    others: Vec<(u32, String)>,
    cash: i64,
    cars: Vec<Guid>,
    bought: Guid,
    bay: Option<Bay>,
    /// Where the car must stand in the end: holder and place.
    goal: (Guid, u32),
    until: u32,
    /// The last request, and its cost key.
    asked: (u32, u32),
    /// The request that is followed from frame to frame: inventory, and what was last seen of it.
    watch: Option<(u32, Option<(i32, u32)>)>,
    refused: Option<u32>,
    waited: u32,
}

impl Buyer {
    pub fn new() -> Option<Self> {
        let mode = std::env::var("PHOENIX_BUY").ok()?;
        let (own, donor) = *super::item::wanted(&std::env::var("PHOENIX_ITEM_AS").ok()?).first()?;
        Some(Self { mode, own, donor, step: 0, next: None, lent: Vec::new(), unlocked: None, marks: Vec::new(), others: Vec::new(), cash: 0, cars: Vec::new(), bought: [0; 4], bay: None, goal: ([0; 4], 0), until: 0, asked: (0, 0), watch: None, refused: None, waited: 0 })
    }

    fn list(host: &Host) -> Option<(usize, usize, [u16; 2], Vec<Row>)> {
        rows(host, LIST, (ROWS, COUNT))
    }
    /// The item list with a row for our key: the donor's places under our name. None when it isn't the file's list.
    fn item_row(host: &Host, own: u32, donor: u32) -> Option<(usize, usize, [u16; 2], Vec<ItemRow>)> {
        let (root, at, count, old) = rows::<0x40>(host, LIST, (ITEMS, ITEM_COUNT))?;
        let stock = || old.iter().map(|r| key(r)).filter(|k| !parts::is_own(*k));
        if (stock().count(), print(stock())) != STOCK_ITEMS {
            return None;
        }
        let mut new = longer(&old, own, donor)?;
        let row = new.iter_mut().find(|r| key(&r[..]) == own)?;
        let mut record = [0; 0x30];
        if key(&row[SECOND_KEY..]) != donor || row[RECORD + 8] != 1 || !host.memory().read(word(row, RECORD) as usize, &mut record) || key(&record) != donor {
            return None;
        }
        record[..4].copy_from_slice(&own.to_le_bytes());
        row[SECOND_KEY..SECOND_KEY + 4].copy_from_slice(&own.to_le_bytes());
        row[RECORD..RECORD + 8].copy_from_slice(&kept(&record).to_le_bytes());
        Some((root, at, count, new))
    }
    /// The costs in a row, as text: name of the cost, then what is paid.
    fn costs(host: &Host, row: &Row) -> String {
        let m = host.memory();
        let read = |at: u64, n: usize| { let mut b = vec![0; n]; m.read(at as usize, &mut b).then_some(b).unwrap_or_default() };
        let n = usize::from(row[0x20]).min(16);
        read(word(row, 0x18), n * 0x30).chunks_exact(0x30).map(|c| {
            let paid = read(word(c, 0x10), usize::from(c[0x18]).min(8) * 8);
            format!("{:08x}:{}", key(c), paid.chunks_exact(8).map(|p| format!("{:08x}={}", key(p), key(&p[4..]))).collect::<Vec<_>>().join("+"))
        }).collect::<Vec<_>>().join(" ")
    }
    /// The full price in cash in the item's row.
    fn full(host: &Host, rows: &[Row], item: u32) -> Option<u32> {
        let text = Self::costs(host, &rows[rows.binary_search_by_key(&item, |r| key(r)).ok()?]);
        text.split(' ').find_map(|c| c.strip_prefix(&format!("{FULL:08x}:{CASH:08x}=")))?.parse().ok()
    }
    /// What the game finds for an item now: the row its own search comes to, and its answer to the number of costs.
    fn price(host: &Host, ask: &Asker, rows: &[Row], item: u32) -> String {
        let costs = rows.binary_search_by_key(&item, |r| key(r)).map_or("none".into(), |i| Self::costs(host, &rows[i]));
        format!("asked={} {costs}", ask.one(COSTS, &[u64::from(item), 0]) as i32)
    }

    /// State and code of a request, as long as the game keeps its record.
    fn ended(host: &Host, inventory: u32, request: u32) -> Option<(i32, u32)> {
        let (m, base) = (host.memory(), host.title_base());
        // SAFETY: the game's two lookups, which only read, on the script thread; the memory is read through the host.
        unsafe {
            type Find = extern "win64" fn(usize, u32) -> usize;
            let find = |f: usize| std::mem::transmute::<usize, Find>(base + f);
            let one = Some(find(FIND_INVENTORY)(m.read_val(base + INVENTORIES).filter(|a: &usize| *a != 0)?, inventory)).filter(|i| *i != 0)?;
            let record = Some(find(FIND_REQUEST)(m.read_val(one + 0x10)?, request)).filter(|r| *r != 0)?;
            Some((m.read_val(record + 0xec)?, m.read_val(record + 0xc)?))
        }
    }

    /// Takes our row out of the table of unlocks, if it is there.
    fn lock_again(&mut self) -> Option<String> {
        self.unlocked.take().map(|r| format!("buy unlock row out: {}", r.take_out()))
    }
    /// What the table of unlocks says now against the first reading, without our key.
    fn others_unlocked(&self, host: &Host) -> Result<Vec<(u32, Option<u8>, Option<u8>)>, String> {
        let now = unlock::marks(host).ok_or("the table of unlocks can't be read")?;
        Ok(unlock::changes(&self.marks, &now).into_iter().filter(|c| c.0 != self.own).collect())
    }
    /// All three lists as they were.
    pub fn back(&mut self) -> Vec<String> {
        let row = self.lock_again();
        row.into_iter().chain(self.lent.drain(..).map(|l| {
            // SAFETY: the two fields written by `lend`, on the script thread; the number first, so that it never goes past the shorter list.
            unsafe {
                (l.count_at as *mut [u16; 2]).write_volatile(l.count);
                (l.rows_at as *mut usize).write_volatile(l.rows);
            }
            format!("buy list back: {} rows at {:#x}", l.count[0], l.rows)
        })).collect()
    }

    /// One step a second, on the script thread with the world loaded. Lines for the log.
    pub fn tick(&mut self, host: &Host, n: &Natives) -> Vec<String> {
        let now = Instant::now();
        let mut say = Vec::new();
        if let Some((inventory, was)) = self.watch {
            let is = Self::ended(host, inventory, self.asked.0);
            if is != was {
                say.push(format!("buy request {:x}: {}", self.asked.0, is.map_or("its record is gone".into(), |(s, c)| format!("state {s} code {c:08x}"))));
                self.watch = Some((inventory, is));
                if let Some((REFUSED, why)) = is {
                    (self.refused, self.watch) = (Some(why), None);
                }
            }
        }
        if self.step == u32::MAX || self.next.is_some_and(|t| now < t) {
            return say;
        }
        self.next = Some(now + std::time::Duration::from_secs(if self.step == 0 { 15 } else { 1 }));
        self.step += 1;
        if let Err(why) = self.go(host, &Asker(n), &mut say) {
            say.push(format!("buy stopped at step {}: {why}", self.step));
            say.extend(self.back());
            self.step = u32::MAX;
        }
        say
    }

    fn go(&mut self, host: &Host, ask: &Asker, say: &mut Vec<String>) -> Result<(), String> {
        let (own, donor) = (self.own, self.donor);
        match self.step {
            1 => {} // the world has just come up
            2 => {
                let (_, _, count, rows) = Self::list(host).ok_or("no list")?;
                let sorted = rows.windows(2).all(|w| key(&w[0]) < key(&w[1]));
                say.push(format!("buy list rows={} second={} sorted={sorted} print={:016x}", count[0], count[1], print(rows.iter().map(|r| key(r)))));
                for item in [own, donor] {
                    say.push(format!("buy before item {item:08x} valid={} {}", ask.one(VALID, &[u64::from(item), 0]) & 0xff, Self::price(host, ask, &rows, item)));
                }
                self.others = rows.iter().step_by(rows.len() / 20 + 1).map(|r| key(r)).map(|k| (k, Self::price(host, ask, &rows, k))).collect();
                self.others.push((donor, Self::price(host, ask, &rows, donor)));
                self.marks = unlock::marks(host).ok_or("the table of unlocks can't be read")?;
                let bits = |b: u8| self.marks.iter().filter(|m| m.1 & b != 0).count();
                say.push(format!("buy unlocks rows={} buyable={} unsaved={} own={:x?} donor={:x?} asked own={:?} donor={:?}", self.marks.len(), bits(unlock::BUYABLE), bits(0x80), unlock::of(&self.marks, own), unlock::of(&self.marks, donor), unlock::buyable(host, own), unlock::buyable(host, donor)));
                let i = ask.inventory().ok_or("no inventory yet")?;
                say.push(format!("buy inventory {:x} storage={} cash={:?} cars={} free={}", i.inventory, i.storage.is_some(), i.cash.iter().map(|c| c.count).collect::<Vec<_>>(), i.cars.len(), i.free.as_ref().map_or("none".into(), |b| format!("{:08x} in {:08x}", b.slot, b.property))));
                say.push(format!("buy garages {:?}", i.garages));
                for c in &i.cars {
                    // What hangs below the car's own row: its workshop parts, as place:item.
                    let parts: Vec<_> = ask.below(i.inventory, c.guid).iter().map(|t| format!("{:08x}:{:08x}", t.slot, t.id)).collect();
                    say.push(format!("buy car {:08x} at {:08x} of {:08x}{} has {}", c.id, c.slot, c.parent[3], if c.id == own { " OURS" } else { "" }, parts.join(" ")));
                }
                if matches!(self.mode.as_str(), "look" | "owned" | "keep") {
                    if self.mode == "keep" {
                        say.push(format!("buy save accepted={}", ask.one(SAVE, &[]) & 0xff));
                    }
                    self.step = u32::MAX;
                    return Ok(());
                }
                if rows.len() != STOCK_ROWS + parts::added() || !sorted {
                    return Err("the list isn't the file's".into());
                }
            }
            3 => {
                let (root, at, count, old) = Self::list(host).ok_or("no list")?;
                let mut new = longer(&old, own, donor).ok_or("no place for the row")?;
                if let Some(price) = std::env::var("PHOENIX_PRICE").ok().and_then(|p| p.parse().ok()) {
                    let ours = new.iter_mut().find(|r| key(&r[..]) == own).ok_or("no row")?;
                    *ours = priced(host, ours, price).ok_or("the donor has no full price in cash")?;
                }
                let (n, m) = (new.len(), Self::item_row(host, own, donor).ok_or("the item list isn't the file's")?);
                self.lent.push(Lent::lend(root, (ROWS, COUNT), at, count, new));
                say.push(format!("buy row added: {} -> {n} rows", count[0]));
                say.push(format!("buy item row added: {} -> {} rows", m.2[0], m.3.len()));
                self.lent.push(Lent::lend(m.0, (ITEMS, ITEM_COUNT), m.1, m.2, m.3));
                let (row, marks) = unlock::Row::add(host, own, donor)?;
                self.unlocked = Some(row);
                say.push(format!("buy unlock row added with the marks {marks:02x}"));
            }
            4 => {
                let (_, _, _, rows) = Self::list(host).ok_or("no list")?;
                say.push(format!("buy after item {own:08x} {}", Self::price(host, ask, &rows, own)));
                let changed: Vec<_> = self.others.iter().filter(|(k, was)| Self::price(host, ask, &rows, *k) != *was).collect();
                say.push(format!("buy others asked={} changed={changed:x?}", self.others.len()));
                if !changed.is_empty() {
                    return Err("another item's price changed".into());
                }
                let other = self.others_unlocked(host)?;
                let now = unlock::marks(host).ok_or("the table of unlocks can't be read")?;
                say.push(format!("buy unlocks rows={} own={:x?} asked own={:?} donor={:?} others changed={other:x?}", now.len(), unlock::of(&now, own), unlock::buyable(host, own), unlock::buyable(host, donor)));
                if !other.is_empty() || unlock::buyable(host, own) != Some(true) {
                    return Err("the table of unlocks isn't as expected".into());
                }
                if self.mode == "row" {
                    say.extend(self.back());
                    let now = unlock::marks(host).ok_or("the table of unlocks can't be read")?;
                    say.push(format!("buy end unlocks rows={} as before={} asked own={:?}", now.len(), now == self.marks, unlock::buyable(host, own)));
                    let (_, _, count, rows) = Self::list(host).ok_or("no list")?;
                    let items = self::rows::<0x40>(host, LIST, (ITEMS, ITEM_COUNT)).ok_or("no item list")?.3;
                    say.push(format!("buy end item list as in the file={}", (items.len(), print(items.iter().map(|r| key(r)))) == STOCK_ITEMS));
                    say.push(format!("buy end item {own:08x} {} rows={} print={:016x}", Self::price(host, ask, &rows, own), count[0], print(rows.iter().map(|r| key(r)))));
                    self.step = u32::MAX;
                }
            }
            5 => {
                let i = ask.inventory().ok_or("no inventory")?;
                let payer = i.cash.iter().max_by_key(|c| c.count).ok_or("no cash")?;
                // The test player is given the money meanwhile (PHOENIX_BAG=7c407083:750000): wait for it up to a minute.
                let price = Self::list(host).and_then(|(_, _, _, rows)| Self::full(host, &rows, own)).ok_or("our row has no price")?;
                if payer.count < i64::from(price) {
                    self.waited += 1;
                    if self.waited > 60 {
                        return Err(format!("{} in cash, the car costs {price}", payer.count));
                    }
                    self.step = 4;
                    return Ok(());
                }
                let storage = i.storage.ok_or("no storage")?;
                let mut room = places(2).filter(|s| i.cars.iter().all(|c| c.parent != storage || c.slot != *s));
                let slot = room.next().ok_or("the storage is full")?;
                let bay = match (i.free, i.taken) {
                    (Some(bay), _) => Some(bay),
                    (None, Some((bay, car))) => {
                        let r = ask.one(MOVE, &[u64::from(i.inventory), shift(car, storage, room.next().ok_or("no room for the car in the garage")?)]) as u32;
                        say.push(format!("buy car in the garage goes to the storage: request {r:x}"));
                        Some(bay)
                    }
                    _ => None, // no garage yet: the car stays in the storage, where the player's other car is
                };
                self.cash = i.cash.iter().map(|c| c.count).sum();
                self.cars = i.cars.iter().map(|c| c.guid).collect();
                say.push(format!("buy cash={} in {} stacks, paying from {}; cars={}; {}", self.cash, i.cash.len(), payer.count, i.cars.len(), bay.as_ref().map_or("no garage, stays in the storage".into(), |b| format!("place {:08x} in {:08x}", b.slot, b.property))));
                self.goal = bay.as_ref().map_or((storage, slot), |b| (b.garage, b.slot));
                self.bay = bay;
                self.until = self.step + 15;
                let cost = if self.asked.1 == 0 { FULL } else { OTHER };
                let r = ask.one(ADD, &[u64::from(i.inventory), add(own, storage, slot, cost, payer.guid)]) as u32;
                (self.asked, self.refused) = ((r, cost), None);
                let is = Self::ended(host, i.inventory, r);
                self.watch = Some((i.inventory, is));
                say.push(format!("buy request {r:x} at once: {is:x?}"));
                say.push(format!("buy add request {r:x} at the cost {cost:08x} into place {slot:08x}"));
                if r == 0 {
                    return Err("the game refused the request".into());
                }
            }
            _ if self.bought == [0; 4] => {
                let i = ask.inventory().ok_or("no inventory")?;
                if let Some(c) = i.cars.iter().find(|c| c.id == own && !self.cars.contains(&c.guid)) {
                    self.bought = c.guid;
                    say.push(format!("buy car is there: {:08x}, cash {}", c.guid[3], i.cash.iter().map(|c| c.count).sum::<i64>()));
                    if let Some(bay) = &self.bay {
                        say.push(format!("buy record request {:x}", ask.one(ATTACH, &[u64::from(i.inventory), attach(c.guid, bay.slot, bay.property)]) as u32));
                    }
                    self.until = self.step + 3;
                } else if let Some(why) = self.refused {
                    say.push(format!("buy refused, code {why:08x}, cash {}", i.cash.iter().map(|c| c.count).sum::<i64>()));
                    if self.asked.1 == OTHER {
                        return Err("the game refused both ways".into());
                    }
                    self.step = 4; // once more, the other way
                } else if self.step > self.until {
                    return Err(format!("no car after 15 s, request {:?}, cash {} before, {} now", Self::ended(host, i.inventory, self.asked.0), self.cash, i.cash.iter().map(|c| c.count).sum::<i64>()));
                }
            }
            _ if self.step < self.until => {}
            _ if self.step == self.until => {
                if let Some(bay) = &self.bay {
                    let i = ask.inventory().ok_or("no inventory")?;
                    say.push(format!("buy move request {:x}", ask.one(MOVE, &[u64::from(i.inventory), shift(self.bought, bay.garage, bay.slot)]) as u32));
                }
            }
            _ if self.step == self.until + 5 => {
                let i = ask.inventory().ok_or("no inventory")?;
                let new: Vec<_> = i.cars.iter().filter(|c| !self.cars.contains(&c.guid)).collect();
                let parked = new.len() == 1 && new[0].id == own && (new[0].parent, new[0].slot) == self.goal;
                let cash: i64 = i.cash.iter().map(|c| c.count).sum();
                say.push(format!("buy done parked={parked} new cars={} paid={} cash={cash}", new.len(), self.cash - cash));
                // PHOENIX_BUY_PART=place:item: a workshop part for the new car, bought the same way, as something below the car's own row.
                if let Some((slot, item)) = wanted_part() {
                    let payer = i.cash.iter().max_by_key(|c| c.count).ok_or("no cash")?;
                    say.push(format!("buy part {item:08x} into {slot:08x}: request {:x}", ask.one(ADD, &[u64::from(i.inventory), add(item, self.bought, slot, FULL, payer.guid)]) as u32));
                }
            }
            _ if self.step == self.until + 10 => {
                let i = ask.inventory().ok_or("no inventory")?;
                let parts: Vec<_> = ask.below(i.inventory, self.bought).iter().map(|t| format!("{:08x}:{:08x}", t.slot, t.id)).collect();
                say.push(format!("buy car has {}, cash={}", parts.join(" "), i.cash.iter().map(|c| c.count).sum::<i64>()));
                // Out before the save, which stores every row of the table.
                say.extend(self.lock_again());
                say.push(format!("buy unlocks before the save: asked own={:?} others changed={:x?}", unlock::buyable(host, own), self.others_unlocked(host)?));
                say.push(format!("buy save accepted={}", ask.one(SAVE, &[]) & 0xff));
            }
            _ if self.step == self.until + 30 => {
                say.extend(self.back());
                self.step = u32::MAX;
            }
            _ => {}
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn row(k: u32, cost: u8) -> Row {
        let mut r = [0; 0x28];
        r[..4].copy_from_slice(&k.to_le_bytes());
        r[0x18] = cost;
        r
    }
    #[test]
    fn the_new_row_stands_in_order_with_the_donors_costs() {
        let old = [row(1, 7), row(5, 8), row(9, 9)];
        assert_eq!(longer(&old, 6, 1).unwrap(), [row(1, 7), row(5, 8), row(6, 7), row(9, 9)]);
        assert!(longer(&old, 5, 1).is_none(), "a key the game knows stays");
        assert!(longer(&old, 6, 2).is_none(), "no donor");
        assert!(longer(&[row(5, 0), row(1, 0)], 6, 1).is_none(), "not in order");
    }
    #[test]
    fn a_lent_list_goes_back() {
        let (old, new) = ([1u8; 0x40], vec![[2u8; 0x40]; 3]);
        let mut root = [0u64; 8];
        (root[3], root[4]) = (old.as_ptr() as u64, 0x7_0001_0001);
        let base = root.as_mut_ptr() as usize;
        let l = Lent::lend(base, (ITEMS, ITEM_COUNT), old.as_ptr() as usize, [1, 1], new);
        // SAFETY: our own array, written by `lend` through its address.
        let now = || unsafe { [3, 4].map(|i| (base as *const u64).add(i).read_volatile()) };
        assert_eq!((now()[1], now()[0] == old.as_ptr() as u64), (0x7_0003_0003, false));
        let mut b = Buyer { mode: String::new(), own: 0, donor: 0, step: 0, next: None, lent: vec![l], unlocked: None, marks: vec![], others: vec![], cash: 0, cars: vec![], bought: [0; 4], bay: None, goal: ([0; 4], 0), until: 0, asked: (0, 0), watch: None, refused: None, waited: 0 };
        assert_eq!(b.back().len(), 1);
        assert_eq!(now(), [old.as_ptr() as u64, 0x7_0001_0001], "what follows the number stays");
        assert!(b.back().is_empty());
    }
    #[test]
    fn a_purchase_names_the_item_its_place_and_who_pays() {
        let at = |p: u64, i: usize| unsafe { *((p as usize + 8 * i) as *const u64) };
        let s = add(0xaa, [1, 2, 3, 4], 0xbb, FULL, [5, 6, 7, 8]);
        assert_eq!((at(s, 1), at(s, 2), at(s, 3)), (0x05a6_c39d, 0xaa_u64 << 32, pair(1, FULL)));
        let place = at(at(s, 5), 6);
        assert_eq!((at(at(s, 5), 1), at(place, 5), at(place, 7) as u32), (pair(1, 1), pair(1, 2), 0xbb));
        let pays = at(s, 7);
        assert_eq!((at(pays, 5), at(at(pays, 6), 5)), (u64::from(CASH), pair(5, 6)));
    }
    #[test]
    fn a_kept_copy_reads_the_same() {
        let b: Vec<u8> = (1..=0x33).collect();
        let at = kept(&b) as *const u8;
        assert_eq!(unsafe { std::slice::from_raw_parts(at, b.len()) }, b);
    }
    #[test]
    fn names_of_the_places() {
        assert_eq!(places(3).take(2).collect::<Vec<_>>(), [0x2255_fa35, 0x1142_580e]);
    }
}
