//! Creates one person, for the view that lets someone else drive. The airport has nobody but the player.
//! The way it is done (task type of the running script, arguments of the call) is learned from PengVIn's own mod
//! villain-wear, preview_copy.rs (GPL-3.0). The task is not pinned: we find the person through an entity set later.
use super::*;
use std::sync::Mutex;

const CREATE: u64 = 0x84FA_C91E_D5FE_7B56;
const PED_TASK: u64 = 0x50C4_00F3_3D4A_0D55;
static WANTED: Mutex<Option<(u64, [u64; 2], f32)>> = Mutex::new(None);
static SAID: Mutex<String> = Mutex::new(String::new());

/// Asks for a person of `model` (its data must be loaded, e.g. the player's own). `said` tells later what came of it.
pub fn ask(host: &Host, model: u64, at: Point, heading: f32) -> bool {
    let host: &'static Host = Box::leak(Box::new(*host)); // a few bytes, once per car
    *WANTED.lock().unwrap() = Some((model, pack(at), heading));
    *SAID.lock().unwrap() = "no script with a person task ran yet".into();
    // SAFETY: the host and the function live as long as the game; the observer takes itself out of the way once served.
    unsafe { host.memory_ext().register_script_observer(on_script, host as *const Host as usize) }.is_some()
}

pub fn said() -> String {
    SAID.lock().unwrap().clone()
}

unsafe extern "C" fn on_script(user: usize, thread: usize, _frame: u32) -> bool {
    let Ok(mut wanted) = WANTED.try_lock() else { return false };
    let Some((model, at, heading)) = *wanted else { return false };
    // SAFETY: `ask` gave a 'static host.
    let host = unsafe { &*(user as *const Host) };
    let n = host.natives();
    if !n.on_script_thread() {
        return true;
    }
    let Some(token) = program(host, thread).and_then(|p| token(host, p)) else { return true };
    *wanted = None;
    // SAFETY: model, packed place, heading in radians, flags as in villain-wear, then the task type. Returns a task.
    let task = unsafe { n.call::<1>(CREATE, &[model, at[0], at[1], u64::from(heading.to_bits()), 1, 0, 1, 0, 0, u64::from(-15_793_149i32 as u32), 1, 0, 0, u64::from(token)]) };
    *SAID.lock().unwrap() = format!("asked with task type {token}, answer {:x?}", task.map(|t| t[0]));
    false
}

fn word(host: &Host, at: usize) -> Option<usize> {
    // SAFETY: guarded read of a plain number.
    (at >= 0x1_0000).then(|| unsafe { host.memory().read_val::<u64>(at) })?.map(|v| v as usize)
}

fn half(host: &Host, at: usize) -> Option<u32> {
    // SAFETY: guarded read of a plain number.
    unsafe { host.memory().read_val::<u32>(at) }
}

/// The program a script thread runs: slot 4 of its own table of functions.
fn program(host: &Host, thread: usize) -> Option<usize> {
    if word(host, thread + 0x48)? < word(host, thread + 0x40)? {
        return None;
    }
    let get = word(host, word(host, thread)? + 0x20)?;
    // SAFETY: the thread's own getter, called with the thread, under the host's guard.
    let p = unsafe { host.memory().call_win64(get, &[thread as u64]) }.ok()? as usize;
    (1..=64).contains(&half(host, p + 0x144)?).then_some(p)
}

/// The number of the person task in the program's table of task types.
fn token(host: &Host, program: usize) -> Option<u32> {
    let table = word(host, program + 0x148)?;
    (0..half(host, program + 0x144)?.min(64) as usize).find_map(|i| {
        let e = table + i * 24;
        let (first, end) = (half(host, e + 16)?, half(host, e + 20)?);
        let records = word(host, word(host, e)? + 0x30)?;
        (end > first && end - first < 200_000).then(|| (first..end).find(|t| word(host, records + (t - first) as usize * 136 + 0x10) == Some(PED_TASK as usize)))?
    })
}
