//! How many things the title lets a car's trunk hold, asked with the function its trunk prompts use (+0x3706f50).
//! It reads the size name of the car's type record (field 90fd77d1, at +0x138 when loaded). Nothing is changed.
use pengvin_mod::Host;
use std::sync::OnceLock;
use std::sync::atomic::{AtomicU64, Ordering};

const ROOM: usize = 0x370_6f50;
const BYTES: [u8; 26] = [0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x48, 0x48, 0x89, 0xcb, 0x8b, 0x89, 0x9c, 0, 0, 0, 0xe8];
const INFO: usize = 0x20;
const SIZE: usize = 0x138;
static RIGHT: OnceLock<bool> = OnceLock::new();
static SAID: AtomicU64 = AtomicU64::new(0);

/// A line for the log, once for every car. On the script tick, with a car that lives.
pub fn news(host: &Host, model: u64, car: u64) -> Option<String> {
    let m = host.memory();
    let right = *RIGHT.get_or_init(|| {
        let mut got = [0; BYTES.len()];
        m.read(host.title_base() + ROOM, &mut got) && got == BYTES
    });
    if !right || SAID.swap(car, Ordering::Relaxed) == car {
        return None;
    }
    let (mut info, mut size) = ([0; 8], [0; 4]);
    if !m.read(car as usize + INFO, &mut info) || !m.read(u64::from_le_bytes(info) as usize + SIZE, &mut size) {
        return None;
    }
    // SAFETY: bytes compared; the car's address comes from its own sound object, which still names it (`sound::car`).
    let room = unsafe { std::mem::transmute::<usize, extern "win64" fn(u64) -> i32>(host.title_base() + ROOM)(car) };
    Some(format!("trunk model={model:016x} size={:08x} room={room}", u32::from_le_bytes(size)))
}
