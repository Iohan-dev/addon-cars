//! Which sound record the title gives each car. The one call that picks it (+0xdef2c3) is watched: the car's audio
//! object goes in, the record comes out. The title looks for a one-time override (audio object +0x62c, 32-bit name),
//! then for the model's own 64-bit name, then takes `default_car`. PHOENIX_SOUND_AS=model=donor,... fills in the
//! override for these models, so a car without a record of its own gets the donor's. No archive is touched.
use pengvin_mod::{Host, hooks::Regs};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};
use std::sync::atomic::{AtomicU32, AtomicU64, AtomicUsize, Ordering};

const PICK_CALL: usize = 0xde_f2c3;
const PICK: usize = 0xde_f480;
/// Start of the picking function and of its caller, compared before anything is hooked.
const SITES: [(usize, &[u8]); 2] = [
    (PICK, &[0x56, 0x57, 0x53, 0x48, 0x83, 0xec, 0x30, 0x80, 0x3d]),
    (0xde_f290, &[0x56, 0x48, 0x83, 0xec, 0x20, 0x48, 0x8b, 0x81, 0xb0, 0x00, 0x00, 0x00, 0x48, 0x89, 0xce]),
];
/// In the audio object: the car, and the override's 32-bit name.
const CAR: usize = 0xb0;
const OVERRIDE: usize = 0x62c;
/// In the audio object: the record it plays (+0xdef2cb).
const RECORD: usize = 0x690;

/// (64-bit model name, 32-bit name of the car whose sounds it takes)
static AS: OnceLock<Vec<(u64, u32)>> = OnceLock::new();
const KEPT: usize = 16384;
static SEEN: [[AtomicU64; 2]; KEPT] = [const { [const { AtomicU64::new(0) }; 2] }; KEPT];
static NAMED: [AtomicU32; KEPT] = [const { AtomicU32::new(0) }; KEPT];
static COUNT: AtomicUsize = AtomicUsize::new(0);
static SAID: AtomicUsize = AtomicUsize::new(0);
/// Cars that got a donor's record: audio object, car, model, record, since when, when last looked at.
static GIVEN: Mutex<Vec<(u64, u64, u64, u64, Instant, Instant)>> = Mutex::new(Vec::new());
/// Sound object and address of the last car set up of each model.
static CARS: Mutex<Vec<(u64, u64, u64)>> = Mutex::new(Vec::new());
const AGAIN: Duration = Duration::from_secs(10);

/// The model's 64-bit name, read the way the title does right after.
unsafe fn model(audio: u64) -> u64 {
    // SAFETY: the caller passes the audio object the title is about to read through the same pointers.
    unsafe {
        let car = *((audio as usize + CAR) as *const u64);
        let info = if car == 0 { 0 } else { *((car as usize + 0x20) as *const u64) };
        if info == 0 { 0 } else { *((info as usize + 0x60) as *const u64) }
    }
}

unsafe extern "C" fn before(_: usize, regs: *mut Regs) {
    // SAFETY: the host lends the frame; rcx is the audio object of a car being set up on this thread.
    unsafe {
        let audio = (*regs).rcx;
        let model = model(audio);
        let Some(name) = AS.get().and_then(|l| l.iter().find(|x| x.0 == model).map(|x| x.1)) else { return };
        let slot = (audio as usize + OVERRIDE) as *mut u32;
        if *slot == 0 {
            *slot = name;
        }
    }
}

unsafe extern "C" fn after(_: usize, regs: *mut Regs) {
    // SAFETY: as above; the caller keeps the audio object in rsi over the call (+0xdef29c) and rax is the record.
    unsafe {
        let (audio, record) = ((*regs).rsi, (*regs).rax);
        if AS.get().is_some_and(|l| l.iter().any(|x| x.0 == model(audio))) && let Ok(mut g) = GIVEN.lock() {
            let now = Instant::now();
            g.push((audio, *((audio as usize + CAR) as *const u64), model(audio), record, now, now));
        }
        if let Ok(mut cars) = CARS.lock() {
            let (name, car) = (model(audio), *((audio as usize + CAR) as *const u64));
            cars.retain(|x| x.0 != name);
            cars.push((name, audio, car));
        }
        let i = COUNT.fetch_add(1, Ordering::AcqRel);
        if i < KEPT {
            NAMED[i].store(if record == 0 { 0 } else { *(record as *const u32) }, Ordering::Relaxed);
            SEEN[i][0].store(record, Ordering::Relaxed);
            SEEN[i][1].store(model(audio), Ordering::Release);
        }
    }
}

/// Address of the last car of this model, if its sound object still names it.
pub fn car(host: &Host, name: u64) -> Option<u64> {
    let (_, audio, car) = *CARS.try_lock().ok()?.iter().find(|x| x.0 == name)?;
    let mut here = [0; 8];
    (car != 0 && host.memory().read(audio as usize + CAR, &mut here) && u64::from_le_bytes(here) == car).then_some(car)
}

fn wanted(text: &str) -> Vec<(u64, u32)> {
    text.split(',').filter_map(|p| p.split_once('='))
        .filter_map(|(k, v)| Some((u64::from_str_radix(k.trim_start_matches("0x"), 16).ok()?, u32::from_str_radix(v.trim_start_matches("0x"), 16).ok()?)))
        .collect()
}

/// Only during init, before the title runs.
pub fn stage(host: &Host) -> bool {
    let (base, m) = (host.title_base(), host.memory());
    for (at, want) in SITES {
        let mut got = vec![0; want.len()];
        if !m.read(base + at, &mut got) || got != want {
            return false;
        }
    }
    let _ = AS.set(wanted(&std::env::var("PHOENIX_SOUND_AS").unwrap_or_default()));
    // SAFETY: the host verifies a direct call to PICK at the site; statics outlive the process.
    unsafe { host.hooks().stage_call(base + PICK_CALL, base + PICK, Some(before), Some(after), 0, None, false) }
}

/// Lines for the log: what was picked since the last look.
pub fn news() -> Vec<String> {
    let (said, all) = (SAID.load(Ordering::Relaxed), COUNT.load(Ordering::Acquire).min(KEPT));
    let mut out = Vec::new();
    for i in said..all {
        let model = SEEN[i][1].load(Ordering::Acquire);
        if model == 0 {
            break;
        }
        out.push(format!("soundrecord {i} model={model:016x} record={:#x} head={:08x}", SEEN[i][0].load(Ordering::Relaxed), NAMED[i].load(Ordering::Relaxed)));
    }
    SAID.store(said + out.len(), Ordering::Relaxed);
    out
}

/// Every 10 s, as long as the audio object belongs to the same car: is the donor's record still in it?
pub fn still(host: &Host) -> Vec<String> {
    let word = |at: u64| {
        let mut b = [0; 8];
        host.memory().read(at as usize, &mut b).then(|| u64::from_le_bytes(b))
    };
    let Ok(mut given) = GIVEN.try_lock() else { return Vec::new() };
    let mut out = Vec::new();
    given.retain_mut(|(audio, car, model, record, since, last)| {
        if last.elapsed() < AGAIN {
            return true;
        }
        *last = Instant::now();
        let here = word(*audio + CAR as u64) == Some(*car);
        let now = word(*audio + RECORD as u64).unwrap_or(0);
        out.push(format!("soundstill model={model:016x} after={}s car={} record={now:#x} {}", since.elapsed().as_secs(),
            if here { "here" } else { "gone" }, if now == *record { "same" } else { "other" }));
        here
    });
    out
}

#[cfg(test)]
mod tests {
    #[test]
    fn pairs_are_read_and_bad_ones_left_out() {
        assert_eq!(super::wanted("0xb6d4dcd1e5accbe0=a4d99b7d,x=1,12"), [(0xb6d4_dcd1_e5ac_cbe0, 0xa4d9_9b7d)]);
        assert!(super::wanted("").is_empty());
    }
}
