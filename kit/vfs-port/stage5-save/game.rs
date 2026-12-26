//! Title 1.0.2.1. All calls run on a ready script tick after a mode-specific
//! handler check. Line references are relative to pengvin-runtime/src,
//! mods/vise-bridge/sdk/include (V), mods/kerosene/upstream (K) or mods/cheat-menu/src (C).
use super::{Mode, Result};
use pengvin_mod::hooks::Natives;

pub const GT: u64 = 0xE9B6581308773ED5;
pub const PLAYER: u64 = 0x6471F11FF69D8A77;
pub const COORDS: u64 = 0x6C660BB25792A0F9;
pub const HEADING: u64 = 0x91D0AAF83DCF226A;
pub const RIDING: u64 = 0xE5D157829F6B52FE;
pub const LAST: u64 = 0xF4F4E615D069188D;
pub const MODEL: u64 = 0x6DEF2C9A2589560C;
pub const VALID: u64 = 0xF848F103C6D37271;
pub const VEHICLE: u64 = 0xD21824F5CAB09D98;
pub const COLLISION: u64 = 0xAD4630A3414E9FF6;
pub const TELEPORT: u64 = 0x787C014AF7A11514;
pub const EXISTS: u64 = 0xD1F0E9882BD42914;
pub const CLOSEST: u64 = 0xC9BAE7E4AD0BA2FC;
pub const OCCUPANT: u64 = 0x8F49AC9944BF22DD;
pub const SEAT: u64 = 0x61E3F9C208A4F29D;
pub const TIMER: u64 = 0x582C0998B0981713;
pub const FADED_IN: u64 = 0x0430B50DC8065BD9;
pub const GAMEPLAY: u64 = 0xB7CB1BED799F158E;
pub const LOADING: u64 = 0x91C7DC428878E14F;
pub const ENABLED: u64 = 0x3CFB9100DA269303;
pub const REQUEST: u64 = 0xC558FB942845F764;
pub const PENDING: u64 = 0xCAF5A18E7A234107;
pub const PROGRESS: u64 = 0xF5B05E48C919637E;

pub type Handle = [u64; 2];
pub type Point = [f32; 3];
pub const NONE: Handle = [0, 0];
pub const DRIVER: u64 = u32::MAX as u64;
pub const BEACH: Point = [2201.70, 1547.74, 2.58];

pub fn check(n: &Natives, mode: Mode) -> Result<()> {
    let common = [
        PLAYER, COORDS, RIDING, LAST, MODEL, VALID, COLLISION, EXISTS, LOADING,
    ];
    let make = [
        HEADING, TELEPORT, VEHICLE, CLOSEST, OCCUPANT, SEAT, ENABLED, REQUEST, PENDING, PROGRESS,
    ];
    let extra: &[u64] = if mode == Mode::Make {
        &make
    } else {
        &[TIMER, FADED_IN, GAMEPLAY]
    };
    if common.iter().chain(extra).any(|&h| !n.exists(h)) {
        return Err("missing_native");
    }
    Ok(())
}

pub fn pack([x, y, z]: Point) -> [u64; 2] {
    [
        x.to_bits() as u64 | (y.to_bits() as u64) << 32,
        z.to_bits() as u64,
    ]
}

fn coords(n: &Natives, [a, b]: Handle) -> Result<Point> {
    // SAFETY: entity pair, alive=true -> packed XY,Z (route/mod.rs:328-329,341-342).
    let [xy, z] = unsafe { n.call::<2>(COORDS, &[a, b, 1]) }.ok_or("coords")?;
    let at = [xy, xy >> 32, z].map(|bits| f32::from_bits(bits as u32));
    if !at.iter().all(|v| v.is_finite()) || at == [0.; 3] {
        return Err("bad_coords");
    }
    Ok(at)
}

pub fn player(n: &Natives) -> Result<Handle> {
    // SAFETY: () -> ped pair (route/mod.rs:432-433).
    unsafe { n.call::<2>(PLAYER, &[]) }
        .filter(|p| *p != NONE)
        .ok_or("no_player")
}

fn exists(n: &Natives, car: Handle) -> Result<bool> {
    // SAFETY: entity pair -> low byte bool (route/rush_hour.rs:340-342).
    unsafe { n.call::<1>(EXISTS, &car) }
        .map(|v| v[0] as u8 != 0)
        .ok_or("exists")
}

fn model(n: &Natives, car: Handle) -> Result<u64> {
    if !exists(n, car)? {
        return Err("vehicle_gone");
    }
    // SAFETY: car pair -> full u64 key (vehicle_seat.rs:63, V vise_game.hpp:610-614).
    unsafe { n.call::<1>(MODEL, &car) }
        .map(|v| v[0])
        .filter(|k| *k != 0)
        .ok_or("model")
}

pub fn driver(n: &Natives, [a, b]: Handle) -> Result<Handle> {
    // SAFETY: vehicle pair, zero-extended i32 -1 -> ped pair (vehicle_seat.rs:12-13,57-62).
    unsafe { n.call::<2>(OCCUPANT, &[a, b, DRIVER]) }.ok_or("driver")
}

pub fn gt_valid(n: &Natives) -> Result<bool> {
    // SAFETY: u64 model -> low byte bool (V vise_game.hpp:3121-3124, route/mod.rs:337-338).
    unsafe { n.call::<1>(VALID, &[GT]) }
        .map(|v| v[0] as u8 != 0)
        .ok_or("valid")
}

pub fn require_gt(n: &Natives) -> Result<()> {
    // SAFETY: u64 model -> low byte bool (V vise_game.hpp:3131-3134, route/mod.rs:337-338).
    if !gt_valid(n)? || unsafe { n.call::<1>(VEHICLE, &[GT]) }.is_none_or(|v| v[0] as u8 == 0) {
        return Err("gt_unavailable");
    }
    Ok(())
}

pub fn streaming_ready(n: &Natives, ped: Handle) -> Result<bool> {
    // SAFETY: () -> bool (native_catalog.rs:4952, RVA 4461D70 reads no args and returns AL).
    let loading = unsafe { n.call::<1>(LOADING, &[]) }.ok_or("loading")?[0] as u8;
    // SAFETY: ped pair -> bool (route/mod.rs:337-338,484-485).
    let collision = unsafe { n.call::<1>(COLLISION, &ped) }.ok_or("collision")?[0] as u8;
    Ok(loading == 0 && collision != 0)
}

pub struct Sample {
    pub ped: Handle,
    pub at: Point,
    pub car: Handle,
    pub key: Option<u64>,
}

impl Sample {
    pub fn read(n: &Natives, ped: Handle) -> Result<Self> {
        let [a, b] = ped;
        let at = coords(n, ped)?;
        // SAFETY: ped pair, false -> current vehicle pair (route/mod.rs:354-355).
        let car = unsafe { n.call::<2>(RIDING, &[a, b, 0]) }.ok_or("riding")?;
        let key = if car == NONE {
            None
        } else {
            Some(model(n, car)?)
        };
        Ok(Self { ped, at, car, key })
    }

    pub fn describe(&self, n: &Natives) -> String {
        // SAFETY: () -> vehicle pair (K sdk/vicehook/inc/natives.h:4860, RVA 4501530).
        // A missing or stale last handle is diagnostic only. Never pass it to a setter.
        let last = match unsafe { n.call::<2>(LAST, &[]) } {
            Some(NONE) => "none".into(),
            Some(car) => model(n, car)
                .map(|k| format!("{k:#018x}"))
                .unwrap_or_else(|_| "unresolved".into()),
            None => "unknown".into(),
        };
        let key = self
            .key
            .map_or_else(|| "none".into(), |k| format!("{k:#018x}"));
        let [x, y, z] = self.at;
        format!(
            "xyz={x:.3},{y:.3},{z:.3} in_vehicle={} model={key} last_model={last}",
            self.car != NONE
        )
    }

    pub fn at_beach(&self, n: &Natives) -> Result<bool> {
        let [x, y, z] = self.at;
        // SAFETY: () -> low byte bool (route/mod.rs:337-338,456-457).
        Ok(self.car == NONE
            && (x - BEACH[0]).hypot(y - BEACH[1]) <= 4.
            && (1.0..6.0).contains(&z)
            && unsafe { n.call::<1>(TELEPORT, &[]) }.ok_or("teleport")?[0] as u8 == 0
            && streaming_ready(n, self.ped)?)
    }

    pub fn driving(&self, n: &Natives, expected: Handle) -> Result<bool> {
        Ok(self.car == expected && self.key == Some(GT) && driver(n, expected)? == self.ped)
    }
}

pub fn closest(n: &Natives, at: Point) -> Result<Handle> {
    let [xy, z] = pack(at);
    // SAFETY: packed XYZ, f32 radius, wildcard, flags -> pair. Only after settlement.
    // route/mod.rs:320-326, K sdk/vicehook/inc/natives.h:7040, K src/game.cpp:1420-1426.
    unsafe { n.call::<2>(CLOSEST, &[xy, z, 3f32.to_bits() as u64, 0, 70]) }.ok_or("closest")
}

pub fn clear_spot(n: &Natives, s: &Sample) -> Result<(Point, String)> {
    // SAFETY: ped pair -> low f32 radians (route/mod.rs:475-476, V vise_game.hpp:532-537).
    let heading =
        f32::from_bits(unsafe { n.call::<1>(HEADING, &s.ped) }.ok_or("heading")?[0] as u32);
    if !heading.is_finite() {
        return Err("bad_heading");
    }
    for turn in [0., 2., 1., -1.] {
        let angle = heading + turn * std::f32::consts::FRAC_PI_2;
        let (sin, cos) = angle.sin_cos();
        let [x, y, z] = s.at;
        let at = [x - 6. * sin, y + 6. * cos, z];
        if closest(n, at)? == NONE {
            let [x, y, z] = at;
            return Ok((at, format!("{GT:#x} {x} {y} {z} {angle}")));
        }
    }
    Err("no_clear_spot")
}

pub fn try_seat(n: &Natives, [a, b]: Handle, spot: Point) -> Result<Option<Handle>> {
    let car = closest(n, spot)?;
    if car == NONE || model(n, car)? != GT || driver(n, car)? != NONE {
        return Ok(None);
    }
    let [x, y, z] = coords(n, car)?;
    if (x - spot[0]).hypot(y - spot[1]).hypot(z - spot[2]) > 3. {
        return Ok(None);
    }
    let [c, d] = car;
    // SAFETY: ped pair, verified car pair, zero-extended driver -1 -> void (route/mod.rs:358-359).
    if !unsafe { n.call_void(SEAT, &[a, b, c, d, DRIVER]) } {
        return Err("seat");
    }
    Ok(Some(car))
}

pub fn timer(n: &Natives) -> Result<u32> {
    // SAFETY: () -> signed 32-bit game ms, compare wrapping bits (K sdk/vicehook/inc/natives.h:2472).
    unsafe { n.call::<1>(TIMER, &[]) }
        .map(|v| v[0] as u32)
        .ok_or("timer")
}

pub fn visible(n: &Natives) -> Result<bool> {
    // SAFETY: both () -> low byte bool (route/downtown.rs:106-126, script_hook.rs:484,489).
    let faded = unsafe { n.call::<1>(FADED_IN, &[]) }.ok_or("fade")?[0] as u8;
    let camera = unsafe { n.call::<1>(GAMEPLAY, &[]) }.ok_or("camera")?[0] as u8;
    Ok(faded != 0 && camera != 0)
}

pub fn autosave_enabled(n: &Natives) -> Result<bool> {
    // SAFETY: () -> bool (C runtime.rs:1410-1413, title RVA 4461D20).
    unsafe { n.call::<1>(ENABLED, &[]) }
        .map(|v| v[0] as u8 != 0)
        .ok_or("enabled")
}

pub fn request(n: &Natives) -> Result<bool> {
    // SAFETY: () -> accepted bool (C runtime.rs:1414-1423, title RVA 4461180).
    unsafe { n.call::<1>(REQUEST, &[]) }
        .map(|v| v[0] as u8 != 0)
        .ok_or("request_native")
}

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct Activity {
    pub pending: bool,
    pub progress: bool,
}

pub fn activity(n: &Natives) -> Result<Activity> {
    // SAFETY: both handlers take no args and zero-extend AL to one result cell
    // (native_catalog.rs:2450,2480, title RVAs 445F840 and 44600C0).
    let pending = unsafe { n.call::<1>(PENDING, &[]) }.ok_or("pending")?[0] as u8 != 0;
    let progress = unsafe { n.call::<1>(PROGRESS, &[]) }.ok_or("progress")?[0] as u8 != 0;
    Ok(Activity { pending, progress })
}
