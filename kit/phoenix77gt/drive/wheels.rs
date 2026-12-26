//! Does the drawn wheel joint follow the wheel? PHOENIX_WHEELS=1. Watches the title's own update of a wheel's joints
//! (+0x4e2a3f0: wheel, list), which skips a joint if +0x4e2a530 says so. Only reads: the wheel's angle, that answer, and the
//! joint's matrix in the skeleton as it stands before the update.
use pengvin_mod::{Host, hooks::{Memory, Regs}};
use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};

const UPDATE: (usize, &[u8]) = (0x4e2_a3f0, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x20]);
/// The three functions that are called, with their first bytes.
const STARTS: [(usize, [u8; 8]); 3] = [
    (0x4e2_a530, [0x56, 0x57, 0x48, 0x83, 0xec, 0x28, 0x31, 0xc0]),
    (0x4e2_5990, [0xb8, 0x11, 0x05, 0x00, 0x00, 0x48, 0x8d, 0x15]),
    (0x4e2_aa00, [0x41, 0x56, 0x56, 0x57, 0x53, 0x48, 0x83, 0xec]),
];
type Skipped = unsafe extern "win64" fn(u64, u64, u32) -> u64;
type Instance = unsafe extern "win64" fn(u32) -> u64;
type Matrix = unsafe extern "win64" fn(u64, u32, *mut Aligned);
#[repr(C, align(64))]
struct Aligned([f32; 32]);

/// In the wheel: car, joint slots (joint number first, rows of 0x90), number of the slot that turns, angle, flags, place at the car.
const CAR: usize = 0x1160;
const SLOTS: usize = 0xc20;
const TURNS: usize = 0x1010;
const ANGLE: usize = 0x1280;
const FLAGS: usize = 0x1190;
const PLACE: usize = 0x11a0;
/// Said once the wheel has turned this far, in radians.
const FAR: [f32; 2] = [12., 120.];

#[derive(Default)]
struct Wheel {
    model: u64,
    joint: u32,
    place: u16,
    calls: u32,
    skipped: u32,
    turned: f32,
    drawn: f32,
    last: Option<(f32, f32)>,
    state: (u64, u8, u8, u64, u64),
    why: Why,
    since: u32,
    pass: (u32, u32),
    said: usize,
    dumped: usize,
}

/// What the title's check looks at for one joint of the part object: the joint's flags (bit 2: moved by an animation in this
/// pass), and for its two places in the table of poses who holds it (bytes 0 to 4: animation, second animation, wheels and
/// doors, part, rest; byte 5: how many).
#[derive(Default, Clone, Copy, PartialEq, Debug)]
struct Why {
    flags: u8,
    lock: u8,
    held: [Option<[u8; 6]>; 2],
}

/// SAFETY: `part` is 0 or a live part object of the title.
unsafe fn why(part: usize, joint: u32) -> Why {
    unsafe {
        let word = |o: usize| *((part + o) as *const u64) as usize;
        let count = |o: usize| *((part + o) as *const u32);
        if part == 0 || word(0x1c8) == 0 || joint >= count(0x1c4) {
            return Why::default();
        }
        let row = word(0x1c8) + joint as usize * 6;
        let mut out = Why { flags: *((row + 4) as *const u8), ..Default::default() };
        let at = *(row as *const u16);
        if word(0x1d8) == 0 || u32::from(at) >= count(0x1d4) {
            return out;
        }
        let two = word(0x1d8) + usize::from(at) * 10;
        if i32::from(*((two + 6) as *const i16)) != joint as i32 {
            return out;
        }
        out.lock = *((two + 8) as *const u8);
        for (n, held) in out.held.iter_mut().enumerate() {
            let pose = *((two + n * 2) as *const u16);
            if pose != 0xffff && word(0x1e8) != 0 && u32::from(pose) < count(0x1e4) {
                *held = Some(*((word(0x1e8) + usize::from(pose) * 0x40 + 0x30) as *const [u8; 6]));
            }
        }
        out
    }
}

static BASE: OnceLock<usize> = OnceLock::new();
static MEMORY: OnceLock<Memory> = OnceLock::new();
static DUMPS: Mutex<Vec<String>> = Mutex::new(Vec::new());
/// The memory around a car the player drives, once its left front wheel has turned this far. For comparing a car whose body
/// is drawn standing still with one that isn't (`car+20`: the model's own record, its name at 0x60). Other cars update their wheels less often.
const DUMP: [f32; 3] = [3., 8., 20.];
const DRIVEN: u32 = 300;

fn dump(id: u32, n: usize, roots: &[(&str, usize, usize)]) {
    let Some(m) = MEMORY.get() else { return };
    let say = |name: String, at: usize, size: usize| {
        let mut b = vec![0u8; size];
        if at < 0x1_0000 || !m.read(at, &mut b) {
            b.clear();
            return b.into();
        }
        let hex: String = b.iter().map(|x| format!("{x:02x}")).collect();
        if let Ok(mut d) = DUMPS.lock() {
            d.push(format!("wheeldump car={id:x} n={n} {name} at={at:x} {hex}"));
        }
        b.into()
    };
    for &(name, at, size) in roots {
        let b: Box<[u8]> = say(name.into(), at, size);
        for (i, w) in b.chunks_exact(8).enumerate() {
            let to = u64::from_le_bytes(w.try_into().unwrap()) as usize;
            if (0x1_0000_0000..0x7fff_0000_0000).contains(&to) && to % 8 == 0 {
                let _: Box<[u8]> = say(format!("{name}+{:x}", i * 8), to, if name == "car" && i == 4 { 0x430 } else { 0x100 });
            }
        }
    }
}
static WHEELS: Mutex<Option<HashMap<(u64, u32), Wheel>>> = Mutex::new(None);

/// The shorter way between two angles.
fn step(a: f32, b: f32) -> f32 {
    let d = (b - a).rem_euclid(std::f32::consts::TAU);
    d.min(std::f32::consts::TAU - d)
}

unsafe extern "C" fn before(_: usize, regs: *mut Regs) {
    // SAFETY: the host lends the frame. The title is about to read the same fields through the same pointers and to call the
    // same three functions, whose starts were compared at init; they only read.
    unsafe {
        let Some(&base) = BASE.get() else { return };
        let (wheel, list) = ((*regs).rcx as usize, (*regs).rdx as usize);
        let at = |o: usize| wheel + o;
        let slot = *(at(TURNS) as *const u32);
        if *(at(0xc14) as *const i32) <= 0 || slot >= 7 {
            return;
        }
        let joint = *(at(SLOTS + 0x90 * slot as usize) as *const u32);
        let car = *(at(CAR) as *const u64) as usize;
        let id = *((car + 0x9c) as *const u32);
        let instance = std::mem::transmute::<usize, Instance>(base + 0x4e2_5990)(id);
        if instance == 0 {
            return;
        }
        let body = *((instance as usize + 0x18) as *const u64) as usize;
        let (part, flag) = (*((body + 0x170) as *const u64), *((body + 0x1bc) as *const u8));
        let skip = std::mem::transmute::<usize, Skipped>(base + 0x4e2_a530)(part, u64::from(flag), joint) & 0xff != 0;
        let mut m = Aligned([0.; 32]);
        std::mem::transmute::<usize, Matrix>(base + 0x4e2_aa00)(*(list as *const u64), joint, &mut m);
        let (angle, drawn) = (*(at(ANGLE) as *const f32), m.0[6].atan2(m.0[5]));
        let kind = if part == 0 { 0 } else { *((part as usize + 0x51c) as *const u8) };
        let info = *((car + 0x20) as *const u64) as usize;
        let state = (part, flag, kind, *(at(FLAGS) as *const u64), *(at(FLAGS + 8) as *const u64));
        let reason = why(part as usize, joint);
        // The frame of the last animation pass over the whole object, and the frame now.
        let pass = if part == 0 { 0 } else { *((part as usize + 0x4d8) as *const u32) };
        let pass = (pass, *((base + 0x6d8_2780) as *const u32));
        let Ok(mut all) = WHEELS.lock() else { return };
        let all = all.get_or_insert_default();
        if all.len() > 20_000 {
            return;
        }
        let w = all.entry((wheel as u64, id)).or_insert_with(|| Wheel {
            model: if info == 0 { 0 } else { *((info + 0x60) as *const u64) },
            ..Default::default()
        });
        (w.joint, w.place, w.state, w.why, w.pass) = (joint, *(at(PLACE) as *const u16), state, reason, pass);
        w.calls += 1;
        if skip && w.skipped == 0 {
            w.since = w.calls;
        }
        w.skipped += u32::from(skip);
        if let Some((a, d)) = w.last.replace((angle, drawn)) {
            w.turned += step(a, angle);
            w.drawn += step(d, drawn);
            // The course of the left front wheel over time: a wheel that stands in a picture, does it stand here too?
            if w.place == 0x1e && w.calls % 30 == 0 && w.calls <= 3000 {
                let p = *((car + 0x70) as *const [f32; 3]);
                if let Ok(mut d) = DUMPS.lock() {
                    d.push(format!("wheeltrace car={id:x} model={:016x} calls={} frame={} angle={angle:.2} drawn={drawn:.2} turned={:.2} skip={} at={:.2},{:.2},{:.2}",
                        w.model, w.calls, w.pass.1, w.turned, w.skipped, p[0], p[1], p[2]));
                }
            }
            if w.place == 0x1e && w.calls > DRIVEN && w.dumped < DUMP.len() && w.turned > DUMP[w.dumped] {
                w.dumped += 1;
                let held = if part == 0 { 0 } else { *((part as usize + 0x100) as *const u64) as usize };
                dump(id, w.dumped, &[("car", car, 0x300), ("instance", instance as usize, 0x80), ("body", body, 0x280), ("part", part as usize, 0x560), ("held", held, 0x300)]);
            }
        }
    }
}

/// None: not asked for. Must run while the mod starts.
pub fn start(host: &Host) -> Option<bool> {
    std::env::var("PHOENIX_WHEELS").ok().filter(|v| v == "1")?;
    let (base, memory) = (host.title_base(), host.memory());
    for (at, want) in STARTS {
        let mut got = [0; 8];
        if !memory.read(base + at, &mut got) || got != want {
            return Some(false);
        }
    }
    let _ = BASE.set(base);
    let _ = MEMORY.set(memory);
    // SAFETY: a function entry whose first instructions the host compares; the callback only reads.
    Some(unsafe { host.hooks().stage_entry(base + UPDATE.0, UPDATE.1, Some(before), None, 0, None) })
}

/// A line for each wheel that has turned far enough, and how far its joint turned in the skeleton meanwhile.
pub fn news() -> Vec<String> {
    let Ok(mut all) = WHEELS.try_lock() else { return Vec::new() };
    let mut out = DUMPS.try_lock().map(|mut d| std::mem::take(&mut *d)).unwrap_or_default();
    for ((wheel, id), w) in all.iter_mut().flatten() {
        while w.said < FAR.len() && w.turned > FAR[w.said] {
            w.said += 1;
            let (part, flag, kind, f, g) = w.state;
            out.push(format!(
                "wheel {} car={id:x} model={:016x} at={wheel:x} place={:x} joint={} calls={} skipped={} since={} why={:?} pass={}/{} turned={:.1} drawn={:.1} part={part:x} flag={flag:x} kind={kind:x} state={f:x} fixed={g:x}",
                if w.drawn < w.turned / 4. { "STANDS" } else { "turns" }, w.model, w.place, w.joint, w.calls, w.skipped, w.since, w.why, w.pass.0, w.pass.1, w.turned, w.drawn
            ));
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn who_holds_a_joint_is_read_from_the_three_tables() {
        let mut part = vec![0u64; 0x80];
        let mut poses = [0u8; 0x80];
        poses[0x70..0x76].copy_from_slice(&[1, 0, 1, 0, 0, 2]);
        let joints: [[u16; 3]; 3] = [[9, 0, 0], [0, 0, 0], [1, 0, 2]];
        let places: [[u16; 5]; 2] = [[0; 5], [1, 0xffff, 0, 2, 1]];
        (part[0x1c8 / 8], part[0x1d8 / 8], part[0x1e8 / 8]) = (joints.as_ptr() as u64, places.as_ptr() as u64, poses.as_ptr() as u64);
        (part[0x1c0 / 8], part[0x1d0 / 8], part[0x1e0 / 8]) = (3 << 32, 2 << 32, 2 << 32);
        let ask = |joint| unsafe { why(part.as_ptr() as usize, joint) };
        assert_eq!(ask(2), Why { flags: 2, lock: 1, held: [Some([1, 0, 1, 0, 0, 2]), None] });
        assert_eq!((ask(0), ask(1), ask(3)), Default::default());
        assert_eq!(unsafe { why(0, 2) }, Why::default());
    }

    #[test]
    fn the_shorter_way_round_is_taken() {
        assert!((step(0.1, 6.2) - 0.183).abs() < 0.01);
        assert!((step(3.0, 3.5) - 0.5).abs() < 0.01);
    }
}
