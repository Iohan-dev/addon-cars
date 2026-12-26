//! What makes a part come off: every call that breaks one off, with the places in the title it came from.
//! PHOENIX_DENTS=1 (with `dents`). Two functions are watched, neither is changed: +0xf458b0 (object, part, ...) splits a
//! part off as an object of its own, +0x149a140 (object, part, all below it) takes it away.
use pengvin_mod::{Host, hooks::{Memory, Regs}};
use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};
use std::time::Instant;

/// Whole instructions only: the host refuses a start that is cut in the middle of one.
const WATCHED: [(&str, usize, &[u8]); 2] = [
    ("split", 0xf4_58b0, &[0x55, 0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x53]),
    ("remove", 0x149_a140, &[0x55, 0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x56, 0x57, 0x53, 0xb8, 0x00, 0x12, 0x00, 0x00]),
];
/// Code of the title, and how much of the stack is searched for places it will return to.
const CODE: std::ops::Range<usize> = 0x1000..0x5f4_1000;
const STACK: usize = 1536;
const FRAMES: usize = 10;
/// In the object: its type; in the type: number of parts.
const TYPE: usize = 0x1a8;
const PARTS: usize = 0x34;

struct Seen {
    what: usize,
    object: u64,
    part: i16,
    parts: i16,
    from: Vec<usize>,
    at: Instant,
}

static MEMORY: OnceLock<(Memory, usize)> = OnceLock::new();
static SEEN: Mutex<Vec<Seen>> = Mutex::new(Vec::new());

/// Places on the stack that follow a call: `code(rva)` gives the seven bytes before a place.
fn chain(stack: &[u64], base: usize, code: impl Fn(usize) -> Option<[u8; 7]>) -> Vec<usize> {
    stack.iter().filter_map(|&w| (w as usize).checked_sub(base)).filter(|r| CODE.contains(r))
        .filter(|&r| code(r).is_some_and(|b| b[2] == 0xe8 || [(0, 1), (1, 2), (3, 4), (4, 5), (5, 6)].iter().any(|&(i, j)| b[i] == 0xff && b[j] >> 3 & 7 == 2)))
        .take(FRAMES).collect()
}

unsafe extern "C" fn before(what: usize, regs: *mut Regs) {
    // SAFETY: the host lends the frame of a call to one of the two functions; all other reads are checked ones.
    unsafe {
        let Some((memory, base)) = MEMORY.get() else { return };
        let (object, part, ret, rsp) = ((*regs).rcx, (*regs).rdx as i16, (*regs).ret, (*regs).rsp as usize);
        let parts = memory.read_val::<usize>(object as usize + TYPE).and_then(|t| memory.read_val::<i16>(t + PARTS)).unwrap_or(-1);
        let mut stack = [0u64; STACK];
        let mut have = 1;
        stack[0] = ret;
        while have < STACK {
            let Some(page) = memory.read_val::<[u64; 32]>(rsp + 8 * have) else { break };
            let n = page.len().min(STACK - have);
            stack[have..have + n].copy_from_slice(&page[..n]);
            have += n;
        }
        let from = chain(&stack[..have], *base, |r| memory.read_val::<[u8; 7]>(base + r - 7));
        if let Ok(mut s) = SEEN.try_lock() && s.len() < 2000 {
            s.push(Seen { what, object, part, parts, from, at: Instant::now() });
        }
    }
}

/// None: not asked for. Must run while the mod starts: entry hooks are set before the title does.
pub fn start(host: &Host) -> Option<bool> {
    std::env::var("PHOENIX_DENTS").ok().filter(|v| v == "1")?;
    let base = host.title_base();
    let _ = MEMORY.set((host.memory(), base));
    // SAFETY: function entries whose first instructions the host compares; the callback only reads.
    Some(WATCHED.iter().enumerate().all(|(i, (_, at, start))| unsafe {
        host.hooks().stage_entry(base + at, start, Some(before), None, i, None)
    }))
}

/// A line for each part and way it came off, equal ones of one look counted together.
pub fn news() -> Vec<String> {
    let Ok(mut s) = SEEN.try_lock() else { return Vec::new() };
    let mut told: HashMap<String, usize> = HashMap::new();
    let mut lines = Vec::new();
    for x in s.drain(..) {
        let from: Vec<String> = x.from.iter().map(|r| format!("{r:x}")).collect();
        let line = format!("breaks {} object={:#x} part={}/{} from={}", WATCHED[x.what].0, x.object, x.part, x.parts, from.join(","));
        let n = told.entry(line.clone()).or_default();
        *n += 1;
        if *n == 1 {
            lines.push(format!("{line} ago={}ms", x.at.elapsed().as_millis()));
        }
    }
    lines
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_places_after_a_call_are_kept() {
        let base = 0x1_4000_0000;
        let stack = [base as u64 + 0x2000, 7, base as u64 + 0x3000, base as u64 + 0x4000, base as u64 + 0x7000_0000];
        let code = |r| Some(match r {
            0x2000 => [0, 0, 0xe8, 1, 2, 3, 4],
            0x3000 => [0, 0, 0, 0, 0, 0xff, 0xd0],
            _ => [0x90; 7],
        });
        assert_eq!(chain(&stack, base, code), [0x2000, 0x3000]);
    }
}
