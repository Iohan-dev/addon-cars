//! Lasting dents as numbers. A car's body bends in about 30 blocks; after each physics step the title adds to every
//! block's bend in one function (+0x10720b0: body, time, corners). This one only looks at the rows afterwards.
//! PHOENIX_DENTS=1. The function and the rows' layout are from Reinforced Vehicle Parts (crumple.c); no code is taken.
use pengvin_mod::Host;
use std::sync::Mutex;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::{Duration, Instant};

const STEP: usize = 0x107_20b0;
const START: [u8; 8] = [0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x56, 0x57];
/// In the body: number of blocks, their rows. In a row: flags (1 locked, 4 fading), 1 / strength, then the bend.
const COUNT: usize = 0x24;
const ROWS: usize = 0x28;
const ROW: usize = 0x80;
const SOFT: usize = 4;
const BEND: usize = 0x0c;
const FLOATS: usize = (ROW - BEND) / 4;
const MOST: i32 = 200;

type Block = (f32, f32, u8);

struct Seen {
    body: usize,
    /// Of each block: largest bend, softness, flags.
    blocks: Vec<Block>,
    total: f32,
    said: f32,
    at: Instant,
}

static BODIES: Mutex<Vec<Seen>> = Mutex::new(Vec::new());
static ORIGINAL: AtomicUsize = AtomicUsize::new(0);

type Step = unsafe extern "win64" fn(usize, f32, usize) -> usize;

fn block(row: &[f32; ROW / 4]) -> Block {
    let most = row[BEND / 4..].iter().map(|v| v.abs()).filter(|v| v.is_finite()).fold(0., f32::max);
    (most, row[SOFT / 4], row[0].to_bits() as u8)
}

unsafe extern "win64" fn step(body: usize, time: f32, corners: usize) -> usize {
    // SAFETY: the trampoline of the function this one stands in for, with its own arguments; the rows belong to the body.
    unsafe {
        let original: Step = std::mem::transmute(ORIGINAL.load(Ordering::Acquire));
        let back = original(body, time, corners);
        let (count, rows) = (*((body + COUNT) as *const i32), *((body + ROWS) as *const usize));
        if rows == 0 || !(1..=MOST).contains(&count) {
            return back;
        }
        let blocks: Vec<Block> = (0..count as usize).map(|i| block(&*((rows + i * ROW) as *const [f32; ROW / 4]))).collect();
        let total: f32 = blocks.iter().map(|b| b.0).sum();
        let Ok(mut all) = BODIES.try_lock() else { return back };
        match all.iter_mut().find(|s| s.body == body) {
            Some(s) => (s.blocks, s.total) = (blocks, total),
            None if total > 0. => {
                if all.len() > 200 {
                    all.remove(0);
                }
                all.push(Seen { body, blocks, total, said: 0., at: Instant::now() });
            }
            None => {}
        }
        back
    }
}

/// None: not asked for.
pub fn start(host: &Host) -> Option<bool> {
    std::env::var("PHOENIX_DENTS").ok().filter(|v| v == "1")?;
    // SAFETY: the start of the function is compared by the host; the trampoline is stored before the jump goes live.
    Some(unsafe { host.hooks().install_detour_into(host.title_base() + STEP, Some(&START), step as *const () as usize, &ORIGINAL) })
}

/// A line for each body whose bends changed, at most twice a second.
pub fn news() -> Vec<String> {
    let Ok(mut all) = BODIES.try_lock() else { return Vec::new() };
    all.iter_mut().filter(|s| (s.total - s.said).abs() > 0.001 && s.at.elapsed() > Duration::from_millis(500)).map(|s| {
        (s.said, s.at) = (s.total, Instant::now());
        let each: Vec<String> = s.blocks.iter().map(|b| format!("{:.3}/{:.2}/{:x}", b.0, b.1, b.2)).collect();
        format!("dents body={:#x} blocks={} total={:.3} {}", s.body, s.blocks.len(), s.total, each.join(" "))
    }).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_row_gives_its_largest_bend_softness_and_flags() {
        let mut row = [0f32; ROW / 4];
        (row[1], row[2], row[5], row[9], row[31]) = (0.5, 9., 0.1, -0.7, f32::NAN);
        row[0] = f32::from_bits(5);
        assert_eq!(block(&row), (0.7, 0.5, 5));
        assert_eq!(FLOATS, 29);
    }
}
