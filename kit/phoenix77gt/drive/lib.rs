//! PengVIn test driver. No model aliasing, file redirection or registration patches.
use pengvin_mod::{Host, LogLevel, NativeMod, Utf8, config::ConfigId, declare_mod, hooks::Natives};
use std::collections::VecDeque;
use std::path::Path;
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering};
use std::time::{Duration, Instant};

mod person;
mod parts;
mod shop;
mod skins;
mod breaks;
mod bag;
mod buy;
mod dents;
mod item;
mod sound;
mod trunk;
mod unlock;
mod views;
mod wheels;

const GT: u64 = 0xe9b6581308773ed5;
const STOCK: u64 = 0x7d409a35dad5745b;
const BLISTA: u64 = 0x2c2aed8cdc208c27;
const VALID: u64 = 0xf848f103c6d37271;
const VEHICLE: u64 = 0xd21824f5cab09d98;
const LOADED: u64 = 0x622a2e49ed7c4747;
const PLAYER: u64 = 0x6471f11ff69d8a77;
/// A car's own radio (car pair and one more i32): is it on -> bool (+0x4bf3ff0; 1 asks for the bare flag), off at once -> bool
/// (+0x4bfa550), station -> u32 (+0x4bf40d0). The player's own radio (+0x4bfa630) is another one and was never on.
const RADIO_ON: u64 = 0x2d6c7d8a73506b74;
const RADIO_OFF: u64 = 0xe762788d92177600;
const RADIO_STATION: u64 = 0x383462bd52ad0e50;
const COORDS: u64 = 0x6c660bb25792a0f9;
const HEADING: u64 = 0x91d0aaf83dcf226a;
const RIDING: u64 = 0xe5d157829f6b52fe;
const MODEL: u64 = 0x6def2c9a2589560c;
const OCCUPANT: u64 = 0x8f49ac9944bf22dd;
const SPEED: u64 = 0x5acc207e04945aef;
const COLLISION: u64 = 0xad4630a3414e9ff6;
const CLOSEST: u64 = 0xc9bae7e4ad0ba2fc;
const EXISTS: u64 = 0xd1f0e9882bd42914;
const SEAT: u64 = 0x61e3f9c208a4f29d;
const FORWARD: u64 = 0x60ed09180606d50b;
const LEAVE: u64 = 0xc090ddb8afb2ab20;
const TELEPORT: u64 = 0xa12259a42077dd3a;
const TELEPORT_ACTIVE: u64 = 0x787c014af7a11514;
const TELEPORT_UPDATE: u64 = 0x8d34043e3c6231b9;

type Handle = [u64; 2];
type Point = [f32; 3];
const NONE: Handle = [0; 2];
const DRIVER: u64 = u32::MAX as u64;
// Test site: Vice City International Airport apron, open ground (PengVIn cheat-menu
// destination). The beach was crowded enough to pull the player out of the stock car.
const SITE: Point = [-2860.3, -273.3, 5.0];
/// PHOENIX_PLACE=x,y,z puts the tests elsewhere (run.py loads the same place), e.g. where there is traffic.
fn site() -> Point {
    static PLACE: std::sync::OnceLock<Point> = std::sync::OnceLock::new();
    *PLACE.get_or_init(|| std::env::var("PHOENIX_PLACE").ok().filter(|_| !cfg!(test)).and_then(|t| place(&t)).unwrap_or(SITE))
}
fn place(text: &str) -> Option<Point> {
    let all: Option<Vec<f32>> = text.split(',').map(|w| w.trim().parse().ok().filter(|v: &f32| v.is_finite())).collect();
    all?.try_into().ok()
}
const SETTLE_TICKS: u32 = 65;
const BASE_ITEM_LIMIT: Duration = Duration::from_secs(75);
const CLEANUP_RESERVE: Duration = Duration::from_secs(10);
const PUSH_INTERVAL: Duration = Duration::from_secs(1);
/// How much longer than a view getting in may take.
const BOARDING: Duration = Duration::from_secs(8);
const DELAY_ENV: &str = "PHOENIX_DRIVE_AUTO_START_DELAY_S";
const HOLD_ENV: &str = "PHOENIX_DRIVE_AUTO_HOLD_S";
const LOOK_ENV: &str = "PHOENIX_DRIVE_AUTO_LOOK_S";
// Look phase (review aid): the occupied car stays parked with its lamps on for one step of
// PHOENIX_DRIVE_AUTO_LOOK_S seconds per review camera (views.rs); each step logs where the seated
// player is in the car's frame.
const LIGHTS: u64 = 0x6ad351829d60f5f1;
/// Per-frame multipliers, 0 = none: vehicles, random and parked ones, people, scenario and walking ones.
const DENSITY: [u64; 6] = [
    0x03d8_4ecc_9f9c_8b14,
    0x6f1e_15f3_e06e_2bbb,
    0xc729_e2b5_0120_5689,
    0x20e1_0293_d13a_dd21,
    0x5e3f_c767_85aa_9ebc,
    0x1df5_91da_54f2_aac0,
];
const CLEAR_AREA: u64 = 0x1588_2a4e_c477_d569;
/// What Kerosene's own area clearing takes away: cars, people and loose objects.
const CLEAR_WHAT: u64 = 0x0b5c_0583;
/// The way of a crash test: 190 m to the first fixed obstacle.
const CLEAR_RADIUS: f32 = 300.;
/// Traffic at the test site makes equal runs unequal. PHOENIX_DRIVE_TRAFFIC=1 keeps it.
const CLEAR_ENV: &str = "PHOENIX_DRIVE_CLEAR_EACH";
const TRAFFIC_ENV: &str = "PHOENIX_DRIVE_TRAFFIC";
const STRANGERS_ENV: &str = "PHOENIX_DRIVE_STRANGERS";

struct Test {
    host: Host,
    // Model key the next manual press asks for, 0 when none.
    manual: AtomicU64,
    // The add-ons with a button in a manual run (PHOENIX_DRIVE_EXTRA).
    extras: Vec<u64>,
    /// The spawned add-on that already counts as the player's.
    theirs: AtomicU64,
    control: bool,
    settled: AtomicU32,
    once: AtomicBool,
    subscription: AtomicU64,
    pending: AtomicU64,
    watch: Mutex<Option<(u64, Instant)>>,
    loaded: AtomicBool,
    auto: Option<Mutex<Auto>>,
    // Automatic runs without traffic.
    quiet: bool,
    clear_each: bool,
    strangers: bool,
    /// PHOENIX_BAG: items for the player, and what they carry (E074).
    bags: bool,
    /// Sound recordings: the car's radio off, and the car and state last logged.
    hush: bool,
    radio: Mutex<Option<(Handle, Option<[u64; 3]>)>>,
    buyer: Mutex<Option<buy::Buyer>>,
    // Review cameras; only the script tick locks it.
    rig: Mutex<views::Rig>,
    // The result callback can run synchronously inside emit. It never locks Auto.
    reply: AtomicU32,
}

// All native calls below run on the checked script tick of title 1.0.2.1.
// Paths in ABI notes are relative to pengvin-runtime/src, pengvin-mod/src (SDK),
// mods/vise-bridge/sdk/include or mods/kerosene/upstream in the installed source.
fn predicate(n: &Natives, hash: u64, key: u64) -> Option<bool> {
    if !matches!(hash, VALID | VEHICLE | LOADED) || !n.exists(hash) {
        return None;
    }
    // SAFETY: u64 model -> bool low byte (vise_game.hpp:3123,3133,3153, route/mod.rs:337-338).
    unsafe { n.call::<1>(hash, &[key]) }.map(|v| v[0] as u8 != 0)
}
fn status(n: &Natives, key: u64) -> &'static str {
    match predicate(n, VALID, key) {
        Some(true) => match predicate(n, VEHICLE, key) {
            Some(true) => "vehicle",
            Some(false) => "other",
            None => "unknown",
        },
        Some(false) => "absent",
        None => "unknown",
    }
}
fn spawn_key(gt: &str, stock: &str, blista: &str, control: bool) -> Option<u64> {
    if stock != "vehicle" || blista != "vehicle" {
        return None;
    }
    match (control, gt) {
        (false, "vehicle") => Some(GT),
        (true, "absent") => Some(STOCK),
        _ => None,
    }
}
fn at_site([x, y, z]: Point) -> bool {
    let at = site();
    (x - at[0]).hypot(y - at[1]) <= 4. && (at[2] - 3.0..at[2] + 3.0).contains(&z)
}
fn ahead([x, y, z]: Point, heading: f32) -> Point {
    let (s, c) = heading.sin_cos();
    [x - 6. * s, y + 6. * c, z]
}
fn payload(model: u64, [x, y, z]: Point, heading: f32) -> Option<String> {
    if ![x, y, z, heading].iter().all(|v| v.is_finite()) || [x, y, z] == [0.; 3] {
        return None;
    }
    let [x, y, z] = ahead([x, y, z], heading);
    Some(format!("{model:#x} {x} {y} {z} {heading}"))
}
fn pack([x, y, z]: Point) -> [u64; 2] {
    [
        x.to_bits() as u64 | (y.to_bits() as u64) << 32,
        z.to_bits() as u64,
    ]
}
fn unpack([xy, z]: [u64; 2]) -> Point {
    [xy, xy >> 32, z].map(|b| f32::from_bits(b as u32))
}
fn coords(n: &Natives, [a, b]: Handle) -> Option<Point> {
    // SAFETY: entity pair, alive=true -> packed XY,Z (route/mod.rs:328-329,341-342).
    unsafe { n.call::<2>(COORDS, &[a, b, 1]) }.map(unpack)
}
fn player(n: &Natives) -> Option<(Handle, Point, f32)> {
    if ![PLAYER, COORDS, HEADING].iter().all(|&h| n.exists(h)) {
        return None;
    }
    // SAFETY: no arguments -> two-cell player ped (route/mod.rs:432-433).
    let p = unsafe { n.call::<2>(PLAYER, &[]) }?;
    if p == NONE {
        return None;
    }
    let at = coords(n, p)?;
    // SAFETY: ped pair -> low f32 radians (route/mod.rs:475-476, vise_game.hpp:532-537).
    let angle = f32::from_bits(unsafe { n.call::<1>(HEADING, &p) }?[0] as u32);
    Some((p, at, angle))
}
fn riding(n: &Natives, [a, b]: Handle) -> Option<Handle> {
    // SAFETY: ped pair and false -> current vehicle pair (route/mod.rs:354-355).
    unsafe { n.call::<2>(RIDING, &[a, b, 0]) }
}
fn model(n: &Natives, car: Handle) -> Option<u64> {
    // SAFETY: vehicle pair -> full u64 key (vehicle_seat.rs:63, vise_game.hpp:610-614).
    unsafe { n.call::<1>(MODEL, &car) }.map(|v| v[0])
}
fn driver(n: &Natives, [a, b]: Handle) -> Option<Handle> {
    // SAFETY: car pair, i32 -1 zero-extended -> ped pair (vehicle_seat.rs:12-13,57-62).
    unsafe { n.call::<2>(OCCUPANT, &[a, b, DRIVER]) }
}
fn driving(n: &Natives, p: Handle, target: u64, expected: Option<Handle>) -> Option<f32> {
    if ![RIDING, MODEL, OCCUPANT, SPEED]
        .iter()
        .all(|&h| n.exists(h))
    {
        return None;
    }
    let car = riding(n, p)?;
    if car == NONE
        || expected.is_some_and(|id| id != car)
        || model(n, car)? != target
        || driver(n, car)? != p
    {
        return None;
    }
    speed(n, car)
}
fn speed(n: &Natives, car: Handle) -> Option<f32> {
    // SAFETY: car pair -> low f32 speed (vise_game.hpp:581, sdk/vicehook/inc/natives.h:1020).
    let speed = f32::from_bits(unsafe { n.call::<1>(SPEED, &car) }?[0] as u32);
    (speed.is_finite() && (0.0..180.0).contains(&speed)).then_some(speed)
}

fn teleport_active(n: &Natives) -> Option<bool> {
    // SAFETY: no args -> bool low byte (route/mod.rs:337-338,456-457).
    unsafe { n.call::<1>(TELEPORT_ACTIVE, &[]) }.map(|v| v[0] as u8 != 0)
}
fn ready_at_site(n: &Natives, p: Handle, at: Point) -> bool {
    if !at_site(at) || riding(n, p) != Some(NONE) || teleport_active(n) != Some(false) {
        return false;
    }
    // SAFETY: entity pair -> collision loaded bool (route/mod.rs:337-338,484-485).
    unsafe { n.call::<1>(COLLISION, &p) }.is_some_and(|v| v[0] as u8 != 0)
}
fn closest(n: &Natives, at: Point) -> Result<Handle, &'static str> {
    let [xy, z] = pack(at);
    // SAFETY: packed XYZ, f32 radius, wildcard 0, flags 70 -> car pair
    // (route/mod.rs:320-326, sdk/vicehook/inc/natives.h:7040, src/game.cpp:1420-1426).
    // Only after the world has settled. The reference reports a fault during load.
    unsafe { n.call::<2>(CLOSEST, &[xy, z, 3.0f32.to_bits() as u64, 0, 70]) }
        .ok_or("closest_native")
}
fn candidate(n: &Natives, car: Handle, key: u64, at: Point) -> bool {
    if car == NONE {
        return false;
    }
    // SAFETY: entity pair -> exists bool low byte (route/rush_hour.rs:340-342).
    let exists = unsafe { n.call::<1>(EXISTS, &car) }.is_some_and(|v| v[0] as u8 != 0);
    exists
        && model(n, car) == Some(key)
        && driver(n, car) == Some(NONE)
        && coords(n, car).is_some_and(|[x, y, z]| {
            (x - at[0]).hypot(y - at[1]) <= 3.0 && (z - at[2]).abs() <= 3.0
        })
}
fn seat(n: &Natives, [a, b]: Handle, [c, d]: Handle) -> bool {
    // SAFETY: ped pair, verified car pair, i32 driver -1 zero-extended, void (route/mod.rs:358-359).
    unsafe { n.call_void(SEAT, &[a, b, c, d, DRIVER]) }
}
fn forward(n: &Natives, [a, b]: Handle, speed: f32) -> bool {
    // SAFETY: car pair, f32 m/s, mandatory false, void (vise_game.hpp:946-955).
    unsafe { n.call_void(FORWARD, &[a, b, speed.to_bits() as u64, 0]) }
}
fn leave(n: &Natives, [a, b]: Handle) -> bool {
    // SAFETY: ped pair, delay_ms=0, exit_flags=0, void (vise_game.hpp:1875-1882).
    unsafe { n.call_void(LEAVE, &[a, b, 0, 0]) }
}
fn return_to_site(n: &Natives) -> bool {
    let [xy, z] = pack(site());
    // SAFETY: player 0, packed XYZ, f32 radians, five false flags, void (route/mod.rs:450-454).
    unsafe { n.call_void(TELEPORT, &[0, xy, z, 0, 0, 0, 0, 0, 0]) }
}

/// No new traffic or people this frame.
fn quiet(n: &Natives) {
    for native in DENSITY {
        // SAFETY: f32 multiplier, void (vicehook natives.h:3761-7280).
        unsafe { n.call_void(native, &[u64::from(0f32.to_bits())]) };
    }
}
/// Many cars have their radio on when the player gets in, and it drowns the engine. Answers (heard, flag, station) from before.
fn hush(n: &Natives, [a, b]: Handle, again: bool) -> Option<[u64; 3]> {
    if ![RADIO_ON, RADIO_OFF, RADIO_STATION].iter().all(|&f| n.exists(f)) {
        return None;
    }
    // SAFETY: a live car on the script tick; arguments as in the handlers named above.
    unsafe {
        let was = [n.call::<1>(RADIO_ON, &[a, b, 0])?[0] & 0xff, n.call::<1>(RADIO_ON, &[a, b, 1])?[0] & 0xff, n.call::<1>(RADIO_STATION, &[a, b])?[0]];
        if again || was[0] | was[1] != 0 {
            n.call::<1>(RADIO_OFF, &[a, b, 1])?;
        }
        Some(was)
    }
}
/// Takes away what is already there. Normally only before the first car: once an add-on is gone, its stock donor can
/// crash the title (+0x1c3a4de, see vehicle-research LOA-005). PHOENIX_DRIVE_CLEAR_EACH=1 does it before every car, to test that.
fn clear_site(n: &Natives) -> bool {
    let [xy, z] = pack(site());
    // SAFETY: packed XYZ, f32 radius, flags, void (vise_game.hpp:2876, 4206).
    n.exists(CLEAR_AREA) && unsafe { n.call_void(CLEAR_AREA, &[xy, z, u64::from(CLEAR_RADIUS.to_bits()), CLEAR_WHAT]) }
}

/// Other vehicles up to about 90 m from the test site, once a second: what drove into a test car, and from where.
/// PHOENIX_DRIVE_STRANGERS=1. The player's own car is left out.
fn strangers(n: &Natives, own: Handle) -> Vec<String> {
    let place = |car: Handle| {
        let ([x, y, z], h) = (coords(n, car)?, car_heading(n, car).unwrap_or(0.));
        Some(format!("{:#x}@{x:.0},{y:.0},{z:.0},{h:.1}/{:x}", model(n, car)?, car[0]))
    };
    views::cars_near(n, site()).into_iter().filter(|&c| c != own && c != NONE).filter_map(place).collect()
}

fn armed(dir: Option<&str>, data: &str) -> bool {
    dir.is_some_and(|d| Path::new(d).is_absolute() && d == data)
}

fn auto_env(name: &str) -> Result<Option<String>, String> {
    std::env::var_os(name)
        .map(|s| s.into_string().map_err(|_| format!("Invalid {name}")))
        .transpose()
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
struct Timing {
    start_delay: Duration,
    hold: Duration,
    look: Duration,
}
impl Timing {
    fn parse(delay: Option<&str>, hold: Option<&str>) -> Result<Self, String> {
        let seconds = |name: &str, raw: Option<&str>, max: u64| {
            let text = raw.unwrap_or("0");
            text.parse::<u64>()
                .ok()
                .filter(|&v| v <= max && text.bytes().all(|b| b.is_ascii_digit()))
                .map(Duration::from_secs)
                .ok_or_else(|| format!("Invalid {name} {text:?}, expected 0..={max} seconds"))
        };
        Ok(Self {
            start_delay: seconds(DELAY_ENV, delay, 120)?,
            hold: seconds(HOLD_ENV, hold, 40)?,
            look: Duration::ZERO,
        })
    }

    fn with_look(mut self, raw: Option<&str>) -> Result<Self, String> {
        let text = raw.unwrap_or("0");
        self.look = text
            .parse::<u64>()
            .ok()
            .filter(|&v| v <= 240 && text.bytes().all(|b| b.is_ascii_digit()))
            .map(Duration::from_secs)
            .ok_or_else(|| format!("Invalid {LOOK_ENV} {text:?}, expected 0..=240 seconds"))?;
        Ok(self)
    }

    fn item_limit(self) -> Duration {
        BASE_ITEM_LIMIT + self.hold + self.look * u32::from(views::count())
    }

    fn cleanup_at(self) -> Duration {
        self.item_limit() - CLEANUP_RESERVE
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Item {
    Gt,
    /// Key and place in PHOENIX_DRIVE_EXTRA.
    Extra(u64, u8),
    Stock,
}
impl Item {
    fn name(self) -> &'static str {
        match self {
            Self::Gt => "gt",
            Self::Extra(_, i) => ["extra", "extra2", "extra3", "extra4"][usize::from(i) % 4],
            Self::Stock => "stock",
        }
    }
}
fn sequence(raw: Option<&str>, extras: &[u64]) -> Result<VecDeque<Item>, String> {
    let mut items = VecDeque::new();
    for item in raw.unwrap_or("gt,stock").split(',') {
        match item.trim() {
            "gt" => items.push_back(Item::Gt),
            // Every extra add-on, in the order of PHOENIX_DRIVE_EXTRA.
            "extra" if !extras.is_empty() => {
                items.extend(extras.iter().zip(0..).map(|(&key, i)| Item::Extra(key, i)));
            }
            "extra" => return Err("PHOENIX_DRIVE_AUTO_SEQUENCE item extra requires PHOENIX_DRIVE_EXTRA".into()),
            "stock" => items.push_back(Item::Stock),
            other => return Err(format!("Invalid PHOENIX_DRIVE_AUTO_SEQUENCE item {other:?}")),
        }
    }
    Ok(items)
}
fn auto_key(item: Item, addon: &str, stock: &str, blista: &str) -> Option<u64> {
    match item {
        Item::Gt => spawn_key(addon, stock, blista, false),
        Item::Extra(key, _) => checked_extra_key(key, addon, stock, blista),
        Item::Stock => (stock == "vehicle" && blista == "vehicle").then_some(STOCK),
    }
}

const WAITING: u32 = 0;
const ACK: u32 = 1;
const REJECTED: u32 = 2;

// Event delivery and logging are separate from the script-thread state machine.
trait DriveEvents {
    fn info(&self, text: &str);
    fn request(&self, n: &Natives, key: u64, msg: &str) -> bool;
    fn reply(&self) -> u32;
    /// Shows review camera `step` / keeps it on screen / notes the step's time / gives it back.
    fn view(&self, n: &Natives, ped: Handle, car: Handle, step: u8);
    fn view_keep(&self, n: &Natives, car: Handle);
    fn view_close(&self, n: &Natives, ped: Handle, car: Handle, item: Item, step: u8);
    fn view_end(&self, n: Option<&Natives>, car: Handle);
}

type Outcome = Result<(), &'static str>;

#[derive(Clone, Copy, Debug, PartialEq)]
struct Hold {
    key: u64,
    car: Handle,
    ped: Handle,
    until: Duration,
    next_push: Duration,
    min_speed: f32,
    max_speed: f32,
}

impl Hold {
    // Called only with a fresh driving() sample, including the confirmation tick.
    fn sample(
        mut self,
        n: &Natives,
        elapsed: Duration,
        speed: f32,
        events: &impl DriveEvents,
    ) -> Result<Phase, &'static str> {
        self.min_speed = self.min_speed.min(speed);
        self.max_speed = self.max_speed.max(speed);
        if elapsed >= self.until {
            events.info(&format!(
                "hold_done={:#018x} min_speed={:.2} max_speed={:.2}",
                self.key, self.min_speed, self.max_speed
            ));
            return start_exit(n, self.ped, self.car, self.key, Ok(()));
        }
        if elapsed >= self.next_push {
            if !forward(n, self.car, 5.) {
                return start_exit(n, self.ped, self.car, self.key, Err("speed_native"));
            }
            // A delayed tick must not trigger a burst of catch-up pushes.
            self.next_push = elapsed + PUSH_INTERVAL;
        }
        Ok(Phase::Hold(self))
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum Phase {
    Settle(u32),
    Spawn(u64, Point),
    Find(u64, Point),
    Seat(u64, Handle),
    Look(u64, Handle, u8, Duration),
    Drive(u64, Handle, u8),
    Hold(Hold),
    Exit(Outcome, u8),
    Return(Outcome, u8),
    Done,
}

impl Phase {
    fn timeout(self) -> &'static str {
        match self {
            Self::Settle(_) => "timeout_settle",
            Self::Spawn(..) => "timeout_spawn",
            Self::Find(..) => "timeout_find",
            Self::Seat(..) => "timeout_seat",
            Self::Look(..) => "timeout_look",
            Self::Drive(..) => "timeout_drive",
            Self::Hold(_) => "timeout_hold",
            Self::Exit(..) => "timeout_exit",
            Self::Return(..) => "timeout_return",
            Self::Done => unreachable!("terminal phase is never polled"),
        }
    }

    fn step(
        self,
        item: Item,
        elapsed: Duration,
        timing: Timing,
        n: Option<&Natives>,
        events: &impl DriveEvents,
    ) -> Result<Self, &'static str> {
        // One deadline, including scene settlement, missing-player ticks and cleanup.
        if elapsed >= timing.item_limit() {
            return Err(self.timeout());
        }
        let Some((n, (ped, at, heading))) = n.and_then(|n| Some((n, player(n)?))) else {
            return match self {
                Self::Hold(_) => Err("hold_lost"),
                Self::Settle(_) => Ok(Self::Settle(0)),
                _ => Ok(self),
            };
        };
        // Never start or continue boarding if a full hold would consume cleanup time.
        let too_late = elapsed + timing.hold >= timing.cleanup_at();
        match self {
            Self::Settle(_) | Self::Find(..) if too_late => Err(self.timeout()),
            Self::Seat(key, car) | Self::Drive(key, car, _) if too_late => {
                start_exit(n, ped, car, key, Err(self.timeout()))
            }
            Self::Look(key, car, ..) if too_late => start_exit(n, ped, car, key, Err(self.timeout())),
            Self::Settle(ticks) => {
                if !ready_at_site(n, ped, at) {
                    return Ok(Self::Settle(0));
                }
                if ticks < SETTLE_TICKS {
                    return Ok(Self::Settle(ticks + 1));
                }
                // Stock retains the GT registry diagnostic even when it follows an extra.
                let (model, label) = match item {
                    Item::Extra(key, _) => (key, format!("extra={key:#018x}:")),
                    Item::Gt | Item::Stock => (GT, "phoenix77gt=".into()),
                };
                let [addon, stock, blista] = [model, STOCK, BLISTA].map(|k| status(n, k));
                events.info(&format!(
                    "auto_item={} statuses {label}{addon} phoenix={stock} blista2={blista}",
                    item.name()
                ));
                let key = auto_key(item, addon, stock, blista).ok_or("model_status")?;
                if ![
                    CLOSEST,
                    EXISTS,
                    MODEL,
                    OCCUPANT,
                    SEAT,
                    SPEED,
                    FORWARD,
                    LEAVE,
                    TELEPORT,
                    TELEPORT_UPDATE,
                ]
                .iter()
                .all(|&h| n.exists(h))
                {
                    return Err("missing_native");
                }
                // The host sends no vehicle ID. Require an empty spot before requesting.
                // Leave previous cars parked, trying other headings only if needed.
                for turn in [0., 2., 1., -1.] {
                    let angle = heading + turn * std::f32::consts::FRAC_PI_2;
                    let msg = payload(key, at, angle).ok_or("position")?;
                    let spot = ahead(at, angle);
                    if closest(n, spot)? == NONE {
                        if !events.request(n, key, &msg) {
                            return Err("request");
                        }
                        return Ok(Self::Spawn(key, spot));
                    }
                }
                Err("no_clear_spot")
            }
            Self::Spawn(key, spot) => match events.reply() {
                WAITING => Ok(self),
                ACK => Ok(Self::Find(key, spot)),
                _ => Err("spawn_event"),
            },
            Self::Find(key, spot) => {
                if !ready_at_site(n, ped, at) {
                    return Ok(self);
                }
                let car = closest(n, spot)?;
                if !candidate(n, car, key, spot) {
                    return Ok(self);
                }
                events.info(&format!(
                    "found_vehicle={key:#018x} handle={:#018x},{:#018x}",
                    car[0], car[1]
                ));
                if !seat(n, ped, car) {
                    return Err("seat_native");
                }
                Ok(Self::Seat(key, car))
            }
            Self::Seat(key, car) => {
                if driving(n, ped, key, Some(car)).is_none() {
                    return Ok(self);
                }
                events.info(&format!("seated={key:#018x}"));
                if !timing.look.is_zero() {
                    events.info(&format!("look_start lights={}", lights_on(n, car)));
                    events.view(n, ped, car, 0);
                    return Ok(Self::Look(key, car, 0, elapsed + timing.look));
                }
                if !forward(n, car, 5.) {
                    return start_exit(n, ped, car, key, Err("speed_native"));
                }
                Ok(Self::Drive(key, car, 0))
            }
            Self::Look(key, car, step, until) => {
                let seated = driving(n, ped, key, Some(car)).is_some();
                if !seated && !views::on_foot(step) {
                    return start_exit(n, ped, car, key, Err("look_lost"));
                }
                events.view_keep(n, car);
                // The next view needs the driver back in the seat.
                let next = step + 1 >= views::count() || !views::on_foot(step + 1);
                if elapsed < until || (!seated && next && elapsed < until + BOARDING) {
                    return Ok(self);
                }
                events.view_close(n, ped, car, item, step);
                let (Some(c), Some(h)) = (coords(n, car), car_heading(n, car)) else {
                    return start_exit(n, ped, car, key, Err("look_native"));
                };
                let [f, l, u] = car_frame(c, h, at);
                events.info(&format!(
                    "seat_offset={key:#018x} step={step} forward={f:.3} left={l:.3} up={u:.3}"
                ));
                if step + 1 < views::count() {
                    events.view(n, ped, car, step + 1);
                    return Ok(Self::Look(key, car, step + 1, elapsed + timing.look));
                }
                events.info(&format!("look_done={key:#018x}"));
                if !forward(n, car, 5.) {
                    return start_exit(n, ped, car, key, Err("speed_native"));
                }
                Ok(Self::Drive(key, car, 0))
            }
            Self::Drive(key, car, ticks) => {
                // Read speed on a later tick, on the very same vehicle, never the setter result.
                let speed = driving(n, ped, key, Some(car));
                if let Some(v) = speed
                    && v >= 2.0
                {
                    events.info(&format!("driver_confirmed={key:#018x} speed={v:.2}"));
                    return Hold {
                        key,
                        car,
                        ped,
                        until: elapsed + timing.hold,
                        next_push: elapsed + PUSH_INTERVAL,
                        min_speed: v,
                        max_speed: v,
                    }
                    .sample(n, elapsed, v, events);
                }
                if ticks >= 120 {
                    return start_exit(n, ped, car, key, Err(self.timeout()));
                }
                // Physics may not have taken over on the first seated frame.
                if matches!(ticks, 15 | 45) && speed.is_some() && !forward(n, car, 5.) {
                    return start_exit(n, ped, car, key, Err("speed_native"));
                }
                Ok(Self::Drive(key, car, ticks + 1))
            }
            Self::Hold(hold) => {
                if ped != hold.ped {
                    return Err("hold_lost");
                }
                let Some(v) = driving(n, ped, hold.key, Some(hold.car)) else {
                    // Exit only if still in the test car, or reset an already on-foot player.
                    return start_exit(n, ped, hold.car, hold.key, Err("hold_lost"))
                        .map_err(|_| "hold_lost");
                };
                hold.sample(n, elapsed, v, events)
            }
            Self::Exit(outcome, ticks) => {
                if riding(n, ped) != Some(NONE) {
                    return Ok(Self::Exit(outcome, 0));
                }
                if ticks < 12 {
                    return Ok(Self::Exit(outcome, ticks + 1));
                }
                if !return_to_site(n) {
                    return Err("teleport_native");
                }
                Ok(Self::Return(outcome, 0))
            }
            Self::Return(outcome, ticks) => {
                if ticks < 3 {
                    return Ok(Self::Return(outcome, ticks + 1));
                }
                if !ready_at_site(n, ped, at) {
                    return Ok(self);
                }
                // SAFETY: player 0 -> bool, once inactive and back at the stop
                // (route/mod.rs:459-460, route/tour.rs:1026-1052). Position proves arrival.
                let done =
                    unsafe { n.call::<1>(TELEPORT_UPDATE, &[0]) }.ok_or("teleport_update")?;
                events.info(&format!(
                    "back_on_foot teleport_done={}",
                    done[0] as u8 != 0
                ));
                outcome.map(|()| Self::Done)
            }
            Self::Done => unreachable!("terminal phase is never polled"),
        }
    }
}

/// A world point in a car's frame: forward, left, up metres from the car's origin.
fn car_frame(car: Point, heading: f32, p: Point) -> Point {
    let (s, c) = heading.sin_cos();
    let [dx, dy, dz] = [p[0] - car[0], p[1] - car[1], p[2] - car[2]];
    // GTA heading: forward (-sin, cos), left (-cos, -sin).
    [-dx * s + dy * c, -dx * c - dy * s, dz]
}
fn lights_on(n: &Natives, [a, b]: Handle) -> bool {
    // SAFETY: car pair, i32 mode 2 = on, void (vise_game.hpp:1051-1059).
    n.exists(LIGHTS) && unsafe { n.call_void(LIGHTS, &[a, b, 2]) }
}
fn car_heading(n: &Natives, car: Handle) -> Option<f32> {
    // SAFETY: entity pair -> low f32 radians (vise_game.hpp:532-537).
    Some(f32::from_bits(unsafe { n.call::<1>(HEADING, &car) }?[0] as u32))
}

fn start_exit(
    n: &Natives,
    ped: Handle,
    car: Handle,
    key: u64,
    outcome: Outcome,
) -> Result<Phase, &'static str> {
    let current = riding(n, ped).ok_or("exit_vehicle")?;
    if current != NONE {
        if current != car || model(n, car) != Some(key) {
            return Err("vehicle_changed");
        }
        if driver(n, car) == Some(ped) && !forward(n, car, 0.) {
            return Err("stop_native");
        }
        if !leave(n, ped) {
            return Err("leave_native");
        }
    }
    Ok(Phase::Exit(outcome, 0))
}

struct Auto {
    items: VecDeque<Item>,
    timing: Timing,
    first_ready: Option<Instant>,
    phase: Phase,
    started: Option<Instant>,
    summary: String,
    pass: usize,
    fail: usize,
}
impl Auto {
    fn new(items: VecDeque<Item>, timing: Timing) -> Self {
        Self {
            items,
            timing,
            first_ready: None,
            phase: Phase::Settle(0),
            started: None,
            summary: String::new(),
            pass: 0,
            fail: 0,
        }
    }

    // True exactly once per completed item. The caller publishes the final report.
    fn tick(&mut self, now: Instant, n: Option<&Natives>, events: &impl DriveEvents) -> bool {
        let Some(&item) = self.items.front() else {
            return false;
        };
        // Delay only the first item. Neither boot nor this gate uses an item's budget.
        if self.started.is_none() {
            if n.is_none() {
                return false;
            }
            if now.duration_since(*self.first_ready.get_or_insert(now)) < self.timing.start_delay {
                return false;
            }
        }
        let elapsed = now.duration_since(*self.started.get_or_insert(now));
        let next = self.phase.step(item, elapsed, self.timing, n, events);
        // However the look phase ends, the player's own camera comes back.
        if let Phase::Look(_, car, ..) = self.phase
            && !matches!(next, Ok(Phase::Look(..)))
        {
            events.view_end(n, car);
        }
        let result = match next {
            Ok(Phase::Done) => {
                self.pass += 1;
                "pass".to_string()
            }
            Err(reason) => {
                self.fail += 1;
                // Cleanup errors cannot turn a lost verification into a different result.
                let reason = match self.phase {
                    Phase::Exit(Err("hold_lost"), _) | Phase::Return(Err("hold_lost"), _) => {
                        "hold_lost"
                    }
                    _ => reason,
                };
                format!("fail:{reason}")
            }
            Ok(next) => {
                self.phase = next;
                return false;
            }
        };
        let mut done = format!("auto_item_done={} result={result}", item.name());
        if let Item::Extra(key, _) = item {
            done.push_str(&format!(" key={key:#018x}"));
        }
        events.info(&done);
        self.summary
            .push_str(&format!("{}={result}\n", item.name()));
        self.items.pop_front();
        self.phase = Phase::Settle(0);
        self.started = None;
        true
    }
}

unsafe extern "C" fn press(user: usize, _: ConfigId) {
    // SAFETY: stable Test address from register through shutdown (SDK lib.rs:453-456).
    if let Some(t) = unsafe { (user as *const Test).as_ref() } {
        t.manual.store(GT, Ordering::Release);
    }
}
unsafe extern "C" fn press_extra<const I: usize>(user: usize, _: ConfigId) {
    // SAFETY: stable Test address from register through shutdown (SDK lib.rs:453-456).
    if let Some(t) = unsafe { (user as *const Test).as_ref() } {
        t.manual.store(t.extras.get(I).copied().unwrap_or(0), Ordering::Release);
    }
}
/// Up to four add-on keys, comma-separated; each gets a button in a manual run.
fn extra_keys(value: Option<&str>) -> Result<Vec<u64>, String> {
    let keys: Vec<u64> = value.map_or(Ok(vec![]), |v| v.split(',').map(|k| extra_key(Some(k.trim()))).collect())?;
    if keys.len() > 4 { Err("At most four PHOENIX_DRIVE_EXTRA keys".into()) } else { Ok(keys) }
}
/// A second add-on key: hex, nonzero and not the GT.
fn extra_key(value: Option<&str>) -> Result<u64, String> {
    let Some(v) = value else { return Ok(0) };
    let key = u64::from_str_radix(v.trim_start_matches("0x"), 16)
        .map_err(|_| "Invalid PHOENIX_DRIVE_EXTRA".to_string())?;
    if key == 0 || key == GT {
        return Err("Invalid PHOENIX_DRIVE_EXTRA".into());
    }
    Ok(key)
}
/// The manual request: the GT path, or the extra add-on under the same stock checks.
fn manual_key(wanted: u64, gt: &str, extra: &str, stock: &str, blista: &str) -> Option<u64> {
    if wanted == GT {
        return spawn_key(gt, stock, blista, false);
    }
    checked_extra_key(wanted, extra, stock, blista)
}
fn checked_extra_key(wanted: u64, extra: &str, stock: &str, blista: &str) -> Option<u64> {
    (wanted != 0 && extra == "vehicle" && stock == "vehicle" && blista == "vehicle").then_some(wanted)
}
unsafe extern "C" fn result(user: usize, _: Utf8, payload: Utf8) {
    // SAFETY: stable Test address from register through shutdown (SDK lib.rs:453-456).
    let Some(t) = (unsafe { (user as *const Test).as_ref() }) else {
        return;
    };
    let key = t.pending.swap(0, Ordering::AcqRel);
    if key == 0 {
        return;
    }
    // SAFETY: borrow the event bytes only during delivery (SDK lib.rs:98-103, mods/events.rs:159-161).
    let msg = unsafe { payload.text(1024) }.unwrap_or("invalid response");
    // This event has no request ID. It never proves the vehicle's identity.
    t.host.log(
        LogLevel::Info,
        &format!("spawn_event={msg} pending_key={key:#018x}"),
    );
    if t.auto.is_some() {
        t.reply
            .store(if msg == "ok" { ACK } else { REJECTED }, Ordering::Release);
    }
}
impl DriveEvents for Test {
    fn info(&self, text: &str) {
        self.host.log(LogLevel::Info, text);
    }
    fn request(&self, n: &Natives, key: u64, msg: &str) -> bool {
        self.info(&format!(
            "request={key:#018x} loaded_before={:?}",
            predicate(n, LOADED, key)
        ));
        if self.quiet && (!self.once.swap(true, Ordering::AcqRel) || self.clear_each) {
            self.info(&format!("site_cleared={}", clear_site(n)));
        }
        self.loaded.store(false, Ordering::Release);
        self.reply.store(WAITING, Ordering::Release);
        self.pending.store(key, Ordering::Release);
        if !self.host.events().emit("pengvin:spawn_vehicle", msg, 0) {
            self.pending.store(0, Ordering::Release);
            self.host.log(LogLevel::Warn, "Host rejected request");
            return false;
        }
        true
    }
    fn reply(&self) -> u32 {
        self.reply.load(Ordering::Acquire)
    }
    fn view(&self, n: &Natives, ped: Handle, car: Handle, step: u8) {
        let (Ok(mut rig), Some(heading)) = (self.rig.lock(), car_heading(n, car)) else { return };
        self.info(&rig.show(&self.host, n, ped, car, heading, step));
    }
    fn view_keep(&self, n: &Natives, car: Handle) {
        if let (Ok(mut rig), Some(heading)) = (self.rig.lock(), car_heading(n, car)) {
            rig.keep(&self.host, n, car, heading);
        }
    }
    fn view_close(&self, n: &Natives, ped: Handle, car: Handle, item: Item, step: u8) {
        use std::io::Write;
        if let Some(bones) = car_heading(n, car).and_then(|h| views::skeleton(n, ped, car, h)) {
            self.info(&format!("bones={} step={step} {bones}", item.name()));
        }
        let Ok(mut rig) = self.rig.lock() else { return };
        for line in rig.spins.drain(..) {
            self.info(&format!("wheels={} step={step} {line}", item.name()));
        }
        let line = format!("{}\t{}", item.name(), rig.window(step));
        let out = Path::new(self.host.data_dir()).join("views.tsv");
        let done = std::fs::OpenOptions::new().create(true).append(true).open(out)
            .and_then(|mut f| f.write_all(line.as_bytes()));
        if let Err(err) = done {
            self.host.log(LogLevel::Warn, &format!("views.tsv write failed: {err}"));
        }
    }
    fn view_end(&self, n: Option<&Natives>, car: Handle) {
        let Ok(mut rig) = self.rig.lock() else { return };
        // Off the script thread the title may not be called; the next look phase cleans up.
        let Some(n) = n else { return };
        if let Some(done) = rig.end(&self.host, n, Some(car)) {
            self.info(&done);
        }
    }
}
impl NativeMod for Test {
    fn init(host: Host) -> Result<Self, String> {
        if host.title_timestamp() != 0x6af783d4 || host.title_image_size() != 0x0b06d000 {
            return Err("Expected build 1.0.2.1".into());
        }
        let enabled = |name| armed(std::env::var(name).ok().as_deref(), host.data_dir());
        let control = enabled("PHOENIX_STOCK_TEST_DIR");
        let extras = extra_keys(auto_env("PHOENIX_DRIVE_EXTRA")?.as_deref())?;
        views::select(auto_env("PHOENIX_DRIVE_VIEWS")?.as_deref())?;
        let auto = if enabled("PHOENIX_DRIVE_AUTO_DIR") {
            let items = sequence(auto_env("PHOENIX_DRIVE_AUTO_SEQUENCE")?.as_deref(), &extras)?;
            let timing = Timing::parse(
                auto_env(DELAY_ENV)?.as_deref(),
                auto_env(HOLD_ENV)?.as_deref(),
            )?
            .with_look(auto_env(LOOK_ENV)?.as_deref())?;
            Some(Mutex::new(Auto::new(items, timing)))
        } else {
            None
        };
        if auto.is_some() && !views::stage(&host) {
            host.log(LogLevel::Warn, "review cameras: the stop call could not be hooked, pictures may flicker");
        }
        if auto.is_some() && !sound::stage(&host) {
            host.log(LogLevel::Warn, "sound records: the picking call could not be hooked");
        }
        if auto.is_some() && let Some(done) = dents::start(&host) {
            host.log(LogLevel::Info, &format!("dents watched: {done}, breaks watched: {:?}", breaks::start(&host)));
        }
        if auto.is_some() && let Some(done) = wheels::start(&host) {
            host.log(LogLevel::Info, &format!("wheels watched: {done}"));
        }
        if auto.is_some() && let Some(done) = shop::start(&host) {
            host.log(LogLevel::Info, &format!("workshop lists watched: {done}"));
        }
        if (auto.is_some() || std::env::var_os("PHOENIX_ITEMS_FILE").is_some()) && let Some(done) = item::start(&host) {
            host.log(LogLevel::Info, &format!("own shop items: {done:?}"));
        }
        Ok(Self {
            host,
            control,
            quiet: auto.is_some() && auto_env(TRAFFIC_ENV)?.is_none(),
            clear_each: auto_env(CLEAR_ENV)?.is_some(),
            strangers: auto_env(STRANGERS_ENV)?.is_some(),
            bags: auto.is_some() && std::env::var_os("PHOENIX_BAG").is_some(),
            hush: auto.is_some() && std::env::var_os("PHOENIX_SOUND").is_some() && std::env::var_os("PHOENIX_RADIO").is_none(),
            radio: Mutex::new(None),
            buyer: Mutex::new(auto.as_ref().and_then(|_| buy::Buyer::new())),
            auto,
            rig: Mutex::default(),
            reply: AtomicU32::new(WAITING),
            manual: AtomicU64::new(0),
            extras,
            theirs: AtomicU64::new(0),
            settled: AtomicU32::new(0),
            once: AtomicBool::new(false),
            subscription: AtomicU64::new(0),
            pending: AtomicU64::new(0),
            watch: Mutex::new(None),
            loaded: AtomicBool::new(false),
        })
    }
    fn register(&self, host: Host) -> Result<(), String> {
        let ptr = std::ptr::from_ref(self) as usize;
        let id = host
            .events()
            .subscribe("pengvin:spawn_vehicle_result", result, ptr)
            .ok_or("no result event")?;
        self.subscription.store(id, Ordering::Release);
        if self.auto.is_none() && !self.control {
            host.config().register_button("drive","Check and spawn Phoenix GT",
            "On foot in an open area, leave six metres clear ahead. Requires the GT to be registered.",press,ptr).ok_or("no test button")?;
            // PHOENIX_DRIVE_NAMES: what the buttons say, in the order of the keys.
            let names = std::env::var("PHOENIX_DRIVE_NAMES").unwrap_or_default();
            let mut names = names.split(',').map(str::trim);
            for ((key, press), _) in [("extra", press_extra::<0> as unsafe extern "C" fn(usize, ConfigId)), ("extra2", press_extra::<1>), ("extra3", press_extra::<2>), ("extra4", press_extra::<3>)].into_iter().zip(&self.extras) {
                let name = names.next().filter(|n| !n.is_empty()).unwrap_or("imported car");
                host.config().register_button(key, &format!("Check and spawn {name}"),
                "On foot in an open area, leave six metres clear ahead. The car counts as yours, so workshops take it.",press,ptr).ok_or("no extra button")?;
            }
        }
        host.log(
            LogLevel::Info,
            if self.auto.is_some() {
                "Isolated stage 4 drive sequence armed"
            } else if self.control {
                "Isolated stock control armed"
            } else {
                "Manual GT test ready"
            },
        );
        Ok(())
    }
    fn tick(&self, frame: u32, _dt: f64, ready: bool) {
        if ready && !parts::done() && self.host.natives().on_script_thread() {
            parts::once(&self.host).iter().for_each(|l| self.info(l));
        }
        if ready && frame % 32 == 0 && self.host.natives().on_script_thread() {
            parts::keep_lists(&self.host).iter().for_each(|l| self.info(l));
            parts::looks().iter().for_each(|l| self.info(l));
            skins::look(&self.host).iter().for_each(|l| self.info(l));
        }
        if let Some(auto) = &self.auto {
            let Ok(mut run) = auto.try_lock() else { return };
            if run.items.is_empty() {
                return;
            }
            for line in sound::news().into_iter().chain(sound::still(&self.host)).chain(item::news()).chain(dents::news()).chain(breaks::news()).chain(wheels::news()).chain(shop::news()) {
                self.info(&line);
            }
            let n = self.host.natives();
            if self.quiet && ready && n.on_script_thread() {
                quiet(&n);
            }
            if self.hush && ready && n.on_script_thread()
                && let Some(car) = player(&n).and_then(|(p, _, _)| riding(&n, p)).filter(|c| *c != NONE)
                && let Ok(mut last) = self.radio.try_lock()
            {
                let now = (car, hush(&n, car, frame % 30 == 0));
                if *last != Some(now) {
                    *last = Some(now);
                    self.info(&match now.1 {
                        Some([on, flag, station]) => format!("radio car={:x} on={on} flag={flag} station={station:08x}, turned off", car[0]),
                        None => "radio calls missing".into(),
                    });
                }
            }
            if ready && n.on_script_thread()
                && let Some(car) = player(&n).and_then(|(p, _, _)| riding(&n, p)).filter(|c| *c != NONE)
                && let Some(model) = model(&n, car)
            {
                if self.auto.is_none() && !self.control && self.extras.contains(&model) && self.theirs.swap(car[0], Ordering::Relaxed) != car[0] {
                    views::make_theirs(&n, car);
                    self.info(&format!("car={:x} counts as the player's", car[0]));
                }
                if let Some(line) = sound::car(&self.host, model).and_then(|c| trunk::news(&self.host, model, c)) {
                    self.info(&line);
                }
            }
            if self.bags && ready && n.on_script_thread() && let Some((ped, _, _)) = player(&n) && let Some(line) = bag::tick(&self.host, &n, ped) {
                self.info(&line);
            }
            if self.strangers && frame % 60 == 0 && ready && n.on_script_thread() {
                let own = player(&n).and_then(|(p, _, _)| riding(&n, p)).unwrap_or(NONE);
                // Asked while the world still loads, CLOSEST faults and then answers nothing for the rest of the run.
                let found = if own == NONE { Vec::new() } else { strangers(&n, own) };
                if !found.is_empty() {
                    self.info(&format!("strangers {}", found.join(" ")));
                }
            }
            if ready && n.on_script_thread() && let Ok(mut buyer) = self.buyer.try_lock() && let Some(b) = buyer.as_mut() {
                for line in b.tick(&self.host, &n) {
                    self.info(&line);
                }
            }
            if run.tick(
                Instant::now(),
                (ready && n.on_script_thread()).then_some(&n),
                self,
            ) {
                self.pending.store(0, Ordering::Release);
                if run.items.is_empty() {
                    let out = Path::new(self.host.data_dir()).join("stage4-result.txt");
                    if let Err(err) = std::fs::write(out, &run.summary) {
                        self.host.log(
                            LogLevel::Warn,
                            &format!("stage4-result.txt write failed: {err}"),
                        );
                    }
                    self.info(&format!("auto_done pass={} fail={}", run.pass, run.fail));
                }
            }
            return;
        }
        if !ready {
            self.settled.store(0, Ordering::Relaxed);
            return;
        }
        let n = self.host.natives();
        if !n.on_script_thread() {
            return;
        }
        let Ok(mut watch) = self.watch.try_lock() else {
            return;
        };
        if let Some((key, start)) = *watch {
            if start.elapsed().as_secs() > 65 {
                *watch = None;
                self.pending.store(0, Ordering::Release);
                self.host
                    .log(LogLevel::Warn, "No driving confirmation before timeout");
            } else if frame.is_multiple_of(12) {
                if !self.loaded.load(Ordering::Acquire) && predicate(&n, LOADED, key) == Some(true)
                {
                    self.loaded.store(true, Ordering::Release);
                    self.host
                        .log(LogLevel::Info, &format!("streamed={key:#018x}"));
                }
                if let Some((p, _, _)) = player(&n)
                    && let Some(v) = driving(&n, p, key, None)
                    && v >= 2.0
                {
                    self.host.log(
                        LogLevel::Info,
                        &format!("driver_confirmed={key:#018x} speed={v:.2}"),
                    );
                    self.host
                        .toast("Driver and moving vehicle model confirmed", 3500);
                    *watch = None;
                }
            }
            return;
        }
        if self.control && self.once.load(Ordering::Acquire) {
            return;
        }
        let wanted = if self.control { 0 } else { self.manual.swap(0, Ordering::AcqRel) };
        if !self.control && wanted == 0 {
            return;
        }
        let Some((p, at, heading)) = player(&n) else {
            return;
        };
        if self.control {
            if !at_site(at) {
                self.settled.store(0, Ordering::Relaxed);
                return;
            }
            if self.settled.fetch_add(1, Ordering::Relaxed) < SETTLE_TICKS {
                return;
            }
            self.once.store(true, Ordering::Release);
        }
        let [gt, stock, blista] = [GT, STOCK, BLISTA].map(|k| status(&n, k));
        let extra = if wanted != 0 && wanted != GT { status(&n, wanted) } else { "unused" };
        self.host.log(
            LogLevel::Info,
            &format!("phoenix77gt={gt} phoenix={stock} blista2={blista} extra={wanted:#018x}:{extra}"),
        );
        let checked = if self.control {
            spawn_key(gt, stock, blista, true)
        } else {
            manual_key(wanted, gt, extra, stock, blista)
        };
        let Some(key) = checked else {
            self.host.toast(
                "GT registration or stock checks failed. No vehicle requested.",
                4000,
            );
            return;
        };
        if !n.exists(RIDING) || riding(&n, p) != Some(NONE) {
            self.host
                .log(LogLevel::Warn, "Player on foot not confirmed");
            self.host.toast("Stand on foot and try again", 3000);
            return;
        }
        let Some(msg) = payload(key, at, heading) else {
            return;
        };
        if !self.request(&n, key, &msg) {
            return;
        }
        *watch = Some((key, Instant::now()));
        self.host.toast(
            if self.control {
                "Stock Phoenix control requested"
            } else {
                "Vehicle requested. Enter and drive to verify."
            },
            3000,
        );
    }
    fn shutdown(&self) {
        let id = self.subscription.swap(0, Ordering::AcqRel);
        if id != 0 {
            self.host.events().unsubscribe(id);
        }
    }
}
declare_mod!(Test);
#[cfg(test)]
mod tests {
    use super::*;
    const FURAI: u64 = 0xbcf45e791ef57937;

    #[test]
    fn a_place_is_three_numbers() {
        assert_eq!(place("-652.87, -182.82,2.39"), Some([-652.87, -182.82, 2.39]));
        assert_eq!((place("1,2"), place("1,2,nan"), place("a,b,c")), (None, None, None));
    }
    #[test]
    fn extra_add_on_is_checked_like_the_gt() {
        let k = 0x1234;
        assert_eq!(manual_key(k, "absent", "vehicle", "vehicle", "vehicle"), Some(k));
        for s in ["absent", "unknown", "other"] {
            assert_eq!(manual_key(k, "vehicle", s, "vehicle", "vehicle"), None);
            assert_eq!(manual_key(k, "vehicle", "vehicle", s, "vehicle"), None);
        }
        assert_eq!(manual_key(0, "vehicle", "vehicle", "vehicle", "vehicle"), None);
        assert_eq!(manual_key(GT, "vehicle", "unused", "vehicle", "vehicle"), Some(GT));
        assert_eq!(extra_key(None), Ok(0));
        assert_eq!(extra_keys(Some("0x4d2,0x10")), Ok(vec![0x4d2, 0x10]));
        assert!(extra_keys(Some("1,2,3,4,5")).is_err() && extra_keys(Some("1,")).is_err());
        let both = sequence(Some("extra,stock"), &[0x4d2, 0x10]).unwrap();
        assert_eq!(both, [Item::Extra(0x4d2, 0), Item::Extra(0x10, 1), Item::Stock]);
        assert_eq!((both[0].name(), both[1].name()), ("extra", "extra2"));
        assert_eq!(extra_key(Some("0x00000000000004d2")), Ok(0x4d2));
        for bad in ["", "0", "zz", "0xe9b6581308773ed5"] {
            assert!(extra_key(Some(bad)).is_err());
        }
    }
    #[test]
    fn manual_never_falls_back() {
        for s in ["absent", "unknown", "other"] {
            assert_eq!(spawn_key(s, "vehicle", "vehicle", false), None);
            assert_eq!(spawn_key("vehicle", s, "vehicle", false), None);
            assert_eq!(spawn_key("vehicle", "vehicle", s, false), None);
        }
        assert_eq!(spawn_key("vehicle", "vehicle", "vehicle", false), Some(GT));
        assert_eq!(spawn_key("absent", "vehicle", "vehicle", true), Some(STOCK));
        assert_eq!(spawn_key("vehicle", "vehicle", "vehicle", true), None);
    }
    #[test]
    fn exact_key_and_position() {
        assert_eq!(
            payload(GT, [1., 2., 3.], 0.).as_deref(),
            Some("0xe9b6581308773ed5 1 8 3 0")
        );
        assert!(payload(GT, [0.; 3], 0.).is_none());
        assert!(payload(GT, [1., 2., 3.], f32::NAN).is_none());
    }

    #[test]
    fn auto_requires_exact_absolute_directory() {
        assert!(armed(Some("/scene/data"), "/scene/data"));
        assert!(!armed(None, "/scene/data"));
        assert!(!armed(Some("data"), "data"));
        assert!(!armed(Some("/scene/data/"), "/scene/data"));
        assert!(!armed(Some("/other/data"), "/scene/data"));
    }

    #[test]
    fn start_delay_and_hold_are_bounded_whole_seconds() {
        assert_eq!(Timing::parse(None, None).unwrap(), Timing::default());
        assert_eq!(
            Timing::parse(Some("0"), Some("0")).unwrap(),
            Timing::default()
        );
        let max = Timing::parse(Some("120"), Some("40")).unwrap();
        assert_eq!(max.start_delay, Duration::from_secs(120));
        assert_eq!(max.hold, Duration::from_secs(40));
        assert!(
            Timing::parse(Some("121"), None)
                .unwrap_err()
                .contains(DELAY_ENV)
        );
        assert!(
            Timing::parse(None, Some("41"))
                .unwrap_err()
                .contains(HOLD_ENV)
        );
        for bad in ["", "-1", "1.5", " 3", "4s", "18446744073709551616"] {
            assert!(Timing::parse(Some(bad), None).is_err());
            assert!(Timing::parse(None, Some(bad)).is_err());
        }
    }

    #[test]
    fn delay_is_once_from_first_ready_and_each_item_gets_its_own_budget() {
        for (hold, limit) in [("0", 75), ("20", 95), ("40", 115)] {
            let timing = Timing::parse(Some("120"), Some(hold)).unwrap();
            assert_eq!(timing.item_limit(), Duration::from_secs(limit));
            assert_eq!(timing.cleanup_at(), Duration::from_secs(limit - 10));
        }
        let n = native_fixture();
        let events = Events::default();
        let timing = Timing::parse(Some("120"), Some("40")).unwrap();
        let mut run = Auto::new(sequence(None, &[]).unwrap(), timing);
        let now = Instant::now();
        assert!(!run.tick(now, None, &events));
        let ready = now + Duration::from_secs(200);
        let begin = ready + timing.start_delay;
        assert!(!run.tick(ready, Some(&n), &events));
        assert!(!run.tick(begin - Duration::from_millis(1), Some(&n), &events));
        assert_eq!(run.started, None);
        WORLD.with_borrow(|w| assert!(w.calls.is_empty()));
        assert!(!run.tick(begin, Some(&n), &events));
        assert_eq!(run.started, Some(begin));
        assert_eq!(run.phase, Phase::Settle(1));
        assert!(!run.tick(begin + Duration::from_secs(114), None, &events));
        let end = begin + Duration::from_secs(115);
        assert!(run.tick(end, None, &events));
        assert_eq!(run.summary, "gt=fail:timeout_settle\n");
        assert!(!run.tick(end, Some(&n), &events));
        assert_eq!(run.started, Some(end));
        assert_eq!(run.phase, Phase::Settle(1));
    }

    #[test]
    fn sequence_is_ordered_and_rejects_invalid_items() {
        use Item::{Gt, Stock};
        assert_eq!(sequence(None, &[]).unwrap(), [Gt, Stock]);
        assert_eq!(
            sequence(Some("stock, gt,stock"), &[]).unwrap(),
            [Stock, Gt, Stock]
        );
        assert_eq!(sequence(Some("gt"), &[]).unwrap(), [Gt]);
        assert_eq!((Gt.name(), Stock.name()), ("gt", "stock"));
        for bad in ["", "GT", "stock,", "gt,,stock", "gt,other", "phoenix"] {
            assert!(sequence(Some(bad), &[]).is_err());
        }
    }

    #[test]
    fn extra_sequence_binds_the_configured_key_only_when_requested() {
        use Item::{Extra, Gt, Stock};
        let key = extra_key(Some("0xbcf45e791ef57937")).unwrap();
        assert_eq!(sequence(None, &[key]).unwrap(), [Gt, Stock]);
        assert_eq!(
            sequence(Some("extra, stock,gt, extra"), &[key]).unwrap(),
            [Extra(FURAI, 0), Stock, Gt, Extra(FURAI, 0)]
        );
        assert_eq!(sequence(Some("extra"), &[0x1234]).unwrap(), [Extra(0x1234, 0)]);
    }

    #[test]
    fn extra_sequence_requires_the_extra_environment_variable() {
        let missing = extra_keys(None).unwrap();
        for raw in ["extra", "gt, extra,stock"] {
            let err = sequence(Some(raw), &missing).unwrap_err();
            assert!(err.contains("PHOENIX_DRIVE_EXTRA"));
        }
    }

    #[test]
    fn auto_extra_requires_all_three_vehicle_checks() {
        let item = Item::Extra(FURAI, 0);
        let good = "vehicle";
        assert_eq!(auto_key(item, good, good, good), Some(FURAI));
        assert_eq!(auto_key(Item::Extra(0, 0), good, good, good), None);
        for bad in ["absent", "unknown", "other"] {
            assert_eq!(auto_key(item, bad, good, good), None);
            assert_eq!(auto_key(item, good, bad, good), None);
            assert_eq!(auto_key(item, good, good, bad), None);
        }
    }

    #[test]
    fn only_auto_stock_ignores_addon_status() {
        let good = "vehicle";
        assert_eq!(auto_key(Item::Gt, good, good, good), Some(GT));
        for gt in [good, "absent", "unknown", "other"] {
            assert_eq!(auto_key(Item::Stock, gt, good, good), Some(STOCK));
        }
        for bad in ["absent", "unknown", "other"] {
            assert_eq!(auto_key(Item::Gt, bad, good, good), None);
            for item in [Item::Gt, Item::Stock] {
                assert_eq!(auto_key(item, good, bad, good), None);
                assert_eq!(auto_key(item, good, good, bad), None);
            }
        }
    }

    #[test]
    fn car_frame_axes() {
        use std::f32::consts::FRAC_PI_2;
        // Heading 0 faces north: a point 1 m north and 2 m west is 1 forward, 2 left.
        let p = car_frame([10., 20., 5.], 0., [8., 21., 5.5]);
        assert!((p[0] - 1.).abs() < 1e-5 && (p[1] - 2.).abs() < 1e-5 && (p[2] - 0.5).abs() < 1e-5);
        // Facing west (heading +pi/2), a point 1 m west is 1 m forward.
        let q = car_frame([0.; 3], FRAC_PI_2, [-1., 0., 0.]);
        assert!((q[0] - 1.).abs() < 1e-5 && q[1].abs() < 1e-5);
        assert_eq!(Timing::default().with_look(Some("3")).unwrap().look, Duration::from_secs(3));
        assert!(Timing::default().with_look(Some("241")).is_err());
    }

    #[test]
    fn packed_xyz_and_site_geometry() {
        let xyz = [1., -2., 3.];
        assert_eq!(pack(xyz), [0xc0000000_3f800000, 0x40400000]);
        assert_eq!(unpack([0xc0000000_3f800000, 0xfeedface_40400000]), xyz);
        assert_eq!(unpack(pack(SITE)), SITE);
        assert_eq!(ahead(SITE, 0.), [SITE[0], SITE[1] + 6., SITE[2]]);
        assert_eq!(
            ahead(SITE, std::f32::consts::FRAC_PI_2),
            [SITE[0] - 6., SITE[1], SITE[2]]
        );
        assert!(at_site([SITE[0] + 4., SITE[1], SITE[2] - 3.]));
        assert!(!at_site([SITE[0] + 3., SITE[1] + 3., SITE[2]]));
        assert!(!at_site([SITE[0], SITE[1], SITE[2] + 3.]));
        assert!(!at_site([f32::NAN, SITE[1], SITE[2]]));
    }

    use std::cell::{Cell, RefCell};

    #[derive(Default)]
    struct Events {
        logs: RefCell<Vec<String>>,
        requests: RefCell<Vec<String>>,
        reply: Cell<u32>,
        views: RefCell<Vec<String>>,
    }
    impl DriveEvents for Events {
        fn info(&self, text: &str) {
            self.logs.borrow_mut().push(text.to_owned());
        }
        fn request(&self, _: &Natives, key: u64, msg: &str) -> bool {
            assert!(msg.starts_with(&format!("{key:#018x} ")));
            self.requests.borrow_mut().push(msg.to_owned());
            self.reply.set(WAITING);
            true
        }
        fn reply(&self) -> u32 {
            self.reply.get()
        }
        fn view(&self, _: &Natives, _: Handle, _: Handle, step: u8) {
            self.views.borrow_mut().push(format!("show {step}"));
        }
        fn view_keep(&self, _: &Natives, _: Handle) {}
        fn view_close(&self, _: &Natives, _: Handle, _: Handle, item: Item, step: u8) {
            self.views.borrow_mut().push(format!("close {} {step}", item.name()));
        }
        fn view_end(&self, _: Option<&Natives>, _: Handle) {
            self.views.borrow_mut().push("end".into());
        }
    }

    #[test]
    fn hard_deadline_covers_every_phase_even_without_a_player() {
        let events = Events::default();
        for (phase, reason) in [
            (Phase::Settle(64), "timeout_settle"),
            (Phase::Spawn(GT, SITE), "timeout_spawn"),
            (Phase::Find(GT, SITE), "timeout_find"),
            (Phase::Seat(GT, CAR), "timeout_seat"),
            (Phase::Drive(GT, CAR, 1), "timeout_drive"),
            (Phase::Exit(Ok(()), 0), "timeout_exit"),
            (Phase::Return(Ok(()), 3), "timeout_return"),
        ] {
            assert_eq!(
                phase.step(
                    Item::Gt,
                    Duration::from_secs(75),
                    Timing::default(),
                    None,
                    &events
                ),
                Err(reason)
            );
        }
        let n = native_fixture();
        let mut run = Auto::new(sequence(None, &[]).unwrap(), Timing::default());
        let now = Instant::now();
        assert!(!run.tick(now, Some(&n), &events));
        run.phase = Phase::Spawn(GT, SITE);
        assert!(!run.tick(now + Duration::from_secs(74), None, &events));
        assert!(run.tick(now + Duration::from_secs(75), None, &events));
        assert_eq!(run.summary, "gt=fail:timeout_spawn\n");
        assert_eq!(run.items, [Item::Stock]);
        assert!(!run.tick(now + Duration::from_secs(76), None, &events));
        assert_eq!((run.pass, run.fail), (0, 1));
    }

    // Exercise the actual SDK cell interface offline. Setters do not change the
    // returned observations, so no setter can manufacture its own confirmation.
    const PED: Handle = [0xab, 0x11];
    const CAR: Handle = [0xab, 0x22];
    #[derive(Default)]
    struct World {
        nearest: Handle,
        key: u64,
        pos: Point,
        riding: Handle,
        driver: Handle,
        speed: f32,
        teleporting: bool,
        calls: Vec<(u64, Vec<u64>, usize)>,
    }
    thread_local! { static WORLD: RefCell<World> = RefCell::default(); }

    fn native_fixture() -> Natives {
        unsafe extern "C" fn resolve(_: Utf8) -> u64 {
            0
        }
        extern "C" fn exists(_: u64) -> bool {
            true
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
            // SAFETY: SDK hooks.rs:615-624,640-641 pass a borrowed Rust slice for this call.
            let args = unsafe { std::slice::from_raw_parts(args, len) };
            WORLD.with_borrow_mut(|w| {
                w.calls.push((hash, args.to_vec(), cap));
                let cells = match hash {
                    PLAYER => PED,
                    COORDS if args.starts_with(&CAR) => pack(w.pos),
                    COORDS => pack(SITE),
                    RIDING => w.riding,
                    COLLISION | VALID | VEHICLE | EXISTS | TELEPORT_UPDATE => [1, 0],
                    CLOSEST => w.nearest,
                    MODEL => [w.key, 0],
                    OCCUPANT => w.driver,
                    SPEED => [w.speed.to_bits() as u64, 0],
                    TELEPORT_ACTIVE => [w.teleporting as u64, 0],
                    HEADING | SEAT | FORWARD | LEAVE | TELEPORT => NONE,
                    _ => return false,
                };
                if cap > cells.len() {
                    return false;
                }
                if cap > 0 {
                    // SAFETY: SDK hooks.rs:615-624,631-633 provides cap writable cells, distinct from cells.
                    unsafe { std::ptr::copy_nonoverlapping(cells.as_ptr(), out, cap) };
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

    #[test]
    fn rejected_gt_never_seats_and_stock_gets_a_new_request() {
        let n = native_fixture();
        let events = Events::default();
        let mut run = Auto::new(sequence(None, &[]).unwrap(), Timing::default());
        let tick = |run: &mut Auto| run.tick(Instant::now(), Some(&n), &events);
        run.phase = Phase::Settle(SETTLE_TICKS);
        WORLD.with_borrow_mut(|w| w.riding = CAR);
        tick(&mut run);
        assert_eq!(run.phase, Phase::Settle(0));
        WORLD.with_borrow_mut(|w| w.riding = NONE);
        for _ in 0..=SETTLE_TICKS {
            tick(&mut run);
        }
        events.reply.set(REJECTED);
        assert!(tick(&mut run));
        assert_eq!(run.summary, "gt=fail:spawn_event\n");
        for _ in 0..=SETTLE_TICKS {
            tick(&mut run);
        }
        assert_eq!(run.phase, Phase::Spawn(STOCK, ahead(SITE, 0.)));
        assert_eq!(events.reply(), WAITING);
        assert_eq!(
            *events.requests.borrow(),
            [
                payload(GT, SITE, 0.).unwrap(),
                payload(STOCK, SITE, 0.).unwrap()
            ]
        );
        WORLD.with_borrow(|w| assert!(!w.calls.iter().any(|c| c.0 == SEAT)));
    }

    #[test]
    fn refuses_occupied_spawn_points_and_cleans_up_a_stalled_drive() {
        let n = native_fixture();
        let events = Events::default();
        let step = |phase: Phase| {
            phase.step(
                Item::Gt,
                Duration::ZERO,
                Timing::default(),
                Some(&n),
                &events,
            )
        };
        WORLD.with_borrow_mut(|w| {
            w.nearest = CAR;
            w.key = GT
        });
        assert_eq!(step(Phase::Settle(SETTLE_TICKS)), Err("no_clear_spot"));
        assert!(events.requests.borrow().is_empty());
        WORLD.with_borrow_mut(|w| {
            w.driver = PED;
            w.riding = CAR
        });
        let failure = Err("timeout_drive");
        assert_eq!(
            step(Phase::Drive(GT, CAR, 120)),
            Ok(Phase::Exit(failure, 0))
        );
        WORLD.with_borrow_mut(|w| {
            assert!(w.calls.iter().any(|c| c.0 == LEAVE));
            w.riding = NONE;
        });
        assert_eq!(step(Phase::Return(failure, 3)), Err("timeout_drive"));
        assert!(
            !events
                .logs
                .borrow()
                .iter()
                .any(|s| s.starts_with("driver_confirmed="))
        );
    }

    #[test]
    fn lost_hold_fails_without_another_push_even_on_the_last_tick() {
        let n = native_fixture();
        let events = Events::default();
        let timing = Timing::parse(None, Some("5")).unwrap();
        let now = Instant::now();
        for lost in ["player", "car", "driver", "model", "speed", "ready"] {
            let mut run = Auto::new(sequence(Some("gt"), &[]).unwrap(), timing);
            run.phase = Phase::Drive(GT, CAR, 0);
            WORLD.replace(World {
                driver: PED,
                riding: CAR,
                key: GT,
                speed: 5.,
                ..Default::default()
            });
            assert!(!run.tick(now, Some(&n), &events));
            let Phase::Hold(ref mut hold) = run.phase else {
                panic!("expected hold")
            };
            WORLD.with_borrow_mut(|w| match lost {
                "player" => hold.ped[1] ^= 1,
                "car" => w.riding[1] ^= 1,
                "driver" => w.driver[1] ^= 1,
                "model" => w.key = STOCK,
                "speed" => w.speed = f32::NAN,
                "ready" => (),
                _ => unreachable!(),
            });
            let dt = if lost == "model" {
                timing.hold
            } else {
                PUSH_INTERVAL
            };
            if !run.tick(now + dt, (lost != "ready").then_some(&n), &events) {
                assert_eq!(run.phase, Phase::Exit(Err("hold_lost"), 0));
                // Even a stalled cleanup must preserve the verification failure.
                assert!(run.tick(now + timing.item_limit(), None, &events));
            }
            assert_eq!(run.summary, "gt=fail:hold_lost\n", "{lost}");
            WORLD.with_borrow(|w| {
                assert!(
                    !w.calls
                        .iter()
                        .any(|(h, args, _)| *h == FORWARD && args[2] != 0)
                );
            });
        }
        assert!(
            !events
                .logs
                .borrow()
                .iter()
                .any(|s| s.starts_with("hold_done="))
        );
    }

    #[test]
    fn losing_the_car_while_looking_gives_the_camera_back_once() {
        let n = native_fixture();
        let events = Events::default();
        let timing = Timing::default().with_look(Some("3")).unwrap();
        let now = Instant::now();
        let mut run = Auto::new(sequence(Some("gt"), &[]).unwrap(), timing);
        run.phase = Phase::Look(GT, CAR, 2, Duration::from_secs(3));
        WORLD.with_borrow_mut(|w| w.riding = NONE);
        assert!(!run.tick(now, Some(&n), &events));
        assert_eq!(run.phase, Phase::Exit(Err("look_lost"), 0));
        run.tick(now, Some(&n), &events);
        assert_eq!(*events.views.borrow(), ["end"]);
    }

    #[test]
    fn late_ticks_do_not_burst_or_spend_the_cleanup_reserve() {
        let n = native_fixture();
        let events = Events::default();
        let timing = Timing::parse(None, Some("20")).unwrap();
        let step = |phase: Phase, ms| {
            phase.step(
                Item::Gt,
                Duration::from_millis(ms),
                timing,
                Some(&n),
                &events,
            )
        };
        WORLD.with_borrow_mut(|w| {
            w.driver = PED;
            w.riding = CAR;
            w.key = GT;
            w.speed = 3.;
        });
        let drive = Phase::Drive(GT, CAR, 1);
        let hold = step(drive, 64_999).unwrap();
        assert_eq!(step(hold, 95_000), Err("timeout_hold"));
        let late = step(hold, 68_500).unwrap();
        let late = step(late, 68_501).unwrap();
        WORLD.with_borrow(|w| assert_eq!(w.calls.iter().filter(|c| c.0 == FORWARD).count(), 1));
        assert_eq!(step(late, 84_999), Ok(Phase::Exit(Ok(()), 0)));
        assert_eq!(
            step(drive, 65_000),
            Ok(Phase::Exit(Err("timeout_drive"), 0))
        );
    }

    #[test]
    fn simulated_sequence_checks_full_handles_and_waits_for_each_observation() {
        simulate_sequence(Timing::default(), GT);
    }

    #[test]
    fn simulated_gt_and_stock_each_hold_for_twenty_seconds() {
        simulate_sequence(Timing::parse(Some("25"), Some("20")).unwrap(), GT);
    }

    #[test]
    fn simulated_extra_and_stock_log_seat_offsets_before_driving() {
        let timing = Timing::parse(Some("20"), Some("10")).unwrap().with_look(Some("4")).unwrap();
        simulate_sequence(timing, FURAI);
    }

    fn simulate_sequence(timing: Timing, first: u64) {
        let n = native_fixture();
        let events = Events::default();
        let (items, name) = if first == FURAI {
            (sequence(Some("extra,stock"), &[FURAI]).unwrap(), "extra")
        } else {
            (sequence(None, &[]).unwrap(), "gt")
        };
        let mut run = Auto::new(items, timing);
        let now = Cell::new(Instant::now());
        let tick = |run: &mut Auto| run.tick(now.get(), Some(&n), &events);
        if !timing.start_delay.is_zero() {
            assert!(!tick(&mut run));
            now.set(now.get() + timing.start_delay);
        }
        for (index, key) in [first, STOCK].into_iter().enumerate() {
            WORLD.replace(World::default());
            for _ in 0..SETTLE_TICKS {
                assert!(!tick(&mut run));
            }
            assert_eq!(events.requests.borrow().len(), index);
            assert!(!tick(&mut run));
            assert_eq!(
                events.requests.borrow()[index],
                payload(key, SITE, 0.).unwrap()
            );
            let item = if index == 0 { name } else { "stock" };
            let expected_status = if key == FURAI {
                "extra=0xbcf45e791ef57937:vehicle"
            } else {
                "phoenix77gt=vehicle"
            };
            assert!(events.logs.borrow().contains(&format!(
                "auto_item={item} statuses {expected_status} phoenix=vehicle blista2=vehicle"
            )));
            WORLD.with_borrow(|w| {
                let checked: Vec<_> = w.calls.iter().filter(|c| c.0 == VEHICLE).map(|c| c.1[0]).collect();
                assert_eq!(checked, [if key == FURAI { FURAI } else { GT }, STOCK, BLISTA]);
            });
            let spot = ahead(SITE, 0.);
            WORLD.with_borrow_mut(|w| {
                w.nearest = CAR;
                w.pos = spot;
                w.key = key;
            });
            assert!(!tick(&mut run));
            assert_eq!(run.phase, Phase::Spawn(key, spot));
            events.reply.set(ACK);
            tick(&mut run);
            assert_eq!(run.phase, Phase::Find(key, spot));
            WORLD.with_borrow_mut(|w| w.key ^= 1 << 56);
            tick(&mut run);
            WORLD.with_borrow_mut(|w| {
                w.key = key;
                w.driver = [1, 2]
            });
            tick(&mut run);
            WORLD.with_borrow_mut(|w| {
                w.driver = NONE;
                w.pos = SITE
            });
            tick(&mut run);
            WORLD.with_borrow_mut(|w| {
                assert!(!w.calls.iter().any(|c| c.0 == SEAT));
                w.pos = spot;
            });
            tick(&mut run);
            assert_eq!(run.phase, Phase::Seat(key, CAR));
            WORLD.with_borrow_mut(|w| {
                w.driver = PED;
                w.riding = [CAR[0], 99]
            });
            tick(&mut run);
            WORLD.with_borrow_mut(|w| {
                w.driver = [PED[0], 99];
                w.riding = CAR
            });
            tick(&mut run);
            WORLD.with_borrow_mut(|w| {
                assert!(!w.calls.iter().any(|c| c.0 == FORWARD));
                w.driver = PED;
            });
            tick(&mut run);
            if !timing.look.is_zero() {
                for step in 0..views::count() {
                    assert!(matches!(run.phase, Phase::Look(k, CAR, s, _) if k == key && s == step));
                    WORLD.with_borrow(|w| assert!(!w.calls.iter().any(|c| c.0 == FORWARD)));
                    now.set(now.get() + timing.look);
                    assert!(!tick(&mut run));
                    let prefix = format!("seat_offset={key:#018x} step={step} forward=");
                    assert!(events.logs.borrow().iter().any(|s| s.starts_with(&prefix)));
                }
                let mut want: Vec<_> =
                    (0..views::count()).flat_map(|s| [format!("show {s}"), format!("close {item} {s}")]).collect();
                want.push("end".into());
                assert_eq!(events.views.take(), want);
            }
            assert_eq!(run.phase, Phase::Drive(key, CAR, 0));
            for speed in [f32::NAN, 180., 1.99] {
                WORLD.with_borrow_mut(|w| w.speed = speed);
                tick(&mut run);
                assert!(matches!(run.phase, Phase::Drive(..)));
            }
            WORLD.with_borrow_mut(|w| w.speed = 2.);
            tick(&mut run);
            if !timing.hold.is_zero() {
                let confirmed = now.get();
                for second in 1..=timing.hold.as_secs() {
                    let due = confirmed + Duration::from_secs(second);
                    now.set(due - Duration::from_millis(1));
                    WORLD.with_borrow_mut(|w| w.speed = 0.75);
                    tick(&mut run);
                    assert!(matches!(run.phase, Phase::Hold(_)));
                    WORLD.with_borrow_mut(|w| {
                        assert_eq!(
                            w.calls.iter().filter(|c| c.0 == FORWARD).count(),
                            second as usize
                        );
                        assert!(!w.calls.iter().any(|c| c.0 == LEAVE));
                        w.speed = 6.25;
                    });
                    now.set(due);
                    tick(&mut run);
                }
                assert!(events.logs.borrow().contains(&format!(
                    "hold_done={key:#018x} min_speed=0.75 max_speed=6.25"
                )));
                WORLD.with_borrow(|w| {
                    let pushes = w
                        .calls
                        .iter()
                        .filter(|(h, args, _)| *h == FORWARD && args[2] != 0);
                    assert_eq!(pushes.count(), timing.hold.as_secs() as usize);
                });
            }
            assert_eq!(run.phase, Phase::Exit(Ok(()), 0));
            tick(&mut run);
            assert_eq!(run.phase, Phase::Exit(Ok(()), 0));
            WORLD.with_borrow_mut(|w| {
                w.riding = NONE;
                w.teleporting = true
            });
            for _ in 0..20 {
                assert!(!tick(&mut run));
            }
            assert_eq!(run.phase, Phase::Return(Ok(()), 3));
            WORLD.with_borrow_mut(|w| {
                w.teleporting = false;
                let [xy, z] = pack(spot);
                assert!(
                    w.calls
                        .contains(&(CLOSEST, vec![xy, z, 0x40400000, 0, 70], 2))
                );
                assert!(
                    w.calls
                        .contains(&(SEAT, vec![0xab, 0x11, 0xab, 0x22, 0xffffffff], 0))
                );
                assert!(
                    w.calls
                        .contains(&(FORWARD, vec![0xab, 0x22, 0x40a00000, 0], 0))
                );
                assert!(w.calls.contains(&(FORWARD, vec![0xab, 0x22, 0, 0], 0)));
                assert!(w.calls.contains(&(LEAVE, vec![0xab, 0x11, 0, 0], 0)));
                let [xy, z] = pack(SITE);
                assert!(
                    w.calls
                        .contains(&(TELEPORT, vec![0, xy, z, 0, 0, 0, 0, 0, 0], 0))
                );
            });
            assert!(tick(&mut run));
            let suffix = if key == FURAI { " key=0xbcf45e791ef57937" } else { "" };
            assert!(events.logs.borrow().contains(&format!(
                "auto_item_done={item} result=pass{suffix}"
            )));
            assert!(
                events
                    .logs
                    .borrow()
                    .contains(&format!("driver_confirmed={key:#018x} speed=2.00"))
            );
        }
        assert_eq!(run.summary, format!("{name}=pass\nstock=pass\n"));
        assert_eq!((run.pass, run.fail), (2, 0));
        assert!(!tick(&mut run));
    }
}
