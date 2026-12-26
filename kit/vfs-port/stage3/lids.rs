//! Keeps the engine cover and the front trunk of chosen add-on cars shut while the player drives.
//!
//! A crash breaks a lid's latch, and on the Pegassi Vitello's skeleton the rear lid then flies open
//! whenever the car brakes or reverses (stock car: up to 50 degrees after a knock at 25 km/h). On a
//! car whose whole rear deck is that lid it looks broken. The trunk in the nose does the same: 46
//! degrees after a crash at 90 km/h (stock 37), and up to 17 in a series of knocks. The title's own SET_VEHICLE_DOOR_SHUT,
//! instantly and every tick, closes it again. SET_VEHICLE_DOOR_LATCHED is not enough: it latches the
//! lid at the angle the hit left it, 8 to 23 degrees in one of three series (22 Dec 2026). Nothing is
//! called on foot or once the car has stood still for a moment, so the hood can be opened as usual.
//! The body's damage and stock cars are left alone.
use pengvin_mod::hooks::Natives;
use std::sync::OnceLock;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

const PLAYER_PED: u64 = 0x6471_f11f_f69d_8a77;
const VEHICLE_IN: u64 = 0xe5d1_5782_9f6b_52fe;
const ENTITY_MODEL: u64 = 0x6def_2c9a_2589_560c;
const SPEED: u64 = 0x5acc_207e_0494_5aef;
const SHUT: u64 = 0xe02f_15f6_95c3_db46;
/// The title's "no entity" pair.
const NONE: [u64; 2] = [0, 0];
/// Door indices of the `bonnet` joint, the engine cover on a mid-engined skeleton, and of `boot`,
/// the trunk in its nose.
const LIDS: [u64; 2] = [4, 5];

static MODELS: OnceLock<Vec<u64>> = OnceLock::new();
/// Moving faster than this in m/s; a stopped car keeps its lid shut this long, in ms.
const MOVING: f32 = 1.;
const AFTER: u64 = 3000;
static MOVED: AtomicU64 = AtomicU64::new(0);
static SEEN: AtomicBool = AtomicBool::new(false);

/// `relatch=<model>` lines of addon.cfg.
pub fn wanted(cfg: &str) -> Vec<String> {
    cfg.lines().filter_map(|l| l.trim().strip_prefix("relatch=")).map(str::to_string).collect()
}
pub fn install(models: Vec<u64>) {
    let _ = MODELS.set(models);
}

/// The car the player sits in and its model. Script thread only.
pub fn players_car(n: &Natives) -> Option<([u64; 2], u64)> {
    if ![PLAYER_PED, VEHICLE_IN, ENTITY_MODEL].iter().all(|&h| n.exists(h)) {
        return None;
    }
    // SAFETY: script thread. No arguments -> ped pair; ped pair and false -> current vehicle pair;
    // vehicle pair -> model key (as phoenix77gt/drive; vicehook natives.h:7300).
    unsafe {
        let ped = n.call::<2>(PLAYER_PED, &[])?;
        let car = n.call::<2>(VEHICLE_IN, &[ped[0], ped[1], 0]).filter(|&c| ped != NONE && c != NONE)?;
        Some((car, n.call::<1>(ENTITY_MODEL, &car)?[0]))
    }
}

/// Gives a line for the log the first time it acts. Script thread only.
pub fn tick(n: &Natives) -> Option<String> {
    let models = MODELS.get().filter(|m| !m.is_empty())?;
    if ![SPEED, SHUT].iter().all(|&h| n.exists(h)) {
        return None;
    }
    let (car, model) = players_car(n).filter(|(_, m)| models.contains(m))?;
    // SAFETY: script thread. Vehicle pair -> f32 speed; vehicle pair, door, instantly, void.
    unsafe {
        let now = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_millis() as u64);
        if f32::from_bits(n.call::<1>(SPEED, &car)?[0] as u32) > MOVING {
            MOVED.store(now, Ordering::Relaxed);
        } else if now.saturating_sub(MOVED.load(Ordering::Relaxed)) > AFTER {
            return None;
        }
        for lid in LIDS {
            n.call_void(SHUT, &[car[0], car[1], lid, 1]);
        }
        (!SEEN.swap(true, Ordering::AcqRel)).then(|| format!("engine cover and trunk kept shut on {model:#018x}"))
    }
}
