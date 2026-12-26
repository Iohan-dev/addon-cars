//! Gives chosen add-on cars the complete sounds of a stock car. `sound=<model>=<stock car>` lines of addon.cfg.
//!
//! The title picks a car's sound record in one call (+0xdef2c3): first by a one-time override in the car's audio object
//! (+0x62c, a 32-bit name it clears after reading), then by the model's 64-bit name, then `default_car`. An add-on has no
//! record of its own, so it sounds like the general car. The override is filled in just before that call, for these models
//! only and only while it is empty. No file or table is changed.
use pengvin_mod::{Host, hooks::Regs};
use std::sync::OnceLock;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};

const PICK_CALL: usize = 0xde_f2c3;
const PICK: usize = 0xde_f480;
/// Start of the picking function and of its caller, compared before anything is hooked.
const SITES: [(usize, &[u8]); 2] = [
    (PICK, &[0x56, 0x57, 0x53, 0x48, 0x83, 0xec, 0x30, 0x80, 0x3d]),
    (0xde_f290, &[0x56, 0x48, 0x83, 0xec, 0x20, 0x48, 0x8b, 0x81, 0xb0, 0x00, 0x00, 0x00, 0x48, 0x89, 0xce]),
];
/// In the audio object: the car, and the override.
const CAR: usize = 0xb0;
const OVERRIDE: usize = 0x62c;

/// (64-bit model name, 32-bit name of the car whose sounds it takes)
static AS: OnceLock<Vec<(u64, u32)>> = OnceLock::new();
static GIVEN: AtomicUsize = AtomicUsize::new(0);
static SAID: AtomicUsize = AtomicUsize::new(0);
/// Where the last record given lies: the same place as for the wanted stock car, 0 when the title found none.
static LAST: AtomicU64 = AtomicU64::new(0);

/// (model, stock car)
pub fn wanted(cfg: &str) -> Vec<(&str, &str)> {
    cfg.lines().filter_map(|l| l.trim().strip_prefix("sound=")?.split_once('=')).collect()
}

/// The car's 32-bit donor name, if this audio object belongs to one of our models.
unsafe fn donor(audio: u64) -> Option<u32> {
    // SAFETY: the audio object the title reads through the same pointers right after.
    let model = unsafe {
        let car = *((audio as usize + CAR) as *const u64);
        let info = if car == 0 { 0 } else { *((car as usize + 0x20) as *const u64) };
        if info == 0 { return None } else { *((info as usize + 0x60) as *const u64) }
    };
    AS.get()?.iter().find(|x| x.0 == model).map(|x| x.1)
}

unsafe extern "C" fn before(_: usize, regs: *mut Regs) {
    // SAFETY: the host lends the frame; rcx is the audio object of a car being set up on this thread.
    unsafe {
        let audio = (*regs).rcx;
        let slot = (audio as usize + OVERRIDE) as *mut u32;
        if let Some(name) = donor(audio) && *slot == 0 {
            *slot = name;
        }
    }
}

unsafe extern "C" fn after(_: usize, regs: *mut Regs) {
    // SAFETY: as above; the caller keeps the audio object in rsi over the call and rax is the record.
    unsafe {
        if donor((*regs).rsi).is_some() {
            LAST.store((*regs).rax, Ordering::Relaxed);
            GIVEN.fetch_add(1, Ordering::Release);
        }
    }
}

/// Only during init, before the title runs. `None`: nothing wanted.
pub fn install(host: &Host, models: Vec<(u64, &str)>) -> Option<bool> {
    if models.is_empty() {
        return None;
    }
    let (base, m) = (host.title_base(), host.memory());
    for (at, want) in SITES {
        let mut got = vec![0; want.len()];
        if !m.read(base + at, &mut got) || got != want {
            return Some(false);
        }
    }
    let _ = AS.set(models.into_iter().map(|(model, car)| (model, super::labels::joaat(car))).collect());
    // SAFETY: the host verifies a direct call to PICK at the site; statics outlive the process.
    Some(unsafe { host.hooks().stage_call(base + PICK_CALL, base + PICK, Some(before), Some(after), 0, None, false) })
}

/// A line for the log when a car got its sounds since the last look.
pub fn news() -> Option<String> {
    let n = GIVEN.load(Ordering::Acquire);
    (SAID.swap(n, Ordering::Relaxed) != n).then(|| format!("sounds given {n} times, last record at {:#x}", LAST.load(Ordering::Relaxed)))
}

#[cfg(test)]
mod tests {
    #[test]
    fn lines_and_names() {
        assert_eq!(super::wanted("packs=/g\n sound=dyfurai=furia\nsound=x\n"), [("dyfurai", "furia")]);
        assert_eq!(super::super::labels::joaat("furia"), 0x3944_d5a0);
    }
}
