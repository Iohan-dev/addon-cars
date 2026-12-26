//! Passive model eligibility audit for an offline PengVIn story profile.
use pengvin_mod::{Host, LogLevel, NativeMod, config::ConfigId, declare_mod};
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, Ordering};
include!(concat!(env!("PHOENIX_BUILD"), "/models.rs"));

const VALID: u64 = 0xF848_F103_C6D3_7271;
const VEHICLE: u64 = 0xD218_24F5_CAB0_9D98;
const LOADED: u64 = 0x622A_2E49_ED7C_4747;
const DIMENSIONS: u64 = 0x2FAB_5818_2347_222A;

// The title writes a packed float vector into each aligned output pointer.
// Extra room follows the PengVIn GPS HUD convention. Unwritten lanes stay NaN.
#[repr(C, align(16))]
struct BoundsVector([f32; 8]);

fn predicate(cell: u64) -> bool {
    cell as u8 != 0
}

fn bounds(
    name: &str,
    status: &str,
    loaded: impl FnOnce() -> Option<bool>,
    measure: impl FnOnce(&mut BoundsVector, &mut BoundsVector) -> bool,
) -> String {
    if status != "vehicle" || !matches!(name, "phoenix" | "phoenix77gt" | "deviant") {
        return "skipped,,,".into();
    }
    match loaded() {
        None => return "unknown,,,".into(),
        Some(false) => return "unloaded,,,".into(),
        Some(true) => {}
    }
    let mut lo = BoundsVector([f32::NAN; 8]);
    let mut hi = BoundsVector([f32::NAN; 8]);
    if !measure(&mut lo, &mut hi) {
        return "unknown,,,".into();
    }
    let size: [f32; 3] = std::array::from_fn(|i| hi.0[i] - lo.0[i]);
    if size
        .iter()
        .any(|&v| !v.is_finite() || v <= 0.01 || v > 30.0)
    {
        return "invalid,,,".into();
    }
    format!("measured,{:.5},{:.5},{:.5}", size[0], size[1], size[2])
}

struct Scan {
    next: usize,
    report: String,
}

struct Audit {
    host: Host,
    requested: AtomicBool,
    scan: Mutex<Option<Scan>>,
    automatic: Option<std::sync::atomic::AtomicU32>,
}

unsafe extern "C" fn request(user: usize, _: ConfigId) {
    // SAFETY: PengVIn holds this stable pointer for the registered button's lifetime.
    if let Some(audit) = unsafe { (user as *const Audit).as_ref() } {
        audit.requested.store(true, Ordering::Release);
    }
}

fn classify(mut get: impl FnMut(u64) -> Option<bool>) -> &'static str {
    match get(VALID) {
        None => "unknown",
        Some(false) => "absent",
        Some(true) => match get(VEHICLE) {
            None => "unknown",
            Some(false) => "other",
            Some(true) => "vehicle",
        },
    }
}

impl NativeMod for Audit {
    fn init(host: Host) -> Result<Self, String> {
        if host.title_timestamp() != 0x6AF7_83D4 || host.title_image_size() != 0x0B06_D000 {
            return Err("Unrecognized build. Phoenix audit requires 1.0.2.1".into());
        }
        // Only the one-shot isolated test harness supplies its fresh data path.
        let automatic = std::env::var("PHOENIX_SCAN_DIR")
            .ok()
            .filter(|path| {
                std::path::Path::new(path).is_absolute()
                    && std::path::Path::new(path) == std::path::Path::new(host.data_dir())
            })
            .map(|_| std::sync::atomic::AtomicU32::new(0));
        if automatic.is_some() {
            host.log(LogLevel::Info, "Phoenix isolated baseline armed");
        }
        Ok(Self {
            host,
            automatic,
            requested: AtomicBool::new(false),
            scan: Mutex::new(None),
        })
    }

    fn register(&self, host: Host) -> Result<(), String> {
        host.config().register_button(
            "scan", "Check Phoenix GT models",
            "Return to story mode to check stock models and the proposed GT. No spawns or purchases.",
            request, std::ptr::from_ref(self) as usize,
        ).ok_or("Cannot register scan button")?;
        Ok(())
    }

    fn tick(&self, _frame: u32, _dt: f64, ready: bool) {
        let Ok(mut state) = self.scan.try_lock() else {
            return;
        };
        if !ready {
            if let Some(ticks) = &self.automatic {
                ticks.store(0, Ordering::Relaxed);
            }
            *state = None;
            return;
        }
        if let Some(ticks) = &self.automatic {
            let tick = ticks.fetch_add(1, Ordering::Relaxed);
            if tick == 50 || tick == 195 || (tick >= 370 && tick % 150 == 0) {
                self.requested.store(true, Ordering::Release);
            }
        }
        if self.requested.swap(false, Ordering::AcqRel) {
            *state = Some(Scan {
                next: 0,
                report: "model,id,status,bounds,span_x,span_y,span_z\n".into(),
            });
        }
        let Some(scan) = state.as_mut() else { return };
        let n = self.host.natives();
        if !n.on_script_thread() || !n.exists(VALID) || !n.exists(VEHICLE) {
            self.host.log(
                LogLevel::Warn,
                "Script thread or model predicates unavailable",
            );
            self.host
                .toast("Model checks unavailable. No report written.", 4000);
            *state = None;
            return;
        }
        // Bound per-frame cost. No model requests, patches or vehicle state changes.
        for _ in 0..4 {
            let (model, key) = MODELS[scan.next];
            let status = classify(|hash| {
                // SAFETY: both streaming predicates take one u64 model key on the script thread.
                unsafe { n.call::<1>(hash, &[key]) }.map(|v| predicate(v[0]))
            });
            let spans = bounds(
                model,
                status,
                || {
                    if !n.exists(LOADED) || !n.exists(DIMENSIONS) {
                        return None;
                    }
                    // SAFETY: synchronous one-key streaming query on the script thread.
                    unsafe { n.call::<1>(LOADED, &[key]) }.map(|v| predicate(v[0]))
                },
                |lo, hi| {
                    // SAFETY: build-guarded, synchronous script-thread call for a loaded
                    // model. Both exclusive aligned buffers live through the whole call.
                    unsafe {
                        n.call_void(
                            DIMENSIONS,
                            &[
                                key,
                                std::ptr::from_mut(lo) as u64,
                                std::ptr::from_mut(hi) as u64,
                            ],
                        )
                    }
                },
            );
            scan.report
                .push_str(&format!("{model},0x{key:016X},{status},{spans}\n"));
            scan.next += 1;
            if scan.next == MODELS.len() {
                let dir = std::path::Path::new(self.host.data_dir());
                let stamp = std::time::SystemTime::now()
                    .duration_since(std::time::UNIX_EPOCH)
                    .unwrap_or_default()
                    .as_nanos();
                let out = dir.join(format!("phoenix-{stamp}.csv"));
                if !dir.is_absolute() || std::fs::write(&out, &scan.report).is_err() {
                    self.host.toast("Could not save the Phoenix report", 4000);
                } else {
                    self.host
                        .log(LogLevel::Info, &format!("Report {}", out.display()));
                    self.host
                        .toast(&format!("Phoenix GT model check: {status}"), 4000);
                }
                *state = None;
                return;
            }
        }
    }
}

declare_mod!(Audit);

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reports_only_loaded_reference_cars() {
        assert!(!predicate(0xffff_ff00));
        assert!(predicate(0xff01));
        for (name, status) in [
            ("phoenix77gt", "absent"),
            ("phoenix", "unknown"),
            ("blista2", "vehicle"),
        ] {
            assert_eq!(
                bounds(name, status, || panic!(), |_, _| panic!()),
                "skipped,,,"
            );
        }
        assert_eq!(
            bounds("deviant", "vehicle", || Some(false), |_, _| panic!()),
            "unloaded,,,"
        );
        assert_eq!(
            bounds("phoenix", "vehicle", || None, |_, _| panic!()),
            "unknown,,,"
        );
        assert_eq!(
            bounds("phoenix", "vehicle", || Some(true), |_, _| false),
            "unknown,,,"
        );
        assert_eq!(
            bounds("phoenix", "vehicle", || Some(true), |_, _| true),
            "invalid,,,"
        );
    }

    #[test]
    fn bounds_reject_partial_or_inverted_results() {
        for (z, expected) in [
            (0.75, "measured,2.00000,4.00000,1.25000"),
            (f32::NAN, "invalid,,,"),
            (-1.0, "invalid,,,"),
            (31.0, "invalid,,,"),
        ] {
            let result = bounds(
                "phoenix77gt",
                "vehicle",
                || Some(true),
                |lo, hi| {
                    assert_eq!(std::ptr::from_mut(lo) as usize % 16, 0);
                    assert_eq!(std::ptr::from_mut(hi) as usize % 16, 0);
                    lo.0[..3].copy_from_slice(&[-1., -2., -0.5]);
                    hi.0[..3].copy_from_slice(&[1., 2., z]);
                    true
                },
            );
            assert_eq!(result, expected);
        }
    }
    #[test]
    fn failed_calls_never_count_as_absence() {
        assert_eq!(classify(|_| None), "unknown");
        assert_eq!(classify(|h| (h == VALID).then_some(true)), "unknown");
        assert_eq!(classify(|h| Some(h == VALID)), "other");
        assert_eq!(classify(|_| Some(true)), "vehicle");
        assert_eq!(
            classify(|h| {
                assert_eq!(h, VALID);
                Some(false)
            }),
            "absent"
        );
    }
    #[test]
    fn last_model_is_gt() {
        assert_eq!(MODELS.last(), Some(&("phoenix77gt", 0xE9B6581308773ED5)));
    }
}
