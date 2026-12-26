//! A stash bag for the test player, and what they carry (vehicle-research E074). PHOENIX_BAG=8c703474[:COUNT][,ITEM...] (item keys in hex);
//! PHOENIX_BAG=prop[:MODEL[:MARKS]] instead puts a bag (64-bit model key, the duffel bag if empty) in front of the player and has them carry it, with these marks (calls and names: Kerosene, facts only).
//! The title's own script call for giving an item is used, with its default place; no price and no list is changed.
//! The call wants a type number of the script program it runs in; how that is looked up is known from PengVIn's own vehicle spawning
//! (route/downtown.rs), the item block from Kerosene (facts only).
use pengvin_mod::{Host, hooks::Natives};
use std::sync::Mutex;
use std::time::{Duration, Instant};

const GIVE: u64 = 0xf6b9_0b9a_3b4f_8493;
const TASK: u64 = 0xb160_382e_3f59_ff92;
const OBJECT_TASK: u64 = 0x5a67_ca80_1eb4_3ec7;
const CREATE: u64 = 0xb5d9_3148_0f97_5ee7;
const CLOSEST: u64 = 0xb6c9_bc96_1ebc_05dd;
const ASK_WAY: u64 = 0xb91e_61d3_008b_a4fc;
const HAS_WAY: u64 = 0x7b58_33a6_470a_d5c0;
const CARRY: u64 = 0x0ca3_380a_0f4b_08a6;
/// prop_am_con_bag_player_duffle_01a, the way it is carried and the place on the body.
const DUFFEL: u64 = 0xcc8b_2ec5_037e_818d;
const WAY: u64 = 0xf381_087c;
const PLACE: u64 = 0x831e_3be5;
/// Marks of a carried thing, one bit each (+0x3c30ac0 asks, +0x2083540 sets), its item and its kind.
const HAS_MARK: u64 = 0x87a9_219d_7f7f_889b;
const SET_MARK: u64 = 0x30b8_eea2_e700_ceef;
const ITEM_OF: u64 = 0x5ebd_4f93_250c_d485;
const KIND_OF: u64 = 0xb40d_f581_2d83_d419;
const CARRYING: u64 = 0x77eb_5c94_08e6_9d2f;
const FIRST: u64 = 0xb0d3_d669_27f9_32d5;
const MODEL_OF: u64 = super::MODEL;
const DEFAULT: u64 = 0xe4df_46d5;
/// One type record of a script program, and where its name stands.
const TYPE: usize = 136;

struct Giving {
    left: Vec<(u32, u32)>,
    since: Option<Instant>,
    next: Option<Instant>,
    last: String,
    asked: usize,
    /// The duffel bag: 0 not wanted, 1 to be made, 2 made.
    prop: u8,
}
static GIVING: Mutex<Option<Giving>> = Mutex::new(None);

fn items(names: &str) -> Vec<(u32, u32)> {
    let one = |text: &str| {
        let (item, count) = text.trim().split_once(':').unwrap_or((text.trim(), "1"));
        Some((u32::from_str_radix(item, 16).ok()?, count.parse().ok()?))
    };
    names.split(',').filter_map(one).collect()
}

/// The number of the task type in the program that runs now.
fn task_type(host: &Host, n: &Natives, task: u64) -> Option<u64> {
    let m = host.memory();
    // SAFETY: plain numbers, read through the host, which checks that the memory is there.
    let word = |at: usize| unsafe { m.read_val::<usize>(at) }.filter(|p| *p != 0);
    let half = |at: usize| unsafe { m.read_val::<u32>(at) };
    let program = word(word(n.script_thread().checked_add(0x48)?)? + 8)?;
    let (table, count) = (word(program + 0x148)?, half(program + 0x144)?);
    (0..count.min(64) as usize).find_map(|i| {
        let entry = table + i * 24;
        let (records, first, end) = (word(word(entry)? + 0x30)?, half(entry + 16)?, half(entry + 20)?);
        (first..end).step_by(1024).find_map(|at| {
            let mut b = vec![0; TYPE * (end - at).min(1024) as usize];
            m.read(records + (at - first) as usize * TYPE, &mut b).then_some(())?;
            b.chunks_exact(TYPE).position(|r| r[0x10..0x18] == task.to_le_bytes()).map(|k| u64::from(at) + k as u64)
        })
    })
}

/// On the script tick with a player: gives one item every 5 s from 20 s on, and says when what they carry changes.
pub fn tick(host: &Host, n: &Natives, ped: [u64; 2]) -> Option<String> {
    let mut all = GIVING.lock().ok()?;
    let g = match &mut *all {
        Some(g) => g,
        none => none.insert(Giving { left: items(&std::env::var("PHOENIX_BAG").unwrap_or_default()), since: None, next: None, last: String::new(), asked: 0, prop: u8::from(std::env::var("PHOENIX_BAG").is_ok_and(|v| v.starts_with("prop"))) }),
    };
    let now = Instant::now();
    let since = *g.since.get_or_insert(now);
    if g.next.is_some_and(|t| now < t) {
        return None;
    }
    if let (Some(&(item, count)), true) = (g.left.first(), now - since > Duration::from_secs(20)) {
        let Some(kind) = task_type(host, n, TASK) else {
            g.asked += 1;
            return (g.asked == 2000).then(|| "bag: no script program with that task type".into());
        };
        g.left.remove(0);
        g.next = Some(now + Duration::from_secs(5));
        // Pair, 48 bytes (parent 0 0, item, how many with no slot, why, 1), nothing to cancel it, type of the answer.
        // SAFETY: argument order as in the title's scripts; the answer isn't kept.
        let task = unsafe { n.call::<1>(GIVE, &[ped[0], ped[1], 0, 0, u64::from(item), u64::from(count) | 0xffff_ffff << 32, DEFAULT << 32, 1, 0, kind]) };
        return Some(format!("bag: {count} of item {item:08x} asked for, type {kind}, task={}", task.is_some_and(|t| t[0] != 0)));
    }
    g.next = Some(now + Duration::from_millis(500));
    // On foot with empty hands: a bag again, also after a drive.
    if g.prop > 0 && now - since > Duration::from_secs(20) && super::riding(n, ped).is_none_or(|c| c == super::NONE) && first(n, ped).is_none() {
        g.next = Some(now + Duration::from_millis(1500));
        return duffel(host, n, ped, g);
    }
    // SAFETY: a live pair on the script tick; the call only reads.
    let carries = unsafe { n.call::<1>(CARRYING, &[ped[0], ped[1], 0]) };
    let first = first(n, ped);
    let model = first.and_then(|f| unsafe { n.call::<1>(MODEL_OF, &f) });
    let is = format!("bag: carries={} first={}", carries.map_or(-1, |c| (c[0] & 0xff) as i32), model.map_or("nothing".into(), |m| format!("{:016x}", m[0])));
    (is != g.last).then(|| {
        g.last.clone_from(&is);
        let Some([a, b]) = first else { return is };
        let marks = wanted(&std::env::var("PHOENIX_BAG").unwrap_or_default()).1;
        // SAFETY: a live pair on the script tick; pair and a 64-bit mask, pair, mask and bool, pair (wrappers +0x3c09bc0, +0x3c13410, +0x44bf1c0, +0x3c08df0).
        unsafe {
            let read = || (0..61).filter(|i| n.call::<1>(HAS_MARK, &[a, b, 1 << i]).is_some_and(|m| m[0] & 0xff != 0)).fold(0u64, |m, i| m | 1 << i);
            let before = read();
            if marks != 0 {
                n.call_void(SET_MARK, &[a, b, marks, 1]);
            }
            let one = |call| n.call::<1>(call, &[a, b]).map_or(0, |v| v[0] as u32);
            format!("{is} marks={before:x} now={:x} item={:08x} kind={:x}", read(), one(ITEM_OF), one(KIND_OF))
        }
    })
}

/// Model key and marks from the setting.
fn wanted(text: &str) -> (u64, u64) {
    let mut parts = text.split(':').skip(1).map(|p| u64::from_str_radix(p, 16).unwrap_or(0));
    (parts.next().filter(|m| *m != 0).unwrap_or(DUFFEL), parts.next().unwrap_or(0))
}

/// What the player carries, by the title's own answer.
fn first(n: &Natives, ped: [u64; 2]) -> Option<[u64; 2]> {
    // SAFETY: a live pair on the script tick; the call only reads.
    unsafe { n.call::<2>(FIRST, &ped) }.filter(|f| *f != super::NONE)
}

/// One step: make the bag, then have the player carry it as soon as it is there.
fn duffel(host: &Host, n: &Natives, ped: [u64; 2], g: &mut Giving) -> Option<String> {
    let (model, _) = wanted(&std::env::var("PHOENIX_BAG").unwrap_or_default());
    let [x, y, z] = super::coords(n, ped)?;
    let [xy, z] = super::pack([x + 0.8, y, z]);
    // SAFETY: argument orders from the wrappers (+0x4c129c0, +0x4c132f0, +0x44c22e0, +0x44bf900, +0x44c45b0), a live pair, script tick.
    unsafe {
        if g.prop == 1 {
            let kind = task_type(host, n, OBJECT_TASK)?;
            n.call_void(ASK_WAY, &[WAY, ped[0], ped[1]]);
            let task = n.call::<1>(CREATE, &[model, xy, z, 0, 1, 0, 1, 0, 0, 0, kind]);
            g.prop = 2;
            return Some(format!("bag: duffel asked for, type {kind}, task={}", task.is_some_and(|t| t[0] != 0)));
        }
        let way = n.call::<1>(HAS_WAY, &[WAY, ped[0], ped[1]]).is_some_and(|w| w[0] & 0xff != 0);
        let bag = n.call::<2>(CLOSEST, &[xy, z, u64::from(5f32.to_bits()), model, 0, 0]).filter(|b| b[0] != 0 && *b != super::NONE);
        g.asked += 1;
        if bag.is_none() && g.asked % 8 == 0 {
            g.prop = 1; // left behind or never made
        }
        let Some(bag) = bag.filter(|_| way) else {
            return (g.asked % 4 == 0).then(|| format!("bag: waiting, way loaded={way} bag there={}", bag.is_some()));
        };
        n.call_void(CARRY, &[bag[0], bag[1], WAY, ped[0], ped[1], PLACE, 0]);
        Some("bag: duffel given to carry".into())
    }
}

#[cfg(test)]
mod tests {
    #[test]
    fn item_keys_are_hex() {
        assert_eq!(super::items("8c703474, 1:750,x"), [(0x8c70_3474, 1), (1, 750)]);
        assert!(super::items("").is_empty());
        assert_eq!(super::wanted("prop"), (super::DUFFEL, 0));
        assert_eq!(super::wanted("prop::100000000"), (super::DUFFEL, 1 << 32));
        assert_eq!(super::wanted("prop:12ab:3"), (0x12ab, 3));
    }
}
