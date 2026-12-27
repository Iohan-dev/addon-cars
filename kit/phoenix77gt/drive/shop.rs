//! What a workshop asks about a car (vehicle-research E076). Every workshop list call ends in one function (+0x32ecb40):
//! family record of the car, slot, list to fill, six bytes with the kinds of shop. PHOENIX_SHOPLOG=1 puts ours in front, which
//! passes the call on unchanged and notes each question once, with the number of parts the car got. The place of the function
//! and its arguments are from VISE (letilav0, MIT; vehicle_shop_event.cpp) and were read again in the program.
use pengvin_mod::Host;
use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::Instant;

const LIST: usize = 0x32e_cb40;
const START: [u8; 16] = [0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x78];
/// The family record's key: joaat("<model>_base_spec").
const KEY: usize = 0x20;

type List = unsafe extern "win64" fn(usize, u32, *mut u32, *const [u8; 6]);
/// Car, slot and kinds of shop -> parts in the answer, and how often it was asked.
type Asked = HashMap<(u32, u32, u64), (Vec<u32>, u32)>;

static BEGIN: OnceLock<Instant> = OnceLock::new();
static ORIGINAL: AtomicUsize = AtomicUsize::new(0);
static NEW: Mutex<Vec<String>> = Mutex::new(Vec::new());
static SEEN: Mutex<Option<Asked>> = Mutex::new(None);

unsafe extern "win64" fn list(car: usize, slot: u32, out: *mut u32, shops: *const [u8; 6]) {
    // SAFETY: the trampoline of the function this one stands in for, with the same arguments; they are read as it reads them.
    unsafe {
        let original: List = std::mem::transmute(ORIGINAL.load(Ordering::Acquire));
        let (key, kinds, before) = (*((car + KEY) as *const u32), bits(&*shops), *out.add(1));
        original(car, slot, out, shops);
        let (count, items) = (*out.add(1), *out.add(2).cast::<*const usize>());
        let parts = (before.min(count)..count.min(600)).map(|i| *((*items.add(i as usize) + KEY) as *const u32)).collect();
        note(key, slot, kinds, parts);
    }
}

fn bits(shops: &[u8; 6]) -> u64 {
    shops.iter().enumerate().fold(0, |all, (i, b)| all | u64::from(*b) << (8 * i))
}

fn note(car: u32, slot: u32, kinds: u64, parts: Vec<u32>) {
    let (Ok(mut seen), Ok(mut new)) = (SEEN.lock(), NEW.lock()) else { return };
    let entry = seen.get_or_insert_default().entry((car, slot, kinds)).or_default();
    entry.1 += 1;
    if entry.1 == 1 || entry.0 != parts {
        let kinds: Vec<_> = (0..48).filter(|i| kinds >> i & 1 != 0).map(|i| i.to_string()).collect();
        let names: Vec<_> = parts.iter().map(|p| format!("{p:08x}")).collect();
        new.push(format!("shop asks car={car:08x} slot={slot:08x} kinds={} n={} parts={}", kinds.join("+"), parts.len(), names.join(",")));
        entry.0 = parts;
    }
}

/// Seconds since the mod was loaded, which is about when PengVIn's timetable of keys begins.
pub fn seconds() -> f32 {
    BEGIN.get_or_init(Instant::now).elapsed().as_secs_f32()
}

pub fn start(host: &Host) -> Option<bool> {
    seconds();
    std::env::var_os("PHOENIX_SHOPLOG")?;
    // SAFETY: the start of the function is compared by the host; the trampoline is stored before the jump goes live.
    Some(unsafe { host.hooks().install_detour_into(host.title_base() + LIST, Some(&START), list as *const () as usize, &ORIGINAL) })
}

pub fn news() -> Vec<String> {
    NEW.try_lock().map(|mut n| std::mem::take(&mut *n)).unwrap_or_default()
}

/// PHOENIX_SHOP=x,y,z,heading,metres: where the car is put down before the door, and how far it drives straight on.
pub fn way(text: &str) -> Option<([f32; 3], f32, f32)> {
    let v: Vec<f32> = text.split(',').map(|x| x.trim().parse().ok()).collect::<Option<_>>()?;
    let [x, y, z, heading, metres] = v[..] else { return None };
    v.iter().all(|x| x.is_finite()).then_some(([x, y, z], heading, metres))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_question_is_told_once_until_its_answer_changes() {
        note(1, 2, 0x804, vec![7]);
        note(1, 2, 0x804, vec![7]);
        assert_eq!(news(), ["shop asks car=00000001 slot=00000002 kinds=2+11 n=1 parts=00000007"]);
        note(1, 2, 0x804, vec![7, 8]);
        assert_eq!(news().len(), 1);
    }

    #[test]
    fn the_way_in_is_five_numbers() {
        assert_eq!(way("-1,2,3.5,0.5,12"), Some(([-1., 2., 3.5], 0.5, 12.)));
        assert!(way("1,2,3").is_none() && way("1,2,3,4,inf").is_none());
        assert_eq!(bits(&[4, 8, 1, 0, 0, 0]), 0x1_0804);
    }
}
