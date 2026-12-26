//! One isolated story-save experiment per process. No ownership edits or restore actions.
mod game;
#[cfg(test)]
mod tests;

use game::*;
use pengvin_mod::{Host, LogLevel, NativeMod, Utf8, declare_mod, hooks::Natives};
use std::fs::File;
use std::io::Write;
use std::path::Path;
use std::sync::Mutex;
use std::sync::atomic::{AtomicU8, AtomicU64, Ordering};
use std::time::{Duration, Instant};

type Result<T> = std::result::Result<T, &'static str>;
const SECOND: Duration = Duration::from_secs(1);
const SETTLE: u8 = 65;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Mode {
    Make,
    Load,
}

impl Mode {
    fn parse(raw: Option<&str>) -> Result<Self> {
        match raw {
            Some("make") => Ok(Self::Make),
            Some("load") => Ok(Self::Load),
            _ => Err("PHOENIX_SAVE_MODE must be make or load"),
        }
    }
    fn name(self) -> &'static str {
        match self {
            Self::Make => "make",
            Self::Load => "load",
        }
    }
}

fn armed(dir: Option<&str>, data: &str) -> bool {
    dir == Some(data) && Path::new(data).is_absolute()
}

trait Events {
    fn line(&self, text: &str) -> Result<()>;
    fn spawn(&self, message: &str) -> Result<()>;
    fn acknowledged(&self) -> Result<bool>;
    fn commits(&self) -> u64;
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum Phase {
    Boot(Mode),
    WaitVisible,
    Settle(u8),
    Spawn(Point),
    Find(Point),
    Board(Handle),
    Hold {
        car: Handle,
        since: Duration,
    },
    Saving {
        car: Handle,
        before: u64,
        previous: Activity,
        quiet: Option<Duration>,
    },
    Observe {
        start: Duration,
        last: Duration,
        frame: u32,
        timer: u32,
        valid: bool,
        count: u32,
    },
    Done,
}

#[derive(Clone, Copy, Debug)]
struct Run {
    phase: Phase,
    deadline: Duration,
    earliest: Duration,
}

impl Run {
    fn new(mode: Mode) -> Self {
        Self {
            phase: Phase::Boot(mode),
            deadline: 120 * SECOND,
            earliest: Duration::ZERO,
        }
    }

    // The input clock is monotonic time since the first tick. Even ticks with no
    // script access consume the deadline. Every error is terminal in the adapter.
    fn step(
        &mut self,
        now: Duration,
        frame: u32,
        n: Option<&Natives>,
        io: &impl Events,
    ) -> Result<()> {
        use Phase::*;
        if self.phase == Done {
            return Ok(());
        }
        if now >= self.deadline {
            return Err(match self.phase {
                Boot(_) => "ready_timeout",
                WaitVisible => "world_timeout",
                Settle(_) => "settle_timeout",
                Spawn(_) => "spawn_timeout",
                Find(_) => "find_timeout",
                Board(_) => "board_timeout",
                Hold { .. } => "idle_timeout",
                Saving { before, .. } if io.commits() == before => "no_commit",
                Saving { .. } => "busy_timeout",
                Observe { .. } => "load_timeout",
                Done => unreachable!(),
            });
        }

        if let Observe {
            start,
            last,
            frame: prior,
            timer: previous,
            valid,
            count,
        } = self.phase
        {
            if now - last > 8 * SECOND {
                return Err("sample_gap");
            }
            if now - last < 5 * SECOND {
                return Ok(());
            }
            let n = n.ok_or("not_ready")?;
            let ped = player(n)?;
            if !streaming_ready(n, ped)? {
                return Err("loading_again");
            }
            let s = Sample::read(n, ped)?;
            let elapsed = now - start;
            let (timer, current) = log_load(io, n, &s, elapsed, frame)?;
            if current != valid {
                return Err("gt_valid_changed");
            }
            if !advanced(prior, frame) {
                return Err("frame_stalled");
            }
            if !advanced(previous, timer) {
                return Err("timer_stalled");
            }
            let count = count + 1;
            if elapsed >= 60 * SECOND {
                io.line(&format!(
                    "observed_ms={} samples={count} gt_valid={valid}",
                    elapsed.as_millis()
                ))?;
                self.phase = Done;
            } else {
                self.phase = Observe {
                    start,
                    last: now,
                    frame,
                    timer,
                    valid,
                    count,
                };
            }
            return Ok(());
        }

        if self.phase == WaitVisible {
            let Some(n) = n else { return Ok(()) };
            let Ok(ped) = player(n) else { return Ok(()) };
            if !visible(n)? || !streaming_ready(n, ped)? {
                return Ok(());
            }
            let Ok(s) = Sample::read(n, ped) else {
                return Ok(());
            };
            let (timer, valid) = log_load(io, n, &s, Duration::ZERO, frame)?;
            self.phase = Observe {
                start: now,
                last: now,
                frame,
                timer,
                valid,
                count: 1,
            };
            self.deadline = now + 75 * SECOND;
            return Ok(());
        }
        if let Boot(mode) = self.phase {
            let Some(n) = n else { return Ok(()) };
            check(n, mode)?;
            let Ok(ped) = player(n) else { return Ok(()) };
            if mode == Mode::Make {
                self.earliest = now + 25 * SECOND;
                self.deadline = now + 75 * SECOND;
                self.phase = Settle(0);
                io.line(&format!("ready frame={frame} delay_s=25"))?;
            } else {
                // The host's ready argument only means that a ped exists. Streamed
                // collision and a usable player position can arrive later.
                let Ok(s) = Sample::read(n, ped) else {
                    return Ok(());
                };
                io.line(&format!(
                    "ready frame={frame} gt_valid={} {}",
                    gt_valid(n)?,
                    s.describe(n)
                ))?;
                self.phase = WaitVisible;
            }
            return Ok(());
        }

        if now < self.earliest {
            return Ok(());
        }
        if let Settle(ticks) = self.phase {
            self.phase = Settle(0);
            let Some(n) = n else { return Ok(()) };
            let Ok(s) = player(n).and_then(|p| Sample::read(n, p)) else {
                return Ok(());
            };
            if !s.at_beach(n)? {
                return Ok(());
            }
            if ticks + 1 < SETTLE {
                self.phase = Settle(ticks + 1);
                return Ok(());
            }
            require_gt(n)?;
            if !autosave_enabled(n)? {
                return Err("autosave_disabled");
            }
            let (spot, msg) = clear_spot(n, &s)?;
            io.line(&format!("spawn frame={frame} payload={msg}"))?;
            io.spawn(&msg)?;
            self.phase = Spawn(spot);
            return Ok(());
        }

        let n = n.ok_or("not_ready")?;
        if let Spawn(spot) = self.phase {
            if io.acknowledged()? {
                io.line(&format!("spawn_ack frame={frame}"))?;
                self.phase = Find(spot);
            }
            return Ok(());
        }

        let ped = player(n)?;
        let s = Sample::read(n, ped)?;
        match self.phase {
            Find(spot) => {
                if s.at_beach(n)? {
                    if let Some(car) = try_seat(n, ped, spot)? {
                        io.line(&format!("seat frame={frame} model={GT:#018x}"))?;
                        self.phase = Board(car);
                    }
                }
            }
            Board(car) => {
                if s.car != NONE && s.car != car {
                    return Err("wrong_vehicle");
                }
                if s.driving(n, car)? {
                    io.line(&format!("driver frame={frame} {}", s.describe(n)))?;
                    self.phase = Hold { car, since: now };
                }
            }
            Hold { car, since } => {
                if !s.driving(n, car)? {
                    return Err("driver_lost");
                }
                if now - since < 3 * SECOND
                    || !streaming_ready(n, ped)?
                    || activity(n)? != Activity::default()
                {
                    return Ok(());
                }
                if !autosave_enabled(n)? {
                    return Err("autosave_disabled");
                }
                io.line(&format!("save_request frame={frame} {}", s.describe(n)))?;
                // Capture before invoking: a commit callback may be synchronous.
                let before = io.commits();
                if !request(n)? {
                    return Err("request_refused");
                }
                io.line(&format!("accepted=true commits_before={before}"))?;
                self.deadline = now + 60 * SECOND;
                self.phase = Saving {
                    car,
                    before,
                    previous: Activity::default(),
                    quiet: None,
                };
            }
            Saving {
                car,
                before,
                previous,
                mut quiet,
            } => {
                if !s.driving(n, car)? {
                    return Err("driver_lost");
                }
                let state = activity(n)?;
                let delta = io.commits().wrapping_sub(before);
                if state != previous {
                    io.line(&format!(
                        "poll frame={frame} pending={} in_progress={} commits={delta}",
                        state.pending, state.progress
                    ))?;
                }
                if delta > 1 {
                    return Err("multiple_commits");
                }
                if delta == 1 && state == Activity::default() {
                    if let Some(since) = quiet {
                        if now - since >= 2 * SECOND {
                            io.line(&format!(
                                "save_complete frame={frame} commits=1 pending=false in_progress=false {}",
                                s.describe(n)
                            ))?;
                            self.phase = Done;
                            return Ok(());
                        }
                    } else {
                        io.line(&format!("commit_idle frame={frame} {}", s.describe(n)))?;
                        quiet = Some(now);
                    }
                } else {
                    quiet = None;
                }
                self.phase = Saving {
                    car,
                    before,
                    previous: state,
                    quiet,
                };
            }
            _ => unreachable!(),
        }
        Ok(())
    }
}

fn advanced(old: u32, new: u32) -> bool {
    (1..=i32::MAX as u32).contains(&new.wrapping_sub(old))
}

fn log_load(
    io: &impl Events,
    n: &Natives,
    s: &Sample,
    elapsed: Duration,
    frame: u32,
) -> Result<(u32, bool)> {
    let valid = gt_valid(n)?;
    let clock = timer(n)?;
    io.line(&format!(
        "sample elapsed_ms={} frame={frame} game_ms={clock} gt_valid={valid} {}",
        elapsed.as_millis(),
        s.describe(n)
    ))?;
    Ok((clock, valid))
}

// Callbacks can run during emit. They never acquire the tick mutex or call the title.
const IDLE: u8 = 0;
const WAITING: u8 = 1;
const ACK: u8 = 2;
const REJECTED: u8 = 3;

struct Probe {
    host: Host,
    mode: Mode,
    file: File,
    run: Mutex<(Option<Instant>, Run)>,
    reply: AtomicU8,
    commits: AtomicU64,
    subscriptions: [AtomicU64; 2],
}

unsafe extern "C" fn spawned(user: usize, _: Utf8, payload: Utf8) {
    // SAFETY: stable Probe from register until shutdown (SDK lib.rs:453-456).
    let Some(probe) = (unsafe { (user as *const Probe).as_ref() }) else {
        return;
    };
    // SAFETY: borrowed only during dispatch (SDK lib.rs:98-103, mods/events.rs:159-161).
    let ok = unsafe { payload.text(1024) } == Some("ok");
    let _ = probe.reply.compare_exchange(
        WAITING,
        if ok { ACK } else { REJECTED },
        Ordering::AcqRel,
        Ordering::Acquire,
    );
}

unsafe extern "C" fn committed(user: usize, _: Utf8, _: Utf8) {
    // SAFETY: stable Probe for this subscription (SDK lib.rs:453-456).
    if let Some(probe) = unsafe { (user as *const Probe).as_ref() } {
        probe.commits.fetch_add(1, Ordering::Release);
    }
}

impl Events for Probe {
    fn line(&self, text: &str) -> Result<()> {
        let line = format!("save-{} {text}", self.mode.name());
        writeln!(&self.file, "{line}").map_err(|_| {
            self.host
                .log(LogLevel::Warn, &format!("write_failed {line}"));
            "write_failed"
        })?;
        self.host.log(LogLevel::Info, &line);
        Ok(())
    }
    fn spawn(&self, message: &str) -> Result<()> {
        self.reply.store(WAITING, Ordering::Release);
        if !self.host.events().emit("pengvin:spawn_vehicle", message, 0) {
            return Err("spawn_emit");
        }
        Ok(())
    }
    fn acknowledged(&self) -> Result<bool> {
        match self.reply.load(Ordering::Acquire) {
            WAITING => Ok(false),
            ACK => Ok(true),
            _ => Err("spawn_rejected"),
        }
    }
    fn commits(&self) -> u64 {
        self.commits.load(Ordering::Acquire)
    }
}

impl NativeMod for Probe {
    fn init(host: Host) -> std::result::Result<Self, String> {
        if !armed(
            std::env::var("PHOENIX_SAVE_DIR").ok().as_deref(),
            host.data_dir(),
        ) {
            return Err("PHOENIX_SAVE_DIR must match the absolute mod data directory".into());
        }
        let mode = Mode::parse(std::env::var("PHOENIX_SAVE_MODE").ok().as_deref())?;
        if host.title_timestamp() != 0x6af783d4 || host.title_image_size() != 0x0b06d000 {
            return Err("Expected title 1.0.2.1".into());
        }
        let path = Path::new(host.data_dir()).join(format!("save-{}.txt", mode.name()));
        // Fresh isolated runs only. Refuse existing files, including symlinks.
        let file = File::create_new(&path).map_err(|e| format!("{}: {e}", path.display()))?;
        Ok(Self {
            host,
            mode,
            file,
            run: Mutex::new((None, Run::new(mode))),
            reply: AtomicU8::new(IDLE),
            commits: AtomicU64::new(0),
            subscriptions: [const { AtomicU64::new(0) }; 2],
        })
    }

    fn register(&self, host: Host) -> std::result::Result<(), String> {
        self.line("armed")?;
        if self.mode == Mode::Make {
            let user = std::ptr::from_ref(self) as usize;
            let events = host.events();
            let spawn_id = events
                .subscribe("pengvin:spawn_vehicle_result", spawned, user)
                .ok_or("spawn subscription")?;
            let Some(commit_id) = events.subscribe("pengvin:story_save_committed", committed, user)
            else {
                events.unsubscribe(spawn_id);
                return Err("commit subscription".into());
            };
            self.subscriptions[0].store(spawn_id, Ordering::Release);
            self.subscriptions[1].store(commit_id, Ordering::Release);
        }
        Ok(())
    }

    fn tick(&self, frame: u32, _: f64, ready: bool) {
        let Ok(mut state) = self.run.try_lock() else {
            return;
        };
        let (start, run) = &mut *state;
        if run.phase == Phase::Done {
            return;
        }
        let elapsed = start.get_or_insert_with(Instant::now).elapsed();
        let n = self.host.natives();
        let script = (ready && n.on_script_thread()).then_some(&n);
        match run.step(elapsed, frame, script, self) {
            Err(why) => {
                run.phase = Phase::Done;
                let _ = self.line(&format!("result=fail reason={why} frame={frame}"));
            }
            Ok(()) if run.phase == Phase::Done => {
                let _ = self.line("result=pass");
            }
            Ok(()) => {}
        }
    }

    fn shutdown(&self) {
        for id in &self.subscriptions {
            let id = id.swap(0, Ordering::AcqRel);
            if id != 0 {
                self.host.events().unsubscribe(id);
            }
        }
        if let Ok(state) = self.run.lock() {
            if state.1.phase != Phase::Done {
                let _ = self.line("result=fail reason=early_shutdown");
            }
        }
    }
}
declare_mod!(Probe);
