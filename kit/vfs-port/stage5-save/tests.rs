use super::*;
use std::cell::{Cell, RefCell};

const PED: Handle = [1, 11];
const CAR: Handle = [2, 22];
const SPOT: Point = [BEACH[0], BEACH[1] + 6., BEACH[2]];

struct World {
    at: Point,
    spot: Point,
    heading: f32,
    nearest: Handle,
    riding: Handle,
    last: Handle,
    driver: Handle,
    key: u64,
    clock: u32,
    yes: Vec<u64>,
    missing: u64,
    fail: u64,
    calls: Vec<(u64, Vec<u64>, usize)>,
}

impl Default for World {
    fn default() -> Self {
        Self {
            at: BEACH,
            spot: SPOT,
            heading: 0.,
            nearest: NONE,
            riding: NONE,
            last: NONE,
            driver: NONE,
            key: GT,
            clock: 123,
            yes: vec![
                EXISTS, VALID, VEHICLE, COLLISION, ENABLED, REQUEST, FADED_IN, GAMEPLAY,
            ],
            missing: 0,
            fail: 0,
            calls: vec![],
        }
    }
}

thread_local! { static WORLD: RefCell<World> = RefCell::new(World::default()); }
fn edit<T>(f: impl FnOnce(&mut World) -> T) -> T {
    WORLD.with_borrow_mut(f)
}
fn flag(hash: u64, on: bool) {
    edit(|w| {
        w.yes.retain(|h| *h != hash);
        if on {
            w.yes.push(hash);
        }
    });
}
fn count(hash: u64) -> usize {
    edit(|w| w.calls.iter().filter(|c| c.0 == hash).count())
}

fn fixture() -> Natives {
    unsafe extern "C" fn resolve(_: Utf8) -> u64 {
        0
    }
    extern "C" fn exists(hash: u64) -> bool {
        edit(|w| w.missing != hash)
    }
    extern "C" fn on_script_thread() -> bool {
        true
    }
    extern "C" fn script_thread() -> usize {
        1
    }
    unsafe extern "C" fn invoke(
        hash: u64,
        args: *const u64,
        len: usize,
        out: *mut u64,
        cap: usize,
    ) -> bool {
        // SAFETY: the SDK passes a borrowed slice, including for empty input (hooks.rs:615-624,640-641).
        let args = unsafe { std::slice::from_raw_parts(args, len) };
        edit(|w| {
            w.calls.push((hash, args.to_vec(), cap));
            if w.fail == hash {
                return false;
            }
            let result = match hash {
                PLAYER => PED,
                COORDS if args.starts_with(&CAR) => pack(w.spot),
                COORDS => pack(w.at),
                HEADING => [w.heading.to_bits() as u64, 0],
                CLOSEST => w.nearest,
                RIDING => w.riding,
                LAST => w.last,
                OCCUPANT => w.driver,
                MODEL => [w.key, 0],
                TIMER => [w.clock as u64, 0],
                SEAT => NONE,
                _ => [0x100 | w.yes.contains(&hash) as u64, 0],
            };
            if cap > 2 {
                return false;
            }
            if cap > 0 {
                // SAFETY: the SDK supplied cap writable cells distinct from result (hooks.rs:631-633).
                unsafe { std::ptr::copy_nonoverlapping(result.as_ptr(), out, cap) };
            }
            true
        })
    }
    WORLD.replace(World::default());
    Natives::new(pengvin_mod::hooks::NativesApi {
        resolve,
        exists,
        on_script_thread,
        script_thread,
        invoke,
    })
}

#[derive(Default)]
struct Bus {
    log: RefCell<Vec<String>>,
    sent: RefCell<Vec<String>>,
    ack: Cell<Option<bool>>,
    commits: Cell<u64>,
}

impl Events for Bus {
    fn line(&self, s: &str) -> Result<()> {
        self.log.borrow_mut().push(s.into());
        Ok(())
    }
    fn spawn(&self, s: &str) -> Result<()> {
        self.sent.borrow_mut().push(s.into());
        Ok(())
    }
    fn acknowledged(&self) -> Result<bool> {
        match self.ack.get() {
            None => Ok(false),
            Some(true) => Ok(true),
            Some(false) => Err("spawn_rejected"),
        }
    }
    fn commits(&self) -> u64 {
        self.commits.get()
    }
}

fn tick(run: &mut Run, n: &Natives, io: &Bus, ms: u64) -> Result<()> {
    run.step(Duration::from_millis(ms), ms as u32, Some(n), io)
}

fn settled(n: &Natives, io: &Bus) -> Run {
    let mut run = Run::new(Mode::Make);
    for ms in 0..100 {
        tick(&mut run, n, io, ms).unwrap();
    }
    assert_eq!(count(CLOSEST), 0);
    for i in 0..SETTLE as u64 {
        tick(&mut run, n, io, 25000 + i * 15).unwrap();
    }
    assert_eq!(run.phase, Phase::Spawn(SPOT));
    assert_eq!(
        io.sent.borrow().as_slice(),
        ["0xe9b6581308773ed5 2201.7 1553.74 2.58 0"]
    );
    run
}

fn seated(n: &Natives, io: &Bus) -> Run {
    let mut run = settled(n, io);
    edit(|w| w.nearest = CAR);
    tick(&mut run, n, io, 26000).unwrap();
    assert_eq!(count(SEAT), 0);
    io.ack.set(Some(true));
    tick(&mut run, n, io, 26020).unwrap();
    tick(&mut run, n, io, 26040).unwrap();
    assert_eq!(run.phase, Phase::Board(CAR));
    edit(|w| {
        w.riding = CAR;
        w.driver = PED;
        w.at = SPOT;
    });
    tick(&mut run, n, io, 26060).unwrap();
    assert!(matches!(run.phase, Phase::Hold { .. }));
    run
}

#[test]
fn exact_mode_and_path_only() {
    assert_eq!(Mode::parse(Some("make")), Ok(Mode::Make));
    assert_eq!(Mode::parse(Some("load")), Ok(Mode::Load));
    for raw in [None, Some(""), Some("Make"), Some("load "), Some("other")] {
        assert!(Mode::parse(raw).is_err());
    }
    assert!(armed(Some("/scratch/data"), "/scratch/data"));
    for dir in [
        None,
        Some(""),
        Some("/different"),
        Some("/scratch/data/"),
        Some("/scratch/./data"),
    ] {
        assert!(!armed(dir, "/scratch/data"));
    }
    assert!(!armed(Some("data"), "data"));
}

#[test]
fn geometry_and_finite_values() {
    let n = fixture();
    assert_eq!(pack([1., -2., 3.]), [0xc00000003f800000, 0x40400000]);
    let read = || Sample::read(&n, PED);
    assert_eq!(read().unwrap().at, BEACH);
    assert!(read().unwrap().at_beach(&n).unwrap());
    for at in [[0.; 3], [f32::NAN, 0., 1.], [1., f32::INFINITY, 2.]] {
        edit(|w| w.at = at);
        assert!(read().is_err());
    }
    for at in [[BEACH[0] + 4.01, BEACH[1], 2.], [BEACH[0], BEACH[1], 6.]] {
        edit(|w| w.at = at);
        assert!(!read().unwrap().at_beach(&n).unwrap());
    }
    edit(|w| {
        w.at = BEACH;
        w.heading = f32::NAN;
    });
    assert_eq!(clear_spot(&n, &read().unwrap()), Err("bad_heading"));
}

#[test]
fn settlement_is_consecutive_and_requires_a_clear_spot() {
    let (n, io) = (fixture(), Bus::default());
    let mut run = Run::new(Mode::Make);
    tick(&mut run, &n, &io, 0).unwrap();
    for h in [TELEPORT, LOADING, COLLISION] {
        run.phase = Phase::Settle(64);
        flag(h, h != COLLISION);
        tick(&mut run, &n, &io, 25000).unwrap();
        assert_eq!(run.phase, Phase::Settle(0));
        flag(h, h == COLLISION);
    }
    run.phase = Phase::Settle(64);
    run.step(26 * SECOND, 2, None, &io).unwrap();
    assert_eq!(run.phase, Phase::Settle(0));
    edit(|w| w.nearest = CAR);
    run.phase = Phase::Settle(64);
    assert_eq!(tick(&mut run, &n, &io, 27000), Err("no_clear_spot"));
    assert_eq!(count(CLOSEST), 4);
    assert!(io.sent.borrow().is_empty());
}

#[test]
fn refuses_missing_natives_absent_gt_or_disabled_autosave() {
    let (n, io) = (fixture(), Bus::default());
    edit(|w| w.missing = REQUEST);
    assert_eq!(check(&n, Mode::Make), Err("missing_native"));
    assert_eq!(check(&n, Mode::Load), Ok(()));
    edit(|w| w.missing = 0);
    for h in [VALID, VEHICLE, ENABLED] {
        let mut run = Run::new(Mode::Make);
        run.phase = Phase::Settle(64);
        flag(h, false);
        assert!(tick(&mut run, &n, &io, 26000).is_err());
        flag(h, true);
    }
    assert!(io.sent.borrow().is_empty());
    assert_eq!(count(REQUEST), 0);
}

#[test]
fn rejection_is_terminal_and_ack_never_identifies_a_car() {
    let (n, io) = (fixture(), Bus::default());
    let mut run = settled(&n, &io);
    io.ack.set(Some(false));
    assert_eq!(tick(&mut run, &n, &io, 27000), Err("spawn_rejected"));
    for (key, driver, dx, dz) in [
        (GT ^ (1 << 48), NONE, 0., 0.),
        (GT, PED, 0., 0.),
        (GT, NONE, 2.9, 1.),
    ] {
        edit(|w| {
            w.nearest = CAR;
            w.driver = driver;
            w.key = key;
            w.spot = [SPOT[0] + dx, SPOT[1], SPOT[2] + dz];
        });
        assert_eq!(try_seat(&n, PED, SPOT), Ok(None));
    }
    flag(EXISTS, false);
    assert_eq!(try_seat(&n, PED, SPOT), Err("vehicle_gone"));
    assert_eq!(count(SEAT), 0);
}

#[test]
fn one_save_after_idle_requires_a_new_commit_then_two_quiet_seconds() {
    let (n, io) = (fixture(), Bus::default());
    let mut run = seated(&n, &io);
    tick(&mut run, &n, &io, 29059).unwrap();
    io.commits.set(4);
    flag(PENDING, true);
    tick(&mut run, &n, &io, 30000).unwrap();
    assert_eq!(count(REQUEST), 0);
    flag(PENDING, false);
    tick(&mut run, &n, &io, 31000).unwrap();
    tick(&mut run, &n, &io, 34000).unwrap();
    assert!(matches!(run.phase, Phase::Saving { quiet: None, .. }));
    io.commits.set(5);
    flag(PROGRESS, true);
    tick(&mut run, &n, &io, 35000).unwrap();
    flag(PROGRESS, false);
    tick(&mut run, &n, &io, 36000).unwrap();
    flag(PENDING, true);
    tick(&mut run, &n, &io, 37000).unwrap();
    flag(PENDING, false);
    for ms in [38000, 39999] {
        tick(&mut run, &n, &io, ms).unwrap();
        assert_ne!(run.phase, Phase::Done);
    }
    for ms in [40000, 100000] {
        tick(&mut run, &n, &io, ms).unwrap();
    }
    assert_eq!(run.phase, Phase::Done);
    assert_eq!(count(SEAT), 1);
    assert_eq!(count(REQUEST), 1);
    let lines = io.log.borrow().join("\n");
    assert!(lines.contains("save_request frame=31000 xyz=2201.700,1553.740,2.580 in_vehicle=true model=0xe9b6581308773ed5"));
    assert!(lines.contains("save_complete"));
    edit(|w| {
        assert!(w.calls.contains(&(SEAT, vec![1, 11, 2, 22, DRIVER], 0)));
        assert!(w.calls.contains(&(OCCUPANT, vec![2, 22, DRIVER], 2)));
        assert!(w.calls.contains(&(RIDING, vec![1, 11, 0], 2)));
        let [xy, z] = pack(SPOT);
        assert!(
            w.calls
                .contains(&(CLOSEST, vec![xy, z, 3f32.to_bits() as u64, 0, 70], 2))
        );
        for h in [PROGRESS, PENDING, REQUEST, ENABLED, LOADING] {
            assert!(w.calls.contains(&(h, vec![], 1)));
        }
    });
}

#[test]
fn requires_both_handle_cells_and_model_through_completion() {
    for after in [false, true] {
        for (car, driver, key) in [
            ([2, 23], PED, GT),
            (CAR, [1, 12], GT),
            (CAR, PED, GT ^ 1),
            (NONE, PED, GT),
        ] {
            let (n, io) = (fixture(), Bus::default());
            let mut run = seated(&n, &io);
            if after {
                tick(&mut run, &n, &io, 30000).unwrap();
                io.commits.set(1);
            }
            edit(|w| {
                w.riding = car;
                w.driver = driver;
                w.key = key;
            });
            assert_eq!(tick(&mut run, &n, &io, 31000), Err("driver_lost"));
            assert_eq!(count(REQUEST), after as usize);
        }
    }
}

#[test]
fn refusals_unreadable_flags_or_ambiguous_commits_cannot_pass() {
    for (h, why) in [
        (REQUEST, "request_refused"),
        (PENDING, "pending"),
        (PROGRESS, "progress"),
        (0, "multiple_commits"),
    ] {
        let (n, io) = (fixture(), Bus::default());
        let mut run = seated(&n, &io);
        if h == REQUEST {
            flag(REQUEST, false);
        } else if h == 0 {
            tick(&mut run, &n, &io, 30000).unwrap();
            io.commits.set(2);
        } else {
            edit(|w| w.fail = h);
        }
        assert_eq!(tick(&mut run, &n, &io, 31000), Err(why));
        assert!(count(REQUEST) <= 1);
    }
}

#[test]
fn every_wait_has_a_hard_deadline_even_without_ready_ticks() {
    use Phase::*;
    let io = Bus::default();
    let zero = Duration::ZERO;
    let saving = |before| Saving {
        car: CAR,
        before,
        previous: Activity::default(),
        quiet: None,
    };
    io.commits.set(1);
    for (phase, why) in [
        (Boot(Mode::Make), "ready_timeout"),
        (Boot(Mode::Load), "ready_timeout"),
        (WaitVisible, "world_timeout"),
        (Settle(4), "settle_timeout"),
        (Spawn(SPOT), "spawn_timeout"),
        (Find(SPOT), "find_timeout"),
        (Board(CAR), "board_timeout"),
        (
            Hold {
                car: CAR,
                since: zero,
            },
            "idle_timeout",
        ),
        (saving(1), "no_commit"),
        (saving(0), "busy_timeout"),
        (
            Observe {
                start: zero,
                last: zero,
                frame: 0,
                timer: 0,
                valid: false,
                count: 1,
            },
            "load_timeout",
        ),
    ] {
        let mut run = Run::new(Mode::Make);
        run.phase = phase;
        assert_eq!(run.step(run.deadline, 10, None, &io), Err(why));
    }
    let n = fixture();
    let mut run = seated(&n, &io);
    tick(&mut run, &n, &io, 30000).unwrap();
    assert_eq!(run.deadline, 90 * SECOND);
    assert_eq!(tick(&mut run, &n, &io, 90000), Err("no_commit"));
}

#[test]
fn reload_observes_a_full_minute_with_and_without_addon_and_never_mutates() {
    for installed in [false, true] {
        let (n, io) = (fixture(), Bus::default());
        let mut run = Run::new(Mode::Load);
        flag(VALID, installed);
        flag(GAMEPLAY, false);
        edit(|w| {
            w.at = [-55., 1., 78.];
            if installed {
                w.riding = CAR;
                w.last = CAR;
            }
        });
        run.step(SECOND, 10, None, &io).unwrap();
        tick(&mut run, &n, &io, 2000).unwrap();
        tick(&mut run, &n, &io, 3000).unwrap();
        assert_eq!(run.phase, Phase::WaitVisible);
        flag(GAMEPLAY, true);
        flag(LOADING, true);
        tick(&mut run, &n, &io, 5000).unwrap();
        assert_eq!(run.phase, Phase::WaitVisible);
        flag(LOADING, false);
        for i in 0..=12 {
            edit(|w| w.clock += 5000);
            tick(&mut run, &n, &io, 10000 + i * 5000).unwrap();
            assert_eq!(run.phase == Phase::Done, i == 12);
        }
        assert!(io.sent.borrow().is_empty());
        for h in [
            CLOSEST, HEADING, TELEPORT, SEAT, REQUEST, PENDING, PROGRESS, OCCUPANT,
        ] {
            assert_eq!(count(h), 0);
        }
        let log = io.log.borrow();
        assert_eq!(log.iter().filter(|s| s.starts_with("sample ")).count(), 13);
        assert!(log[0].contains("xyz=-55.000,1.000,78.000"));
        assert!(log[1].contains(if installed {
            "in_vehicle=true model=0xe9b6581308773ed5 last_model=0xe9b6581308773ed5"
        } else {
            "in_vehicle=false model=none last_model=none"
        }));
        assert_eq!(
            log.last().unwrap(),
            &format!("observed_ms=60000 samples=13 gt_valid={installed}")
        );
    }
}

#[test]
fn reload_rejects_stalls_lost_world_gaps_and_changed_model_status() {
    assert!(advanced(u32::MAX, 0));
    assert!(!advanced(11, 10));
    let (n, io) = (fixture(), Bus::default());
    let mut run = Run::new(Mode::Load);
    tick(&mut run, &n, &io, 0).unwrap();
    tick(&mut run, &n, &io, 1000).unwrap();
    assert_eq!(tick(&mut run, &n, &io, 6000), Err("timer_stalled"));
    edit(|w| w.clock += 20);
    assert_eq!(
        run.step(6 * SECOND, 1000, Some(&n), &io),
        Err("frame_stalled")
    );
    assert_eq!(run.step(6 * SECOND, 6000, None, &io), Err("not_ready"));
    assert_eq!(tick(&mut run, &n, &io, 20000), Err("sample_gap"));
    flag(VALID, false);
    assert_eq!(tick(&mut run, &n, &io, 6000), Err("gt_valid_changed"));
    flag(COLLISION, false);
    assert_eq!(tick(&mut run, &n, &io, 6000), Err("loading_again"));
}

#[test]
fn last_vehicle_does_not_count_as_current_or_as_a_seat() {
    let n = fixture();
    edit(|w| w.last = CAR);
    let sample = Sample::read(&n, PED).unwrap();
    assert!(
        sample
            .describe(&n)
            .contains("in_vehicle=false model=none last_model=0xe9b6581308773ed5")
    );
    assert_eq!(sample.driving(&n, CAR), Ok(false));
    flag(EXISTS, false);
    assert!(sample.describe(&n).ends_with("last_model=unresolved"));
    assert_eq!(count(MODEL), 1);
    edit(|w| w.fail = LAST);
    assert!(sample.describe(&n).ends_with("last_model=unknown"));
}

#[test]
fn wrong_boarding_or_lost_ready_cannot_request_a_save() {
    let (n, io) = (fixture(), Bus::default());
    let mut run = Run::new(Mode::Make);
    run.phase = Phase::Board(CAR);
    edit(|w| w.riding = [CAR[0], 99]);
    assert_eq!(tick(&mut run, &n, &io, 999), Err("wrong_vehicle"));
    run.phase = Phase::Hold {
        car: CAR,
        since: Duration::ZERO,
    };
    assert_eq!(run.step(4 * SECOND, 500, None, &io), Err("not_ready"));
    assert_eq!(count(REQUEST), 0);
}

#[test]
fn commit_without_visible_busy_pulse_and_late_second_commit() {
    let (n, io) = (fixture(), Bus::default());
    let mut run = seated(&n, &io);
    tick(&mut run, &n, &io, 30000).unwrap();
    io.commits.set(1);
    tick(&mut run, &n, &io, 30016).unwrap();
    let mut extra = run;
    tick(&mut run, &n, &io, 32016).unwrap();
    assert_eq!(run.phase, Phase::Done);
    io.commits.set(2);
    assert_eq!(tick(&mut extra, &n, &io, 32016), Err("multiple_commits"));
    assert_eq!(count(REQUEST), 1);
}
