// SPDX-License-Identifier: GPL-3.0-only
// Read-only: lists and extracts entries of a stock RPF9 archive.
#![allow(dead_code)]
#[path = "../../../forge/compiler/texture_dictionary/src/gamecipher.rs"]
mod gamecipher;
#[path = "../../../forge/compiler/texture_dictionary/src/gameexe.rs"]
mod gameexe;
#[path = "../../../forge/compiler/texture_dictionary/src/rpf9toc.rs"]
mod rpf9toc;
// The cipher checks the title fingerprint pinned by the helper.
mod stock_changeset {
    pub const TITLE_SHA256: &str =
        "e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993";
}

use anyhow::{bail, Context, Result};
use std::{env, fs::File, io::BufReader, path::Path};

/// A stored resource unpacked: 16 bytes of header, then zlib streams, each starting at a multiple of 16.
fn resource<R: std::io::Read + std::io::Seek>(cipher: &mut dyn rpf9toc::ArchiveCipher, f: &mut R, base: u64, e: &rpf9toc::FileEntry) -> Result<Vec<u8>> {
    use std::io::{Read, SeekFrom};
    let mut b = vec![0u8; e.stored as usize];
    f.seek(SeekFrom::Start(base + e.offset))?;
    f.read_exact(&mut b)?;
    if let Some(rec) = &e.crypto {
        rpf9toc::decrypt_stored(cipher, &mut b, e.data_start(), rec)?;
    }
    let (mut at, mut out) = (16, Vec::new());
    while at < b.len() && b[at] == 0x78 {
        let mut d = flate2::bufread::ZlibDecoder::new(&b[at..]);
        if d.read_to_end(&mut out).is_err() { break }
        at = (at + d.total_in() as usize + 15) & !15;
    }
    Ok(out)
}

/// Any other file unpacked. Some (the item database) are plain deflate without the zlib header the shared reader expects.
fn file<R: std::io::Read + std::io::Seek>(cipher: &mut dyn rpf9toc::ArchiveCipher, f: &mut R, base: u64, e: &rpf9toc::FileEntry) -> Result<Vec<u8>> {
    use std::io::{Read, SeekFrom};
    let first = match rpf9toc::read_file(cipher, f, base, e) { Ok((data, _)) => return Ok(data), Err(x) => x };
    let mut b = vec![0u8; e.stored as usize];
    f.seek(SeekFrom::Start(base + e.offset))?;
    f.read_exact(&mut b)?;
    if let Some(rec) = &e.crypto {
        rpf9toc::decrypt_stored(cipher, &mut b, e.data_start(), rec)?;
    }
    let mut out = Vec::new();
    match flate2::bufread::DeflateDecoder::new(&b[..]).read_to_end(&mut out) {
        Ok(_) if out.len() as u64 == e.unpacked as u64 => Ok(out),
        _ => Err(first),
    }
}

fn main() -> Result<()> {
    let a: Vec<String> = env::args().skip(1).collect();
    if a.len() < 4 {
        bail!("usage: rtread <title.exe> <archive.rpf> <base> list | rtread <title.exe> <archive.rpf> <base> dump <row> <out>");
    }
    let base = u64::from_str_radix(a[2].trim_start_matches("0x"), 16)?;
    let mut f = BufReader::new(File::open(&a[1]).with_context(|| a[1].clone())?);
    let mut cipher = gamecipher::open(Path::new(&a[0]))?;
    let toc = rpf9toc::open_toc(cipher.as_mut(), &mut f, base)?;
    match a[3].as_str() {
        "list" => {
            println!("rows {}", toc.rows);
            for (i, c) in toc.columns.iter().enumerate() {
                println!("col {i} {:016x} count {} size {} flags {}", c.hash, c.count, c.elem_size, c.flags);
            }
            let files = toc.files()?;
            for e in &files {
                let mut cells = String::new();
                for (i, c) in toc.columns.iter().enumerate() {
                    if c.elem_size == 8 {
                        if let Some(v) = toc.index(i, e.row).and_then(|j| toc.cell(i, j)) {
                            cells += &format!(" c{i}={:016x}", u64::from_le_bytes(v.try_into().unwrap()));
                        }
                    }
                }
                println!(
                    "row {} off {:#x} stored {} unpacked {} flags {:#x} res {:?} crypt {}{}",
                    e.row, e.offset, e.stored, e.unpacked, e.flags,
                    e.resource.map(|(q, t)| (format!("{q:#x}"), t)), e.crypto.is_some(), cells
                );
            }
        }
        "dump" => {
            let row: u32 = a[4].parse()?;
            let e = toc.files()?.into_iter().find(|e| e.row == row).context("no such row")?;
            let data = if e.resource.is_some() { resource(cipher.as_mut(), &mut f, base, &e)? } else { file(cipher.as_mut(), &mut f, base, &e)? };
            std::fs::write(&a[5], &data)?;
            println!("row {row} -> {} bytes", data.len());
        }
        "dumpall" => {
            // Every file of the archive, as <row>.bin in a private folder; rows that fail are named.
            let files = toc.files()?;
            for e in &files {
                match file(cipher.as_mut(), &mut f, base, e) {
                    Ok(data) => std::fs::write(Path::new(&a[4]).join(format!("{}.bin", e.row)), &data)?,
                    Err(x) => println!("row {} {x:#}", e.row),
                }
            }
            println!("{} rows", files.len());
        }
        "find" => {
            // Every nested archive of this one: print rows whose name (8-byte column 73bc...) matches.
            let want: Vec<u64> = a[4..].iter().map(|h| u64::from_str_radix(h, 16)).collect::<Result<_, _>>()?;
            let name_col = |t: &rpf9toc::Toc| t.column(0x73bc_b72d_ce74_f11f);
            let top = toc.files()?;
            let tc = name_col(&toc).context("no name column")?;
            for e in &top {
                let outer = toc.index(tc, e.row).and_then(|j| toc.cell(tc, j)).map(|v| u64::from_le_bytes(v.try_into().unwrap()));
                let Ok(inner) = rpf9toc::open_toc(cipher.as_mut(), &mut f, base + e.offset) else { continue };
                let Some(ic) = name_col(&inner) else { continue };
                for x in inner.files()? {
                    let Some(v) = inner.index(ic, x.row).and_then(|j| inner.cell(ic, j)) else { continue };
                    let name = u64::from_le_bytes(v.try_into().unwrap());
                    if want.contains(&name) {
                        println!("archive {:016x} base {:#x} row {} name {name:016x} off {:#x} stored {} unpacked {} res {:?}",
                                 outer.unwrap_or(0), base + e.offset, x.row, x.offset, x.stored, x.unpacked,
                                 x.resource.map(|(q, t)| (format!("{q:#x}"), t)));
                    }
                }
            }
        }
        "at" => {
            // Which entry of which nested archive covers these absolute offsets.
            let want: Vec<u64> = a[4..].iter().map(|v| v.parse()).collect::<Result<_, _>>()?;
            for e in &toc.files()? {
                let Ok(inner) = rpf9toc::open_toc(cipher.as_mut(), &mut f, base + e.offset) else { continue };
                for x in inner.files()? {
                    let start = base + e.offset + x.offset;
                    if !want.iter().any(|w| (start..start + x.stored as u64).contains(w)) { continue }
                    let mut cells = String::new();
                    for (i, c) in inner.columns.iter().enumerate() {
                        if let Some(v) = inner.index(i, x.row).and_then(|j| inner.cell(i, j)) {
                            cells += &format!(" {:016x}/{}={}", c.hash, c.elem_size, v.iter().rev().map(|b| format!("{b:02x}")).collect::<String>());
                        }
                    }
                    println!("base {:#x} row {} start {start} stored {} unpacked {} res {:?}{cells}", base + e.offset, x.row, x.stored, x.unpacked, x.resource);
                }
            }
        }
        "grep" => {
            // Files up to 32 MB, resources included, also in nested archives, that contain these 32-bit hashes (aligned to 4). Grouped by hash.
            let want: Vec<u32> = a[4..].iter().map(|h| u32::from_str_radix(h, 16)).collect::<Result<_, _>>()?;
            // RTREAD_TYPE=11: only resources of this type.
            let only = env::var("RTREAD_TYPE").ok();
            let mut tocs = vec![(base, toc)];
            while let Some((at, t)) = tocs.pop() {
                for e in &t.files()? {
                    if e.resource.is_none() {
                        if let Ok(inner) = rpf9toc::open_toc(cipher.as_mut(), &mut f, at + e.offset) {
                            tocs.push((at + e.offset, inner));
                            continue;
                        }
                    }
                    if e.unpacked > 32 << 20 { continue }
                    if only.is_some() && e.resource.map(|r| r.1.to_string()) != only { continue }
                    let data = if e.resource.is_some() { resource(cipher.as_mut(), &mut f, at, e)? }
                        else if let Ok(data) = file(cipher.as_mut(), &mut f, at, e) { data } else { continue };
                    let mut n = vec![0; want.len()];
                    for w in data.chunks_exact(4) {
                        let v = u32::from_le_bytes(w.try_into().unwrap());
                        if let Some(i) = want.iter().position(|x| *x == v) { n[i] += 1 }
                    }
                    if n.iter().any(|x| *x > 0) {
                        println!("base {at:#x} row {} unpacked {} res {:?} counts {n:?}", e.row, e.unpacked, e.resource.map(|(q, t)| (format!("{q:#x}"), t)));
                    }
                }
            }
        }
        "toc" => {
            // The decrypted table of contents, with where its sections and columns start.
            std::fs::write(&a[4], &toc.raw)?;
            println!("rows {} index width {} sections {:x?}", toc.rows, toc.index_width, toc.sections);
            for c in &toc.columns { println!("column {:016x} count {} size {} flags {} at {:#x}", c.hash, c.count, c.elem_size, c.flags, c.offset); }
        }
        "names" => {
            // Any 8-byte column, archives nested to any depth: rows that hold one of these 64-bit hashes.
            let want: Vec<u64> = a[4..].iter().map(|h| u64::from_str_radix(h, 16)).collect::<Result<_, _>>()?;
            let mut tocs = vec![(base, toc)];
            while let Some((at, t)) = tocs.pop() {
                for e in &t.files()? {
                    if e.resource.is_none() {
                        if let Ok(inner) = rpf9toc::open_toc(cipher.as_mut(), &mut f, at + e.offset) { tocs.push((at + e.offset, inner)); }
                    }
                    for (i, c) in t.columns.iter().enumerate().filter(|(_, c)| c.elem_size == 8) {
                        let Some(v) = t.index(i, e.row).and_then(|j| t.cell(i, j)) else { continue };
                        let v = u64::from_le_bytes(v.try_into().unwrap());
                        if want.contains(&v) || want.contains(&v.swap_bytes()) {
                            println!("base {at:#x} row {} column {:016x} {v:016x} stored {} unpacked {} res {:?}", e.row, c.hash, e.stored, e.unpacked, e.resource.map(|(q, t)| (format!("{q:#x}"), t)));
                        }
                    }
                }
            }
        }
        "types" => {
            // How many resources of each type every nested archive holds.
            for e in &toc.files()? {
                let Ok(inner) = rpf9toc::open_toc(cipher.as_mut(), &mut f, base + e.offset) else { continue };
                let mut n = std::collections::BTreeMap::new();
                for x in inner.files()? {
                    let c: &mut (u32, u64) = n.entry(x.resource.map(|r| r.1)).or_default();
                    c.0 += 1; c.1 += x.stored as u64;
                }
                println!("base {:#x} {n:?}", base + e.offset);
            }
        }
        "sizes" => {
            // Every resource of one type in the nested archives, with its unpacked size.
            let want: u32 = a[4].parse()?;
            for e in &toc.files()? {
                let Ok(inner) = rpf9toc::open_toc(cipher.as_mut(), &mut f, base + e.offset) else { continue };
                for x in inner.files()?.iter().filter(|x| x.resource.map(|r| u32::from(r.1)) == Some(want)) {
                    println!("{} base {:#x} row {} stored {}", x.unpacked, base + e.offset, x.row, x.stored);
                }
            }
        }
        "raw" => {
            // The stored bytes, decrypted but not unpacked.
            use std::io::{Read, Seek, SeekFrom};
            let row: u32 = a[4].parse()?;
            let e = toc.files()?.into_iter().find(|e| e.row == row).context("no such row")?;
            let mut stored = vec![0u8; e.stored as usize];
            f.seek(SeekFrom::Start(base + e.offset))?;
            f.read_exact(&mut stored)?;
            if let Some(rec) = &e.crypto {
                rpf9toc::decrypt_stored(cipher.as_mut(), &mut stored, e.data_start(), rec)?;
            }
            std::fs::write(&a[5], &stored)?;
            println!("row {row} -> {} stored bytes, crypt {}", stored.len(), e.crypto.is_some());
        }
        _ => bail!("unknown command"),
    }
    Ok(())
}
