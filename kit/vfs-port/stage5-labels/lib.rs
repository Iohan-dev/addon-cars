//! Build 1.0.2.1 only. A read-only script tick probe, independent of the registrar.
use pengvin_mod::{Host, LogLevel, NativeMod, declare_mod, hooks::Natives};
use std::fmt::Write;
use std::path::Path;
use std::sync::Mutex;

const MODELS: [(&str, u64); 3] = [
    ("phoenix77gt", 0xE9B6581308773ED5),
    ("phoenix", 0x7D409A35DAD5745B),
    ("blista2", 0x2C2AED8CDC208C27),
];
const LABELS: [&str; 2] = ["vsdk_name_phoenix77gt", "vsdk_make_phoenix77gt"];
const VALID: u64 = 0xF848F103C6D37271;
const VEHICLE: u64 = 0xD21824F5CAB09D98;
const DISPLAY: u64 = 0x18E48FD30685E9FA;
const MAKE: u64 = 0xC25D404CF77FA2CD;
const EXISTS: u64 = 0x8BA6C1B45C849525;

// Vehicle Forge research/metadata_control.py:23-31, for the ASCII literals above.
fn hash32(label: &str) -> u32 {
    let mut v = 0u32;
    for b in label.bytes() {
        v = v.wrapping_add(u32::from(b));
        v = v.wrapping_add(v << 10);
        v ^= v >> 6;
    }
    v = v.wrapping_add(v << 3);
    v ^= v >> 11;
    v.wrapping_add(v << 15)
}

// All native hashes are from pengvin-runtime/src/native_catalog.rs (lines below).
fn native(n: &Natives, hash: u64, arg: u64) -> Option<u64> {
    match hash {
        VALID | VEHICLE | DISPLAY | MAKE => {}
        EXISTS if u32::try_from(arg).is_ok() => {}
        _ => return None,
    }
    if !n.exists(hash) {
        return None;
    }
    // SAFETY: only from ready script ticks. Each handler takes and returns one cell.
    // 5282,5280: u64 model -> bool in AL (vise_game.hpp:3123,3133, route/mod.rs:337-338).
    // 5947: u64 model -> zero-extended u32 label (RVA 04A82DBA..04A82DD3).
    // 6331: u64 model -> zero-extended u32 make (04A868C1..04A868CF, 04AABA64).
    // 1327: u32 hash -> bool in AL (044BDC61..044BDC6F). No pointer arguments.
    unsafe { n.call::<1>(hash, &[arg]) }.map(|v| v[0])
}

#[derive(PartialEq, Eq)]
enum Flag {
    Yes,
    No,
    Unknown,
}

impl Flag {
    fn from_cell(cell: Option<u64>) -> Self {
        match cell.map(|v| v as u8) {
            Some(1) => Self::Yes,
            Some(0) => Self::No,
            _ => Self::Unknown,
        }
    }
}

impl std::fmt::Display for Flag {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(match self {
            Self::Yes => "true",
            Self::No => "false",
            Self::Unknown => "unknown",
        })
    }
}

// Read just through the NUL, including at a page boundary. Quoted text is
// escaped so it cannot insert fake rows. Bare words are probe statuses.
fn read_text(ptr: usize, mut read: impl FnMut(usize, &mut [u8]) -> bool) -> String {
    if ptr == 0 {
        return "null".into();
    }
    let mut bytes = [0; 64];
    for i in 0..bytes.len() {
        let Some(at) = ptr.checked_add(i) else {
            return "unreadable".into();
        };
        if !read(at, &mut bytes[i..=i]) {
            return "unreadable".into();
        }
        if bytes[i] == 0 {
            return match std::str::from_utf8(&bytes[..i]) {
                Ok(value) => format!("{value:?}"),
                Err(_) => "invalid_utf8".into(),
            };
        }
    }
    "no_nul_in_64".into()
}

// This internal Win64 wrapper uses its own selector and the title's text lock.
// Verify the wrapper through its call and the locked callee's entry. PengVIn
// itself may detour CText::Get one level deeper (pengvin_menu/page.rs:861).
const RESOLVE: usize = 0x010FBF80;
const WRAPPER: &[u8] = &[
    0x48, 0x83, 0xec, 0x28, 0x41, 0x89, 0xd0, 0x89, 0xca, 0x48, 0x8d, 0x4c, 0x24, 0x20, 0x48, 0xb8,
    0, 0, 0, 0, 0xff, 0xff, 0xff, 0xff, 0x48, 0x89, 0x01, 0xe8, 0x50, 0x9d, 0xa8, 0xff,
];
const LOCKED: &[u8] = &[
    0x41, 0x57, 0x41, 0x56, 0x56, 0x57, 0x53, 0x48, 0x83, 0xec, 0x20, 0x4c, 0x8d, 0x35, 0xb6, 0xe7,
    0xfb, 0x09,
];

fn resolver(base: usize, mut read: impl FnMut(usize, &mut [u8]) -> bool) -> Option<usize> {
    let mut buf = [0; WRAPPER.len()];
    for (rva, expected) in [(RESOLVE, WRAPPER), (0x00B85CF0, LOCKED)] {
        let bytes = &mut buf[..expected.len()];
        if !read(base.checked_add(rva)?, bytes) || bytes != expected {
            return None;
        }
    }
    base.checked_add(RESOLVE)
}

fn sample(
    out: &mut String,
    call: impl Fn(u64, u64) -> Option<u64>,
    mut resolve: impl FnMut(u32) -> Result<String, u32>,
) -> Result<(), u32> {
    let mut label = |out: &mut String, source: &str, cell: Option<u64>| -> Result<(), u32> {
        let Some(hash) = cell.and_then(|v| u32::try_from(v).ok()) else {
            let _ = writeln!(out, "{source} hash=unknown exists=skipped text=skipped");
            return Ok(());
        };
        let exists = Flag::from_cell(call(EXISTS, u64::from(hash)));
        let _ = write!(out, "{source} hash=0x{hash:08X} exists={exists} text=");
        let text = if exists == Flag::Yes {
            resolve(hash)?
        } else {
            "skipped".into()
        };
        let _ = writeln!(out, "{text}");
        Ok(())
    };
    for (model, key) in MODELS {
        let valid = Flag::from_cell(call(VALID, key));
        // The vehicle predicate independently handles an absent model (05E523D1).
        let vehicle = Flag::from_cell(call(VEHICLE, key));
        let _ = writeln!(
            out,
            "model={model} key=0x{key:016X} valid={valid} vehicle={vehicle}"
        );
        if valid == Flag::Yes && vehicle == Flag::Yes {
            label(out, "  display", call(DISPLAY, key))?;
            label(out, "  make", call(MAKE, key))?;
        } else {
            out.push_str("  display=skipped make=skipped\n");
        }
    }
    // Independent of model registration, including in a stock-only control.
    for literal in LABELS {
        label(
            out,
            &format!("literal={literal}"),
            Some(u64::from(hash32(literal))),
        )?;
    }
    Ok(())
}

#[derive(Default)]
struct Run {
    first: Option<u32>,
    done: bool,
    report: String,
}

impl Run {
    fn due(&mut self, frame: u32, ready: bool) -> Option<(u8, u32)> {
        if self.done || !ready {
            return None;
        }
        let Some(first) = self.first else {
            self.first = Some(frame);
            return Some((1, 0));
        };
        let elapsed = frame.wrapping_sub(first);
        if !(600..=i32::MAX as u32).contains(&elapsed) {
            return None;
        }
        self.done = true;
        Some((2, elapsed))
    }

    fn begin(&mut self, number: u8, frame: u32, elapsed: u32, verified: bool) -> String {
        let header = format!(
            "sample={number} frame={frame} elapsed_frames={elapsed} resolver_verified={verified}"
        );
        let _ = writeln!(self.report, "{header}");
        header
    }
}

struct Labels {
    host: Host,
    run: Mutex<Run>,
}

impl NativeMod for Labels {
    fn init(host: Host) -> Result<Self, String> {
        if host.title_timestamp() != 0x6af783d4 || host.title_image_size() != 0x0b06d000 {
            return Err("Expected build 1.0.2.1".into());
        }
        if !Path::new(host.data_dir()).is_absolute() {
            return Err("Missing absolute mod data directory".into());
        }
        Ok(Self {
            host,
            run: Mutex::default(),
        })
    }

    fn tick(&self, frame: u32, _: f64, ready: bool) {
        let Ok(mut run) = self.run.try_lock() else {
            return;
        };
        if run.done || !ready {
            return;
        }
        let n = self.host.natives();
        let Some((number, elapsed)) = run.due(frame, n.on_script_thread()) else {
            return;
        };
        let mem = self.host.memory();
        let addr = resolver(self.host.title_base(), |at, buf| mem.read(at, buf));
        let header = run.begin(number, frame, elapsed, addr.is_some());
        let result = sample(
            &mut run.report,
            |hash, arg| native(&n, hash, arg),
            |hash| {
                let Some(addr) = addr else {
                    return Ok("resolver_unverified".into());
                };
                // SAFETY: checked 1.0.2.1 code, ready script thread, positive HUD check.
                // 022C9FF9..022CA018 passes (u32 hash, false) -> nullable char*.
                // 02897186..028971A6 uses strlen on the result with fallback enabled.
                // 00B85D0D..00B85D41 locks around CText::Get (page.rs:709-736).
                // SDK hooks.rs:335-337,374-378 guard both call and immediate copy.
                let ptr = unsafe { mem.call_win64(addr, &[u64::from(hash), 0]) }?;
                Ok(read_text(ptr as usize, |at, buf| mem.read(at, buf)))
            },
        );
        if let Err(signal) = result {
            // A fault could have interrupted the title while holding the text lock.
            let _ = writeln!(run.report, "fault signal={signal} probe_stopped=true");
            run.done = true;
            self.host.log(
                LogLevel::Warn,
                &format!("labels resolver fault signal={signal} probe stopped"),
            );
        }
        let path = Path::new(self.host.data_dir()).join("labels.txt");
        match std::fs::write(path, &run.report) {
            Ok(()) => self
                .host
                .log(LogLevel::Info, &format!("labels {header} wrote labels.txt")),
            Err(err) => self.host.log(
                LogLevel::Warn,
                &format!("labels {header} write failed {err}"),
            ),
        }
    }
}
declare_mod!(Labels);

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hashes_match_compiled_metadata() {
        assert_eq!(LABELS.map(hash32), [0x02D4337D, 0x238F6001]);
        assert_eq!(hash32("phoenix"), 0x831A21D5);
        assert_eq!(hash32("blista2"), 0x3DEE5EDA);
        assert_ne!(hash32("Phoenix"), hash32("phoenix"));
    }

    #[test]
    fn takes_two_ready_frames_and_retains_both_headers() {
        let mut run = Run::default();
        assert_eq!(run.due(4, false), None);
        assert_eq!(run.due(5, true), Some((1, 0)));
        run.begin(1, 5, 0, true);
        for f in [5, 4, 604] {
            assert_eq!(run.due(f, true), None);
        }
        assert_eq!(run.due(605, true), Some((2, 600)));
        run.begin(2, 605, 600, false);
        assert_eq!(run.due(1205, true), None);
        assert_eq!(
            run.report,
            concat!(
                "sample=1 frame=5 elapsed_frames=0 resolver_verified=true\n",
                "sample=2 frame=605 elapsed_frames=600 resolver_verified=false\n",
            )
        );
    }

    #[test]
    fn handles_wrap_and_defers_an_unready_second_tick() {
        let mut run = Run::default();
        assert_eq!(run.due(u32::MAX - 99, true), Some((1, 0)));
        assert_eq!(run.due(499, true), None);
        assert_eq!(run.due(500, false), None);
        assert_eq!(run.due(502, true), Some((2, 602)));
    }

    #[test]
    fn resolver_requires_both_signatures_and_readable_addresses() {
        let base = 0x140000000;
        for bad in [0, RESOLVE, 0x00B85CF0] {
            let result = resolver(base, |addr, buf| {
                let rva = addr - base;
                buf.copy_from_slice(match rva {
                    RESOLVE => WRAPPER,
                    0x00B85CF0 => LOCKED,
                    _ => panic!(),
                });
                if rva == bad {
                    buf[0] ^= 1;
                }
                true
            });
            assert_eq!(result, (bad == 0).then_some(base + RESOLVE));
        }
        assert_eq!(resolver(base, |_, _| false), None);
        assert_eq!(resolver(usize::MAX, |_, _| panic!()), None);
    }

    fn read_fixture(bytes: &[u8]) -> String {
        read_text(0x10000, |at, buf| {
            assert_eq!(buf.len(), 1);
            buf[0] = bytes[at - 0x10000];
            true
        })
    }

    #[test]
    fn text_is_bounded_and_escaped() {
        assert_eq!(read_fixture(b"\0"), "\"\"");
        assert_eq!(
            read_fixture("Café\n\"\\\0".as_bytes()),
            "\"Café\\n\\\"\\\\\""
        );
        assert_eq!(read_fixture(&[0xFF, 0]), "invalid_utf8");
        let mut bytes = [b'a'; 64];
        assert_eq!(read_fixture(&bytes), "no_nul_in_64");
        bytes[63] = 0;
        assert_eq!(read_fixture(&bytes), format!("\"{}\"", "a".repeat(63)));
    }

    #[test]
    fn text_does_not_follow_bad_pointers() {
        assert_eq!(read_text(0, |_, _| panic!()), "null");
        assert_eq!(read_text(0x10000, |_, _| false), "unreadable");
        assert_eq!(
            read_text(usize::MAX, |_, buf| {
                buf[0] = 1;
                true
            }),
            "unreadable"
        );
    }

    #[test]
    fn formats_stock_control_and_checks_literals_even_without_gt() {
        let mut out = String::new();
        let call = |op, arg| match op {
            VALID | VEHICLE => Some(u64::from(arg != MODELS[0].1)),
            DISPLAY if arg == MODELS[1].1 => Some(0x831A21D5),
            MAKE if arg == MODELS[1].1 => Some(0xA449DAD3),
            DISPLAY if arg == MODELS[2].1 => Some(0x3DEE5EDA),
            MAKE if arg == MODELS[2].1 => Some(0xF6CC87D3),
            EXISTS => Some(u64::from(matches!(arg, 0x831A21D5 | 0x238F6001))),
            _ => panic!("unexpected query {op:X} {arg:X}"),
        };
        sample(&mut out, call, |h| {
            Ok(match h {
                0x831A21D5 => read_fixture(b"Phoenix\0"),
                0x238F6001 => read_fixture(b"collision\0"),
                _ => panic!("tried to resolve a miss"),
            })
        })
        .unwrap();
        assert_eq!(
            out,
            concat!(
                "model=phoenix77gt key=0xE9B6581308773ED5 valid=false vehicle=false\n",
                "  display=skipped make=skipped\n",
                "model=phoenix key=0x7D409A35DAD5745B valid=true vehicle=true\n",
                "  display hash=0x831A21D5 exists=true text=\"Phoenix\"\n",
                "  make hash=0xA449DAD3 exists=false text=skipped\n",
                "model=blista2 key=0x2C2AED8CDC208C27 valid=true vehicle=true\n",
                "  display hash=0x3DEE5EDA exists=false text=skipped\n",
                "  make hash=0xF6CC87D3 exists=false text=skipped\n",
                "literal=vsdk_name_phoenix77gt hash=0x02D4337D exists=false text=skipped\n",
                "literal=vsdk_make_phoenix77gt hash=0x238F6001 exists=true text=\"collision\"\n",
            )
        );
    }

    #[test]
    fn unknown_or_negative_predicates_never_open_the_gate() {
        let mut out = String::new();
        sample(
            &mut out,
            |op, key| match op {
                VALID if key == MODELS[0].1 => None,
                VALID if key == MODELS[1].1 => Some(0x102),
                VALID => Some(0x101),
                VEHICLE => Some(u64::from(key != MODELS[2].1)),
                EXISTS => None,
                _ => panic!("model gate failed"),
            },
            |_| panic!(),
        )
        .unwrap();
        assert_eq!(out.matches("valid=unknown vehicle=true").count(), 2);
        assert!(out.contains("valid=true vehicle=false"));
        assert_eq!(out.matches("display=skipped").count(), 3);
        assert_eq!(out.matches("exists=unknown text=skipped").count(), 2);
    }

    #[test]
    fn failed_or_wide_returns_are_never_used_as_hashes() {
        let mut out = String::new();
        sample(
            &mut out,
            |op, arg| match op {
                VALID | VEHICLE => Some(1),
                DISPLAY => Some(0x1_02D4337D),
                MAKE => None,
                EXISTS if matches!(arg, 0x02D4337D | 0x238F6001) => Some(0),
                _ => panic!(),
            },
            |_| panic!(),
        )
        .unwrap();
        assert_eq!(
            out.matches("hash=unknown exists=skipped text=skipped")
                .count(),
            6
        );
        assert_eq!(out.matches("exists=false").count(), 2);
    }

    #[test]
    fn guarded_resolution_fault_stops_queries_immediately() {
        let mut out = String::new();
        let result = sample(
            &mut out,
            |op, arg| match op {
                VALID | VEHICLE => Some(1),
                DISPLAY if arg == MODELS[0].1 => Some(0x02D4337D),
                EXISTS if arg == 0x02D4337D => Some(1),
                _ => panic!("call after fault"),
            },
            |_| Err(11),
        );
        assert_eq!(result, Err(11));
        assert!(out.ends_with("display hash=0x02D4337D exists=true text="));
    }
}
