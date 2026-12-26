//! Test only: another street group entry of `data.rpf`, in memory. Allowed by the user on 24 Dec 2026 for this one entry, in the
//! isolated test profile: it only works when PHOENIX_STREETS names a file made by `vehicle-research/tools/streets.py`, which no
//! installed profile sets. As with the vehicle metadata, the stock entry's SHA-256 must match first, and no file is written.
use pengvin_mod::{Host, events::ReadInfo};
use std::os::unix::fs::FileExt;

const OFFSET: u64 = 0x1acb_d000;
const STORED: usize = 69_520;
const DATA_SIZE: u64 = 481_544_304;
const STOCK: &str = "e1aa4747074689e48a56cbf3125afb94b228e4c2ea83413ecc23dc8edb4bbabe";

/// None: not asked for. The text goes to the init report.
pub fn install(host: &Host) -> Option<Result<String, String>> {
    let path = std::env::var("PHOENIX_STREETS").ok().filter(|p| !p.is_empty())?;
    Some((|| {
        let body = std::fs::read(&path).map_err(|e| format!("{path}: {e}"))?;
        if body.len() != STORED {
            return Err(format!("{} bytes instead of {STORED}", body.len()));
        }
        let cfg = std::fs::read_to_string(std::path::Path::new(host.mod_dir()).join("addon.cfg")).map_err(|e| format!("addon.cfg: {e}"))?;
        let data = std::path::Path::new(&super::parse_config(&cfg)?.0).with_file_name("data.rpf");
        let file = std::fs::File::open(&data).map_err(|e| format!("data.rpf: {e}"))?;
        if file.metadata().map_err(|e| e.to_string())?.len() != DATA_SIZE {
            return Err("data.rpf size differs from 1.0.2.1".into());
        }
        let mut stock = vec![0u8; STORED];
        file.read_exact_at(&mut stock, OFFSET).map_err(|e| format!("data.rpf read: {e}"))?;
        if super::sha_hex(&stock) != STOCK {
            return Err("stock street groups differ; refusing to override".into());
        }
        match host.world().register_vfs_override("data.rpf", OFFSET, &body) {
            Some(h) if h != 0 => {
                let _ = OURS.set((stock, body.clone()));
                Ok(format!("override={h} sha256={}", super::sha_hex(&body)))
            }
            _ => Err("no override".into()),
        }
    })())
}

/// The checked stock entry and ours. The title takes this entry with a plain file read, which the override above does not cover.
static OURS: std::sync::OnceLock<(Vec<u8>, Vec<u8>)> = std::sync::OnceLock::new();

/// Puts our bytes over the entry's part of a read that starts at `at` in the archive. Only if exactly the stock bytes stand there.
fn swap(at: u64, out: &mut [u8], stock: &[u8], ours: &[u8]) -> Option<usize> {
    let (from, to) = (at.max(OFFSET), (at + out.len() as u64).min(OFFSET + stock.len() as u64));
    if from >= to {
        return None;
    }
    let (o, e) = ((from - at) as usize..(to - at) as usize, (from - OFFSET) as usize..(to - OFFSET) as usize);
    if out[o.clone()] != stock[e.clone()] {
        return Some(0);
    }
    out[o].copy_from_slice(&ours[e.clone()]);
    Some(e.len())
}

/// What the title reads of the entry, and ours in its place for plain file reads: the first reads that touch it, and all reads of the archive.
pub const TOKEN: u64 = 0x6461_7461;
static READS: std::sync::Mutex<(u64, u64, u64, Vec<String>)> = std::sync::Mutex::new((0, 0, 0, Vec::new()));

pub fn opened() {
    if let Ok(mut r) = READS.lock() {
        r.0 += 1;
    }
}

/// # Safety
/// `out` holds `filled` bytes lent for this call.
pub unsafe fn read(read: &ReadInfo, out: *mut u8, filled: usize) {
    let Ok(mut r) = READS.lock() else { return };
    r.1 += 1;
    let end = read.offset + read.source_size.max(1);
    if read.offset < OFFSET + STORED as u64 && end > OFFSET {
        r.2 += 1;
        let mut ours = 0;
        if read.path_kind == pengvin_mod::events::PATH_READFILE && read.compression == 0 && !out.is_null() && let Some((stock, body)) = OURS.get() {
            ours = swap(read.offset, unsafe { std::slice::from_raw_parts_mut(out, filled) }, stock, body).unwrap_or(0);
        }
        if r.3.len() < 60 {
            let sha = if out.is_null() || filled == 0 { String::from("-") } else { super::sha_hex(unsafe { std::slice::from_raw_parts(out, filled.min(1 << 21)) }) };
            r.3.push(format!("street read path={} packed={} at={} bytes={} into={} filled={filled} ours={ours} sha256={}",
                read.path_kind, read.compression, read.offset as i64 - OFFSET as i64, read.source_size, read.destination_size, &sha[..sha.len().min(16)]));
        }
    }
}

/// New lines since the last call, and the totals (opened, reads, reads of the entry).
pub fn news() -> (Vec<String>, [u64; 3]) {
    READS.lock().map(|mut r| (std::mem::take(&mut r.3), [r.0, r.1, r.2])).unwrap_or_default()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn swaps_only_the_entry_and_only_over_stock_bytes() {
        let (stock, ours) = (vec![1u8; 100], vec![2u8; 100]);
        let mut all = vec![9u8; 120];
        all[10..110].fill(1);
        assert_eq!(swap(OFFSET - 10, &mut all, &stock, &ours), Some(100));
        assert!(all[..10].iter().chain(&all[110..]).all(|&b| b == 9) && all[10..110].iter().all(|&b| b == 2));
        // The title reads it in two pieces, the second one longer than what is left.
        let mut tail = vec![1u8; 40];
        tail[30..].fill(7);
        assert_eq!(swap(OFFSET + 70, &mut tail, &stock, &ours), Some(30));
        assert!(tail[..30].iter().all(|&b| b == 2) && tail[30..].iter().all(|&b| b == 7));
        let mut other = vec![3u8; 50];
        assert_eq!(swap(OFFSET, &mut other, &stock, &ours), Some(0));
        assert_eq!(other, vec![3u8; 50]);
        assert_eq!(swap(OFFSET + 100, &mut other, &stock, &ours), None);
        assert_eq!(swap(0, &mut other, &stock, &ours), None);
    }
}
