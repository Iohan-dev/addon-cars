//! Review cameras for the look phase: a title script camera placed around and inside the parked
//! car, plus the seated player's bones in the car's frame. The method is PengVIn's own benchmark
//! flight (pengvin-runtime/src/route/flight.rs, same addresses and checked bytes): make a camera
//! past the title's create flag, place it with natives, render it, and hold back the one stop the
//! title's script override makes while no script renders a camera.
use super::{Handle, NONE, Point, car_frame, coords, unpack};
use pengvin_mod::{Host, hooks::Natives, hooks::Regs};
use std::sync::OnceLock;
use std::sync::atomic::{AtomicU64, Ordering};

const SET_ACTIVE: u64 = 0x9ec7_ff37_78d6_a435;
const EXISTS: u64 = 0x89b0_28fb_eac5_2ba8;
const SET_COORD: u64 = 0x611b_6219_0611_82be;
const SET_ROT: u64 = 0xf528_78e6_9c20_597e;
const SET_FOV: u64 = 0x7726_2bd6_d899_91a6;
const SET_NEAR: u64 = 0x8d59_ec9b_56db_fd7d;
const BONE_INDEX: u64 = 0x41a5_51ce_c0bd_72f7;
/// entity, name hash -> joint index (vicehook natives.h:984).
const JOINT_INDEX: u64 = 0x3893_edb1_4535_7016;
const BONE_POS: u64 = 0xcb97_e35a_7d30_5af1;
const BONE_ROT: u64 = 0x8d09_b8c0_c54c_5889;
const DOOR_OPEN: u64 = 0x5b98_dbed_aaf3_1c6d;
const DOORS_SHUT: u64 = 0xa4ee_0da5_5b00_329b;
/// Second number: 1 the left side, 0 the right side; one puts the other out.
const INDICATORS: u64 = 0x1561_a233_a564_614a;
/// Hazard lights, both sides (wrapper +0x4a93780, sets name 45497c0d); switching one side on puts them out.
const HAZARD: u64 = 0x8863_8e3b_8c68_73ba;
const FULLBEAM: u64 = 0x9408_ec23_8c9c_66b2;
const INTERIOR: u64 = 0x0a0e_b658_a091_99b2;
const TEMP_ACTION: u64 = 0x4cc6_1ed6_3bd6_2311;
/// Entity pair, bool (natives.h:7322).
const HANDBRAKE: u64 = 0x3B1668EF6E41AE51;
const ENGINE_ON: u64 = 0x3465D18749B305EB;
const LEAVE: u64 = 0x5B6F41FD2C24319E;
const ENTER: u64 = 0xB92F63573DF1AF55;
const DRIVE_TO: u64 = 0x9A6288581D5D55D0;

const DIRECTOR: usize = 0x4ee_7630;
const CREATE: usize = 0x5a7_34c0;
const DESTROY: usize = 0x57f_3240;
const START: usize = 0x5b7_edc0;
const STOP: usize = 0x18e_dfa0;
/// The override's `call STOP`; it returns to +0x18edde6.
const STOP_CALL: usize = 0x18e_dde1;
const LOCK_ENTER: usize = 0x4b40;
const LOCK_LEAVE: usize = 0x4d9_dab0;
const SCRIPT_LOCK: usize = 0xaad_44e0;
const RENDER_STATE: usize = 0x258;
const DEFAULT_SCRIPTED_CAMERA: u32 = 0x0192_86a9;
/// STOP is left out: PengVIn may hold its own detour there, and the call hook checks its target.
const SITES: [(usize, &[u8]); 4] = [
    (DIRECTOR, &[0x48, 0x8b, 0x05, 0xb9, 0x76, 0xb1, 0x04, 0xc3]),
    (
        CREATE,
        &[
            0x56, 0x57, 0x48, 0x83, 0xec, 0x28, 0x80, 0x3d, 0xcb, 0xc4, 0x10, 0x05, 0x01, 0x75, 0x66, 0x48, 0x89,
            0xcf, 0x89, 0xd1, 0xba, 0x88, 0xce, 0x12,
        ],
    ),
    (
        DESTROY,
        &[
            0x56, 0x57, 0x53, 0x48, 0x83, 0xec, 0x30, 0x48, 0x89, 0xce, 0x89, 0xd1, 0xe8, 0x8f, 0x77, 0x34, 0xfc,
            0x48, 0x85, 0xc0, 0x74, 0x57, 0x48, 0x8d,
        ],
    ),
    (
        START,
        &[
            0x41, 0x56, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xec, 0x20, 0x85, 0xd2, 0x75, 0x15, 0xc7, 0x81, 0x58,
            0x02, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00,
        ],
    ),
];

/// Nonzero while our camera renders: only then is the title's stop skipped.
static GATE: AtomicU64 = AtomicU64::new(0);

/// joaat32 of the title's bone names (villain-wear cam_frame.rs).
const BONES: [(&str, u32); 9] = [
    ("head", 0x34c5_3e77),
    ("neck", 0x5f05_7d66),
    ("pelvis", 0x8133_de19),
    ("l_hand", 0xa49b_bd43),
    ("r_hand", 0xb35a_ba83),
    ("l_foot", 0x3ec3_bb37),
    ("r_foot", 0xafce_3373),
    ("l_calf", joaat("skel_l_calf")),
    ("r_calf", joaat("skel_r_calf")),
];
/// Vehicle joints whose live place matters: the game moves the seat and the column after boarding.
const JOINTS: &[&str] = &[
    "seat_dside_f",
    "seat_pside_f",
    "steeringwheel",
    "wheel_rf",
    "interior",
    "seat_base_lf_mover",
    "seat_base_lf",
    "seat_back_lf",
    "steer_parent",
    "steeringcolumn",
    "mirror_mount",
    "cargo_volume",
    "gas_mover",
    "brake_mover",
    "door_dside_f",
    "door_pside_f",
    "window_lf_mover",
    "window_lf",
    "window_rf_mover",
    "window_rf",
    "bonnet",
    "boot",
    "boot_mesh",
    "handle_dside_f",
    "handle_pside_f",
];

/// The title's 32-bit lowercase name hash.
pub const fn joaat(name: &str) -> u32 {
    let (b, mut h, mut i) = (name.as_bytes(), 0u32, 0);
    while i < b.len() {
        h = h.wrapping_add(b[i] as u32);
        h = h.wrapping_add(h << 10);
        h ^= h >> 6;
        i += 1;
    }
    h = h.wrapping_add(h << 3);
    h ^= h >> 11;
    h.wrapping_add(h << 15)
}

// Diagnosis views (natives.h:4795, 1538, 3205, 7304, 7072, 7064, 538-542, 544).
const WARP_OUT: u64 = 0x44C8_8ED0_1F49_E127;
/// GET_ and SET_TRANSPORT_CONFIG_FLAG, and the flag the loadout prompt needs.
const MARK: u64 = 0x33e3_3243_0c7d_36d3;
const SET_MARK: u64 = 0xd9cc_aff5_4577_e7de;
const LOADOUT: u64 = 49;
/// SET_VEHICLE_HAS_BEEN_OWNED_BY_PLAYER
const OWNED: u64 = 0x12C6_863A_44A5_C057;
const PLACE: u64 = 0x41ED_1695_DFC4_1002;
const PRESS: u64 = 0x045C_4FA1_175D_A798;
const SET_HEALTH: u64 = 0x74B9_AB10_7423_A466;
const HEALTH: u64 = 0xBC4D_DF7E_6F24_0053;
const BODY_HEALTH: u64 = 0x81CC_3E91_BDEE_C47A;
const CAM_COORD: u64 = 0x13D4_BE90_ACAD_1FDA;
const CAM_ROT: u64 = 0x7A22_D935_9FD9_7A42;
const CAM_FOV: u64 = 0xE1AF_7095_FB50_8868;
/// Ped pair, flag, bool; 51 keeps a passenger from sliding over to the empty driver's seat (vise_game.hpp:1361).
const PED_FLAG: u64 = 0x40BE_3B9C_E6EC_01B3;
const STAY_PASSENGER: u64 = 51;
/// Joints that hang in the damage cage: a crash moves them with the body.
const CAGE: &[&str] = &[
    "bumper_f", "bumper_r", "wing_lf", "wing_rf", "headlight_l", "headlight_r", "taillight_l", "taillight_r",
    "windscreen", "bonnet", "boot", "bodyshell", "interior", "spolier", "seat_dside_f", "seat_pside_f", "steeringwheel",
];
/// Where the player stands for the hood prompt, in the car's frame, and the heading added to the car's.
const SPOTS: [(Point, f32); 3] = [
    ([-3.0, 0., 0.3], 0.),
    ([-1.3, 1.7, 0.3], -std::f32::consts::FRAC_PI_2),
    ([-1.3, -1.7, 0.3], std::f32::consts::FRAC_PI_2),
];

/// The same for the lid in the nose of a mid-engined car: facing the car from the front.
const NOSE_SPOTS: [(Point, f32); 3] = [
    ([3.0, 0., 0.3], std::f32::consts::PI),
    ([1.8, 1.7, 0.3], -std::f32::consts::FRAC_PI_2),
    ([1.8, -1.7, 0.3], std::f32::consts::FRAC_PI_2),
];

/// Around the car for the view "enter": half way to each corner and side, ahead and left in m. The turn is towards the car.
const DOORSTEPS: [Point; 8] = [
    [0.4, 2.2, 0.3], [2.2, 2.0, 0.3], [3.4, 0., 0.3], [2.2, -2.0, 0.3],
    [0.4, -2.2, 0.3], [-2.2, -2.0, 0.3], [-3.2, 0., 0.3], [-2.2, 2.0, 0.3],
];

/// Panels whose latches a crash may open, and the body they hang on.
const LIDS: &[&str] = &["chassis", "bonnet", "boot", "door_dside_f", "door_pside_f"];
/// Speed of the first knock and of each further one, m/s: 4 m/s is 14 km/h.
const BUMP: f32 = 4.;
const HARDER: f32 = 2.;
// SET_VEHICLE_DOOR_SHUT, _LATCHED and _CONTROL (natives.h:7294-7300): car pair, door index, then
// instantly / latched, latch again, apply force / speed, opening 0..1; void. _HELD_SHUT
// (0xf130c437fd58b580) made no difference: the stock Vitello's lid still flew to 50 degrees.
const DOOR_SHUT: u64 = 0xe02f_15f6_95c3_db46;
const LATCHED: u64 = 0x14ce_d5c3_f907_5dfd;
const CONTROL: u64 = 0x457e_b130_2a80_ef14;
const BONNET_AND_BOOT: [u64; 2] = [4, 5];
const FIX: u64 = 0x562e_51a9_867e_ed7d;
// Script functions of the "try" views (vicehook natives.h:2546, 7040-7400).
const SHOT: u64 = 0x389F_90D3_7989_AB34;
// BREAK_ENTITY_GLASS (natives.h:4839): pair, place, radius, direction, damage, kind of crack, flag.
const BREAK_GLASS: u64 = 0x091C_F70C_D19B_72E9;
const INTACT: u64 = 0xC1FA_4ED3_F186_EF59;
const WINDOW_OFF: u64 = 0xEA0D_220E_8BA0_EA5D;
const WINDOWS_DOWN: u64 = 0x96BA_A334_B9DD_FC73;
const WINDOW_UP: u64 = 0xDA11_EA31_D6B9_4BA3;
const DIRT: u64 = 0x116E_A2F5_8A73_CB9F;
const DOOR_BROKEN: u64 = 0x5E39_287F_6999_30DF;
const LOOSE: u64 = 0x44D7_2111_06D7_33B8;
const OFF: u64 = 0x0C94_A506_AA60_A6C2;
const COLOURS: u64 = 0xED2A_9000_E440_53EB;
const DOORS: u64 = 0x187C_6817_1888_220C;
const PASSENGERS: u64 = 0xEA19_D1F9_563A_A0E3;
const LAYOUT: u64 = 0xB9DE_77E5_8B70_307F;
/// Workshop and shop calls, as other mods found them for this build.
const OFFERED: u64 = 0x0E0F_D900_737C_79F8;
const SLOT_ITEM: u64 = 0x5F92_5840_40AF_FA8B;
const FIT: u64 = 0xF8D9_720A_B963_3C40;
const UNFIT: u64 = 0xBAF4_5734_DD93_7C4E;
const ADVANCED_TRACKER: u64 = 0xbcd8_a25f;
const PRESET: u64 = 0x6641_A3E9_5C5A_9BCF;
/// Number, family record, list of parts -> setup, or 0 when the game has no such family (+0x4abcd10).
const SETUP_FROM: u64 = 0x07F7_0858_2FFB_A237;
const ITEM_VALID: u64 = 0x77CC_C02E_92A2_AE4E;
const ITEM_COSTS: u64 = 0x6D2F_BEBB_FE02_252C;
const ITEM_FITS: u64 = 0x4030_64B9_D68F_2E29;
const ITEM_HAS: u64 = 0xA862_88EF_BB6E_AF97;
/// People near the car, and the driver's work.
const SET_NEW: u64 = 0xCCDF_F9A5_5E50_E9F7;
const SET_FREE: u64 = 0xEFAB_646D_8ED4_3960;
const SET_SIZE: u64 = 0x539F_E756_AA0D_1C8A;
const SET_ITEM: u64 = 0xF054_89ED_D8A5_D1D3;
const SET_PED: u64 = 0xBF98_232B_C004_EAAC;
const SET_CAR: u64 = 0xE8C8_E64C_1A87_3751;
const NEAR_POINT: u64 = 0xF9AC_E1E1_A64A_83B4;
const PED_INTO: u64 = 0x61E3_F9C2_08A4_F29D;
/// Entity (pair), two flags: makes it ours; needed before the next, which takes a pointer to the pair and clears it.
const OURS: u64 = 0xF7D1_A791_23E6_3D77;
const NOT_NEEDED: u64 = 0xC9AB_631C_DA6A_22BD;
/// A person made by script arrives hidden and is drawn only once shown (as villain-wear, GPL-3.0, notes).
const SHOW: u64 = 0x37B2_7ED0_E86B_4B03;
const IS_SHOWN: u64 = 0x805B_FB35_0036_9134;
const WANDER: u64 = 0x62CC_82FF_B7FE_BD6A;
const TOP_SPEED: u64 = 0x6EAD_60F4_01AD_0CBB;
const ACCELERATION: u64 = 0xD4D9_58DC_8866_74C1;
const TYRES_BURST: u64 = 0x04A1_1805_2839_F2CC;
const SPRAYABLE: u64 = 0x72A0_56E4_7F00_55EC;
const CONVERTIBLE: u64 = 0x4393_C2F1_8484_220C;
const PLATE: u64 = 0x326D_86CE_4371_B078;
const MOD_KIT: u64 = 0x3A33_F4F9_46FA_55EE;

#[derive(Clone, Copy, Debug, PartialEq)]
enum Effect {
    None,
    Interior,
    Brake,
    Blink,
    /// Both sides at once, the hazard lights.
    Hazard,
    Beam,
    Doors,
    /// Pushed forward at this many m/s.
    Roll(f32),
    /// Pushed at 25 m/s until something stops it, then left alone.
    Crash,
    /// Repaired once, then backed off and pushed into the same obstacle again and again, each time faster.
    Bump,
    /// The driver really drives to a point (metres forward, left), so that the title turns the
    /// wheels itself.
    Gas(f32, f32),
    /// Driven like Gas, but filmed by the title's own camera.
    Chase,
    /// The title's own first person instead of our camera.
    First,
    /// The driver gets out, gets in again, or is left alone on the way.
    Out,
    In,
    Boarding,
    /// Diagnosis: the player in the passenger seat, and back at the wheel.
    Swap,
    Wear,
    Back,
    /// Engine health in steps, filmed by the title's camera.
    Health,
    /// The player drives, through the title's own inputs: how far the wheel is turned (-1 left, 1 right) and the speed to hold, m/s.
    Drive(f32, f32),
    /// The same on the spot: idling, revving against the handbrake, horn.
    Rev,
    /// Full gas on the spot until the view ends, for a picture of the dials at high revs.
    Full,
    /// Parked, with one change after another by script functions: shots at the glass, windows taken
    /// out one by one or wound down, dirt, doors broken off, answers about the car.
    Try,
    /// On foot at the engine cover, pressing PHOENIX_PRESS (action names) in turn.
    Hood,
    /// The player steps out and someone else drives.
    Leave,
    /// That drive goes on.
    Ride,
    /// Into a workshop (PHOENIX_SHOP), then PHOENIX_PRESS in turn, filmed by the title's own camera.
    Shop,
}
/// Name, what to switch on, horizontal field of view in degrees.
const VIEWS: [(&str, Effect, f32); 121] = [
    ("front", Effect::None, 45.),
    ("rear", Effect::None, 45.),
    ("left", Effect::None, 45.),
    ("right", Effect::None, 45.),
    ("top", Effect::None, 45.),
    ("eye", Effect::None, 75.),
    ("dash", Effect::Interior, 75.),
    ("beside", Effect::Interior, 75.),
    ("seat", Effect::Interior, 75.),
    ("window", Effect::Interior, 45.),
    ("brake", Effect::Brake, 40.),
    ("blink", Effect::Blink, 45.),
    ("blinkrear", Effect::Blink, 40.),
    ("beam", Effect::Beam, 45.),
    ("doors", Effect::Doors, 45.),
    ("wheelfl", Effect::None, 45.),
    ("wheelfr", Effect::None, 45.),
    // Straight down on the edge of a wheel arch, 1 mm to a pixel: does the tyre stand out (E084)?
    ("archfl", Effect::None, 25.),
    ("archrl", Effect::None, 25.),
    ("roll", Effect::Roll(0.5), 60.), // about a quarter turn between two pictures
    ("spin", Effect::Roll(9.), 60.),
    ("spinleft", Effect::Roll(9.), 60.),
    ("engine", Effect::Doors, 60.),
    ("first", Effect::First, 45.),
    // The same at full gas against the handbrake: do the needles move? Our own camera shows none.
    ("firstrev", Effect::First, 45.),
    ("crash", Effect::Crash, 60.),
    ("after", Effect::None, 45.),
    ("gas", Effect::Gas(80., 0.), 60.),
    ("gasleft", Effect::Gas(80., 0.), 60.),
    ("gasturn", Effect::Gas(8., -25.), 60.),
    ("rollleft", Effect::Roll(0.5), 60.),
    // Show these four together, in this order, on a parked car.
    ("out", Effect::Out, 55.),
    ("in", Effect::In, 55.),
    ("in2", Effect::Boarding, 55.),
    ("in3", Effect::Boarding, 55.),
    // Right after "crash".
    ("bump", Effect::Bump, 60.),
    // The same seen from ahead of the nose: the dents show while it backs off.
    ("bumpnose", Effect::Bump, 60.),
    // The same with a way to keep the lids shut, every tick (`keep_shut`).
    ("bumpshut", Effect::Bump, 60.),
    ("bumplatch", Effect::Bump, 60.),
    ("bumpcontrol", Effect::Bump, 60.),
    // Three equal crashes: repaired and put back where the first one began each time.
    ("wear1", Effect::Wear, 60.),
    ("wear2", Effect::Wear, 60.),
    ("wear3", Effect::Wear, 60.),
    ("chase", Effect::Chase, 60.),
    ("swap", Effect::Swap, 75.),
    ("back", Effect::Back, 45.),
    ("health", Effect::Health, 60.),
    ("hood", Effect::Hood, 60.),
    ("nose", Effect::Hood, 60.),
    // Into the open trunk in the nose.
    ("trunk", Effect::Doors, 45.),
    // The side of the car from these distances in metres, the same size in the picture.
    ("far10", Effect::None, 26.),
    ("far22", Effect::None, 12.),
    ("far45", Effect::None, 6.),
    ("far80", Effect::None, 3.4),
    // Measured driving: full throttle for 6 s, then full brakes; full lock at walking pace; full lock from 15 m/s to each side.
    ("sprint", Effect::Drive(0., 200.), 60.),
    // From behind: full gas, then full brakes, for the brake lamps.
    ("stop", Effect::Drive(0., 200.), 40.),
    ("crawl", Effect::Drive(-1., 4.), 60.),
    ("circle", Effect::Drive(-1., 15.), 60.),
    ("circleright", Effect::Drive(1., 15.), 60.),
    // Engine idling and then revving on the spot, for the sound.
    ("rev", Effect::Rev, 60.),
    // The same with nothing pressed, and with the handbrake alone: what "rev" adds to them comes from the gas.
    ("quiet", Effect::Rev, 60.),
    ("hold", Effect::Rev, 60.),
    ("tryglass", Effect::Try, 60.),
    ("tryshot", Effect::Try, 60.),
    ("trywinoff", Effect::Try, 60.),
    ("trywindown", Effect::Try, 60.),
    ("trydirt", Effect::Try, 45.),
    ("trydoors", Effect::Try, 60.),
    ("tryfix", Effect::Try, 60.),
    ("tryfacts", Effect::Try, 60.),
    ("tryitems", Effect::Try, 60.),
    ("tryparts", Effect::Try, 60.),
    // The same from behind the left tail corner: the car's left side is in the picture, of a wing only what reaches more than 1 m to the left (E065).
    ("trypartend", Effect::Try, 60.),
    // From beside the tail, looking away from the car: nothing but the end of such a wing is in the picture.
    ("trypartalone", Effect::Try, 60.),
    ("trylooks", Effect::Try, 60.),
    // The advanced tracker taken off, as the workshop does it.
    ("tryuntrack", Effect::Try, 60.),
    // What a save does with an owned car: its family record and parts are made into a setup again (E050).
    ("trystored", Effect::Try, 60.),
    // Over the steering wheel at the dials (study 12).
    ("dials", Effect::Interior, 70.),
    ("dialsrev", Effect::Full, 70.),
    // A person from the surroundings takes the wheel.
    ("trynpc", Effect::Leave, 60.),
    // The drive goes on, the player rides along so that the streets stay loaded.
    ("ride1", Effect::Ride, 60.),
    ("ride2", Effect::Ride, 60.),
    // Two more cars of the same model, a driver for each of the three; then the two are let go, and the first one is kept.
    ("trythree", Effect::Leave, 60.),
    ("letgo1", Effect::Try, 60.),
    ("letgo2", Effect::Try, 60.),
    ("letgo3", Effect::Try, 60.),
    // During such a drive: from the dashboard at both people, and through the driver's side window.
    ("ridecab", Effect::Ride, 85.),
    ("rideside", Effect::Ride, 45.),
    // Both doors' glass from close by, shut and then open; the wing on the raised cover; the lid in the nose from the side.
    ("paneleft", Effect::None, 45.),
    ("paneright", Effect::None, 45.),
    ("openleft", Effect::Doors, 55.),
    ("openright", Effect::Doors, 55.),
    ("wing", Effect::Doors, 45.),
    ("lidside", Effect::Doors, 40.),
    // Through the open door at the legs of the person on that side; "swap" before it puts the player on the passenger seat (E069).
    ("footleft", Effect::Doors, 60.),
    ("footright", Effect::Doors, 60.),
    // The same legs over a high sill: from the empty seat beside them.
    ("footdriver", Effect::Doors, 75.),
    ("footpassenger", Effect::Doors, 75.),
    // Lamps from 2 m: single glow points and gaps along a strip show only from this close (E068).
    ("lampnear", Effect::None, 24.),
    ("beamnear", Effect::Beam, 24.),
    ("stripnear", Effect::None, 30.),
    ("tailnear", Effect::None, 32.),
    // Hazard lights, whole and from 2 m on both sides, and the brake lines from 2 m (E073).
    ("blinkhazard", Effect::Hazard, 45.),
    ("blinkhazardrear", Effect::Hazard, 40.),
    ("blinknear", Effect::Hazard, 24.),
    ("blinknearright", Effect::Hazard, 24.),
    ("blinktail", Effect::Hazard, 32.),
    ("blinktailright", Effect::Hazard, 32.),
    ("blinkside", Effect::Hazard, 40.),
    ("blinksideright", Effect::Hazard, 40.),
    ("blinkfender", Effect::Hazard, 40.),
    ("blinkflank", Effect::Hazard, 40.),
    ("brakenear", Effect::Brake, 32.),
    ("brakenearright", Effect::Brake, 32.),
    // On foot at eight places in turn, 9 s each, pressing the title's own enter key: which door does the player take?
    ("enter", Effect::Hood, 60.),
    // The surroundings of a place, from above and from its four sides, to find a door (E076); then through that door.
    ("sitetop", Effect::None, 60.),
    ("siten", Effect::None, 60.),
    ("sites", Effect::None, 60.),
    ("sitew", Effect::None, 60.),
    ("sitee", Effect::None, 60.),
    ("shop", Effect::Shop, 60.),
];
/// How many of them a run shows by default: without first person and the crash.
const DEFAULT: usize = 21;
/// The views a run shows (PHOENIX_DRIVE_VIEWS), as indices into VIEWS.
static PICKED: OnceLock<Vec<usize>> = OnceLock::new();

/// Comma-separated view names, in the order to show them.
fn pick(names: &str) -> Result<Vec<usize>, String> {
    names
        .split(',')
        .map(|n| VIEWS.iter().position(|v| v.0 == n.trim()).ok_or_else(|| format!("Unknown review view {n:?}")))
        .collect()
}
pub fn select(names: Option<&str>) -> Result<(), String> {
    if let Some(names) = names {
        let _ = PICKED.set(pick(names)?);
    }
    Ok(())
}
pub fn count() -> u8 {
    PICKED.get().map_or(DEFAULT, Vec::len) as u8
}
/// "Mod shops won't service stolen vehicles with advanced trackers": the car is the player's, and has none.
pub fn make_theirs(n: &Natives, [a, b]: Handle) {
    // SAFETY: car pair and true -> void; car pair and a workshop item -> void, on the script thread.
    unsafe {
        n.call_void(OWNED, &[a, b, 1]);
        n.call_void(UNFIT, &[a, b, ADVANCED_TRACKER]);
    }
}
/// The driver may be out of the car during this view.
pub fn on_foot(step: u8) -> bool {
    let away = |s: u8| view(s).1;
    // In the passenger seat from "swap" until "back".
    let passenger = PICKED.get().is_some()
        && (0..=step).rev().map(away).find(|e| matches!(e, Effect::Swap | Effect::Back)) == Some(Effect::Swap);
    passenger || view(step).0.starts_with("letgo") || matches!(away(step), Effect::Out | Effect::In | Effect::Boarding | Effect::Back | Effect::Hood | Effect::Leave | Effect::Ride | Effect::Shop)
}
fn view(step: u8) -> (&'static str, Effect, f32) {
    let step = usize::from(step);
    VIEWS[PICKED.get().map_or(step, |p| p[step])]
}

/// Eye and target in the car's frame (forward, left, up), from the driver's head and pelvis.
fn framing(name: &str, head: Point, pelvis: Point) -> (Point, Point) {
    let out = if head[1] < 0. { -1. } else { 1. }; // the driver's side
    let at = |p: Point, d: Point| [p[0] + d[0], p[1] + d[1], p[2] + d[2]];
    match name {
        "front" => ([5.2, 2.6, 0.9], [0.3, 0., 0.]),
        "blink" | "beam" => ([4.3, 1.2, 0.5], [0.8, 0., 0.]),
        "rear" => ([-5.2, 2.6, 1.1], [-0.3, 0., 0.]),
        "left" => ([0., 5.6, 0.4], [0., 0., 0.1]),
        "right" | "first" | "firstrev" | "chase" | "back" | "health" | "hood" | "nose" | "enter" | "shop" => ([0., -5.6, 0.4], [0., 0., 0.1]),
        "far10" => ([0., -10., 0.8], [0., 0., 0.1]),
        "far22" => ([0., -22., 1.5], [0., 0., 0.1]),
        "far45" => ([0., -45., 2.5], [0., 0., 0.1]),
        "far80" => ([0., -80., 4.], [0., 0., 0.1]),
        "top" => ([-0.3, 0., 6.5], [0., 0., 0.]),
        "sitetop" => ([-0.3, 0., 60.], [0., 0., 0.]),
        "siten" => ([16., 0., 7.], [0., 0., 1.]),
        "sites" => ([-16., 0., 7.], [0., 0., 1.]),
        "sitew" => ([0., 16., 7.], [0., 0., 1.]),
        "sitee" => ([0., -16., 7.], [0., 0., 1.]),
        "blinkhazard" => ([5.2, 0., 0.5], [0.8, 0., 0.]),
        "blinknearright" => ([3.7, -0.95, 0.4], [1.7, -0.75, 0.05]),
        "blinktailright" | "brakenearright" => ([-4.1, -0.5, 0.5], [-2.0, -0.45, 0.1]),
        "blinkside" => ([-0.4, 3.0, 0.35], [-0.4, 0.8, 0.05]),
        "blinksideright" => ([-0.4, -3.0, 0.35], [-0.4, -0.8, 0.05]),
        "blinkfender" => ([1.2, 2.6, 0.35], [1.2, 0.8, 0.]),
        "blinkflank" => ([-1.2, 2.7, 0.4], [-1.15, 0.8, 0.15]),
        "brake" | "blinkrear" | "blinkhazardrear" | "stop" => ([-5., 0., 0.7], [0., 0., 0.1]),
        "after" => ([1.6, -2.6, 1.3], [0.4, 0., 0.2]),
        "bumpnose" => ([4.4, -2.4, 1.3], [1.3, 0., 0.05]),
        "doors" => ([4.2, 3.6, 1.9], [0., 0., 0.1]),
        "paneleft" => ([0.9, 2.4, 0.9], [0.3, 0.4, 0.35]),
        "paneright" => ([0.9, -2.4, 0.9], [0.3, -0.4, 0.35]),
        "footleft" => ([0.45, 1.35, 0.3], [0.95, 0.3, 0.02]),
        "footright" => ([0.45, -1.35, 0.3], [0.95, -0.3, 0.02]),
        "footdriver" => ([0.38, -0.42, 0.42], [0.9, 0.22, 0.02]),
        "footpassenger" => ([0.38, 0.42, 0.42], [0.9, -0.38, 0.02]),
        "openleft" => ([1.6, 3.2, 1.1], [0.4, 0.5, 0.5]),
        "openright" => ([1.6, -3.2, 1.1], [0.4, -0.5, 0.5]),
        "trypartend" => ([-3.0, 1.45, 0.75], [-2.134, 1.95, 0.72]),
        "trypartalone" => ([-2.6, 1.35, 0.75], [-2.13, 2.23, 0.6]),
        "wing" => ([-5.2, 3.2, 1.9], [-1.0, 0., 1.0]),
        "lampnear" | "beamnear" | "blinknear" => ([3.7, 0.95, 0.4], [1.7, 0.75, 0.05]),
        "stripnear" => ([4.1, 0.4, 0.3], [2.1, 0.4, -0.12]),
        "tailnear" | "blinktail" | "brakenear" => ([-4.1, 0.5, 0.5], [-2.0, 0.45, 0.1]),
        "lidside" => ([1.3, 2.2, 1.0], [1.7, 0., 0.35]),
        "trunk" => ([3.6, 1.1, 1.5], [1.6, 0., 0.05]),
        "out" | "in" | "in2" | "in3" => ([2.6, 2.7, 1.3], [0.4, 0.5, 0.2]),
        // Front hubs of the Phoenix, which every add-on on its skeleton keeps.
        "wheelfl" => ([1.7, 1.9, 0.1], [1.37, 0.8, -0.07]),
        // Rolling: wide enough for both wheels of a side, ridden along by `keep`.
        "roll" | "spin" | "crash" | "wear1" | "wear2" | "wear3" | "bump" | "bumpshut" | "bumplatch" | "bumpcontrol" | "gas" | "gasturn" | "sprint" | "circle" | "circleright" | "crawl" | "rev" | "quiet" | "hold" => ([0.2, -2.6, 0.2], [0.2, 0., -0.05]),
        "spinleft" | "gasleft" | "rollleft" => ([0.2, 2.6, 0.2], [0.2, 0., -0.05]),
        // Under a cover that is hinged at the tail, over the engine from the left.
        "engine" => ([-0.1, 1.0, 1.1], [-0.55, -0.4, -0.1]),
        "wheelfr" => ([1.7, -1.9, 0.1], [1.37, -0.8, -0.07]),
        "archfl" => ([1.33, 0.9, 3.], [1.35, 0.9, 0.]),
        "archrl" => ([-1.37, 0.9, 3.], [-1.35, 0.9, 0.]),
        // First person: just ahead of the face, looking down the bonnet over the wheel.
        "eye" => (at(head, [0.16, 0., 0.06]), at(head, [2., 0., -0.35])),
        "dash" | "swap" => (at(head, [0.72, -0.1 * out, 0.02]), at(head, [0., 0., -0.2])),
        // From the steering wheel's hub, which `show` puts in place of the head.
        "dials" | "dialsrev" => (at(head, [0.03, 0., 0.13]), at(head, [0.4, 0., -0.02])),
        "beside" => (at(head, [0.15, -0.62 * out, 0.02]), at(pelvis, [0.12, 0., 0.25])),
        "seat" => (at(pelvis, [0.25, -0.55 * out, 0.3]), at(pelvis, [-0.05, 0., 0.02])),
        "window" => (at(head, [0.1, 1.7 * out, 0.12]), at(head, [0.1, 0., -0.12])),
        // From the front right, high enough to see the roof and both side windows' edges.
        "ride1" | "ride2" => ([-7.5, 0., 2.8], [2., 0., 0.4]),
        "ridecab" => ([0.72, 0., 0.58], [-0.1, 0., 0.33]),
        "rideside" => ([0.6, 1.9, 0.62], [0.05, 0.3, 0.38]),
        _ if name.starts_with("try") || name.starts_with("letgo") => ([3.4, -3.2, 1.6], [0.2, 0., 0.1]),
        _ => unreachable!("every view has a framing"),
    }
}

/// The inverse of `car_frame`.
fn world(car: Point, heading: f32, [f, l, u]: Point) -> Point {
    let (s, c) = heading.sin_cos();
    [car[0] - f * s - l * c, car[1] + f * c - l * s, car[2] + u]
}
/// Pitch and heading in radians that look from `eye` to `to`.
fn aim(eye: Point, to: Point) -> [f32; 2] {
    let [x, y, z] = [to[0] - eye[0], to[1] - eye[1], to[2] - eye[2]];
    [z.atan2(x.hypot(y)), (-x).atan2(y)]
}

/// The parts a workshop of these kinds (bits of the shop flags) offers for a slot of the car, by the title's own list call.
/// A script array as the title reads it (+0x4ab0790): number at +8, room at +0xc, size of one at +0x10, values from +0x28.
#[repr(C, align(16))]
struct Array { head: [u32; 2], len: u32, room: u32, size: u32, rest: [u32; 5], values: [u32; 48] }

fn script_list(values: &[u32]) -> Array {
    let mut a = Array { head: [0; 2], len: values.len().min(48) as u32, room: 48, size: 4, rest: [0; 5], values: [0; 48] };
    a.values.iter_mut().zip(values).for_each(|(v, s)| *v = *s);
    a
}

fn offered(n: &Natives, car: Handle, slot: u64, shops: &[u32]) -> Option<Vec<u32>> {
    let a = script_list(shops);
    let mut out = 0u64;
    // SAFETY: car pair, slot, filter and a cell for the answer, all alive over the call; the title only reads the filter and
    // leaves a script array in the cell, which is read at once, before the script heap can move on.
    unsafe {
        n.call_void(OFFERED, &[car[0], car[1], slot, &raw const a as u64, &raw mut out as u64]);
        if out == 0 {
            return None;
        }
        let count = (*((out + 8) as *const u32)).min(400) as usize;
        Some((0..count).map(|i| *((out as usize + 0x28 + 4 * i) as *const u32)).collect())
    }
}

/// Everything of one kind (1 people, 2 cars) near a point.
fn near(n: &Natives, at: Point, kind: u64, one: u64) -> Vec<Handle> {
    let [xy, z] = super::pack(at);
    // SAFETY: set id; packed place, radius, set, kind (natives.h:1506); item by number; item -> pair. The set is freed.
    unsafe {
        let Some([set]) = n.call::<1>(SET_NEW, &[1]) else { return vec![] };
        let set = set & 0xffff_ffff;
        n.call_void(NEAR_POINT, &[xy, z, u64::from(2500f32.to_bits()), set, kind]);
        let count = n.call::<1>(SET_SIZE, &[set]).map_or(0, |v| v[0] as i32).clamp(0, 300) as u64;
        let all = (0..count).filter_map(|i| n.call::<2>(one, &[n.call::<1>(SET_ITEM, &[i, set])?[0] & 0xffff_ffff])).filter(|w| w[0] != 0).collect();
        n.call_void(SET_FREE, &[set]);
        all
    }
}
pub fn cars_near(n: &Natives, at: Point) -> Vec<Handle> {
    near(n, at, 2, SET_CAR)
}

fn bone(n: &Natives, who: Handle, id: u32, near: Point) -> Option<Point> {
    joint(n, BONE_INDEX, who, id, near, 2.5)
}
fn joint(n: &Natives, lookup: u64, [a, b]: Handle, id: u32, near: Point, most: f32) -> Option<Point> {
    // SAFETY: ped pair, bone name hash -> i32 index; entity pair, index -> packed XYZ
    // (villain-wear cam_frame.rs `bone`, tested there on 1.0.2.1).
    let i = unsafe { n.call::<1>(lookup, &[a, b, u64::from(id)]) }?[0] as u32 as i32;
    if i < 0 {
        return None;
    }
    let p = unpack(unsafe { n.call::<2>(BONE_POS, &[a, b, i as u32 as u64]) }?);
    let d = (p[0] - near[0]).hypot(p[1] - near[1]).hypot(p[2] - near[2]);
    (p.iter().all(|v| v.is_finite()) && d > 0. && d < most).then_some(p)
}

/// Shows a person we made. Gives whether they were visible before.
fn show(n: &Natives, w: Handle) -> bool {
    // SAFETY: entity pair, boolean in the low byte; entity pair and a boolean.
    unsafe {
        let was = n.call::<1>(IS_SHOWN, &w).is_some_and(|v| v[0] as u8 != 0);
        if !was {
            n.call_void(SHOW, &[w[0], w[1], 1]);
        }
        was
    }
}

fn shop_way() -> Option<(Point, f32, f32)> {
    super::shop::way(&std::env::var("PHOENIX_SHOP").ok()?)
}

/// The candidates for keeping a lid shut whose latch a crash has broken.
fn keep_shut(n: &Natives, [a, b]: Handle, view: &str) {
    for lid in BONNET_AND_BOOT {
        // SAFETY: a live car on the script tick; argument layouts at the constants.
        unsafe {
            match view {
                "bumpshut" => { n.call_void(DOOR_SHUT, &[a, b, lid, 1]); }
                "bumplatch" => { n.call_void(LATCHED, &[a, b, lid, 1, 1, 0]); }
                "bumpcontrol" => { n.call_void(CONTROL, &[a, b, lid, 1, 0]); }
                _ => return,
            }
        };
    }
}

/// A vehicle joint's rotation in the world (natives.h:1514), order 2.
fn rotation(n: &Natives, [a, b]: Handle, id: u32) -> Option<Point> {
    // SAFETY: as in `joint`; entity pair, index, flag, rotation order -> packed XYZ.
    let i = unsafe { n.call::<1>(JOINT_INDEX, &[a, b, u64::from(id)]) }?[0] as u32 as i32;
    (i >= 0).then(|| unsafe { n.call::<2>(BONE_ROT, &[a, b, i as u32 as u64, 0, 2]) }.map(unpack))?
}

/// # Safety
/// `body` is CreateCamera after its prologue and flag check, ending in the matching epilogue.
#[unsafe(naked)]
unsafe extern "win64" fn past_check(_director: usize, _metadata: u32, _body: usize) -> i32 {
    core::arch::naked_asm!("push rsi", "push rdi", "sub rsp, 0x28", "jmp r8")
}

unsafe extern "C" fn before_stop(_: usize, regs: *mut Regs) {
    // SAFETY: the host lends the frame for this call; nonzero rax skips the call.
    unsafe { (*regs).rax = 1 };
}

/// The view update's second look for View (`call PRESSED`, PengVIn first_person.rs): `bpl` holds
/// whether its first-person toggle was pressed, `rsi` its context. Nothing a mod can press is
/// bound to that toggle, so one update is told that it was; the rest is the title's own.
const VIEW_CALL: usize = 0x422_4311;
const PRESSED: usize = 0x14_c9a0;
static TOGGLE: AtomicU64 = AtomicU64::new(0);

unsafe extern "C" fn before_view(_: usize, regs: *mut Regs) {
    if TOGGLE.swap(0, Ordering::AcqRel) != 0 {
        // SAFETY: the host lends the frame for this call and puts it back into the registers.
        unsafe { (*regs).rbp |= 1 };
    }
}

/// Stages the hooks on the title's stop call and view update. Only during init, before the title runs.
pub fn stage(host: &Host) -> bool {
    let base = host.title_base();
    // SAFETY: the host verifies a direct call to STOP at the site; statics outlive the process.
    unsafe {
        host.hooks()
            .stage_call(base + STOP_CALL, base + STOP, Some(before_stop), None, 0, Some(&GATE), true)
            && host.hooks().stage_call(base + VIEW_CALL, base + PRESSED, Some(before_view), None, 0, Some(&TOGGLE), false)
    }
}

#[derive(Default)]
pub struct Rig {
    camera: Option<(i32, usize)>,
    since: u64,
    rolling: Option<(&'static str, f32)>,
    /// The car on show and where it stood first.
    home: Option<(Handle, Point, f32)>,
    /// Fastest seen in the crash view; negative once it was stopped.
    fastest: f32,
    /// Knocks done in the bump view, and when the current one began to back off.
    knocks: u8,
    back: u64,
    /// Last look at the lids in the crash views, unix ms.
    looked: u64,
    first: bool,
    /// The title's own camera films this view.
    chase: bool,
    /// Diagnosis view being shown, the player, and how far its script got.
    probe: Option<(&'static str, Handle)>,
    stage: usize,
    noted: u64,
    pressed: bool,
    /// Wheel rotations in consecutive ticks while driving.
    pub spins: Vec<String>,
    /// Who sits at the wheel instead of the player.
    npc: Option<Handle>,
    npc_seated: u8,
    person: bool,
    /// Cars and drivers of the view `trythree`; the first car is the run's own.
    three: Vec<(Handle, Option<Handle>)>,
    /// Another car of the same model, wanted so many metres behind; one request a step, as two at once give one car.
    more: Option<f32>,
    let_go: bool,
    pub retakes: u32,
}

fn unix_ms() -> u64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_or(0, |d| d.as_millis() as u64)
}

impl Rig {
    fn render(&self, host: &Host, director: usize, on: bool) {
        let f = host.title_base() + if on { START } else { STOP };
        // SAFETY: (director, blend ms, flag), void; the script tick, as the benchmark flight.
        let _ = unsafe { host.memory().call_win64(f, &[director as u64, 0, 1]) };
    }

    fn locked<R>(host: &Host, f: impl FnOnce() -> R) -> R {
        let (base, m) = (host.title_base(), host.memory());
        // SAFETY: the title's script lock and its enter/leave pair (script_hook.rs LOCK_*).
        let _ = unsafe { m.call_win64(base + LOCK_ENTER, &[(base + SCRIPT_LOCK) as u64]) };
        let r = f();
        let _ = unsafe { m.call_win64(base + LOCK_LEAVE, &[(base + SCRIPT_LOCK) as u64]) };
        r
    }

    fn create(host: &Host) -> Result<(i32, usize), String> {
        let (base, m) = (host.title_base(), host.memory());
        for (at, want) in SITES {
            let mut got = vec![0; want.len()];
            if !m.read(base + at, &mut got) || got != want {
                return Err(format!("title code at +{at:#x} is not 1.0.2.1's"));
            }
        }
        // SAFETY: a checked leaf without arguments.
        let director = unsafe { m.call_win64(base + DIRECTOR, &[]) }.map_err(|s| format!("director fault {s}"))?;
        if director < 0x10000 {
            return Err("no script camera director".into());
        }
        // SAFETY: CREATE's prologue was checked; the thunk builds the same frame.
        let camera =
            Self::locked(host, || unsafe { past_check(director as usize, DEFAULT_SCRIPTED_CAMERA, base + CREATE + 15) });
        if camera < 0 { Err("no script camera".into()) } else { Ok((camera, director as usize)) }
    }

    /// Shows view `step`. Gives a line for the log.
    pub fn show(&mut self, host: &Host, n: &Natives, ped: Handle, car: Handle, heading: f32, step: u8) -> String {
        let (name, effect, fov) = view(step);
        let (Some(origin), Some(root)) = (coords(n, car), coords(n, ped)) else {
            return format!("view={name} no position");
        };
        if self.camera.is_none() {
            match Self::create(host) {
                Ok(made) => self.camera = Some(made),
                Err(why) => return format!("view={name} off: {why}"),
            }
        }
        let (camera, director) = self.camera.expect("made above");
        let local = |id: u32| bone(n, ped, id, root).map(|p| car_frame(origin, heading, p));
        let seat = car_frame(origin, heading, root);
        let head = local(BONES[0].1).unwrap_or([seat[0], seat[1], seat[2] + 0.65]);
        let pelvis = local(BONES[2].1).unwrap_or(seat);
        let wheel = || joint(n, JOINT_INDEX, car, joaat("steeringwheel"), origin, 4.).map(|p| car_frame(origin, heading, p));
        let head = if name.starts_with("dials") { wheel().unwrap_or(head) } else { head };
        let (eye, to) = framing(name, head, pelvis);
        let (eye, to) = (world(origin, heading, eye), world(origin, heading, to));
        let [pitch, yaw] = aim(eye, to);
        let bits = |v: f32| u64::from(v.to_bits());
        let id = u64::from(camera as u32);
        let pair = |a: f32, b: f32| bits(a) | bits(b) << 32;
        self.rolling = match effect {
            Effect::Roll(speed) => Some((name, speed)),
            Effect::Crash | Effect::Wear => Some((name, 25.)),
            Effect::Bump => Some((name, BUMP)),
            Effect::Gas(..) | Effect::Drive(..) | Effect::Rev => Some((name, 0.)),
            // Framed on the driver's bones.
            _ if ["eye", "dash", "dials", "dialsrev", "beside", "seat", "window"].contains(&name) => None,
            // The car may still be moving.
            _ => Some((name, 0.)),
        };
        if effect == Effect::First {
            // Two such views in a row: already there, a second press would leave it.
            self.pressed &= std::mem::replace(&mut self.first, true);
        } else if std::mem::take(&mut self.first) && self.pressed {
            TOGGLE.store(1, Ordering::Release); // and out again
        }
        // SAFETY: camera id, then packed XYZ / packed pitch,roll,heading radians, order 2, flag 0 /
        // f32 (flight.rs `place`, `begin`; near clip natives.h:622).
        unsafe {
            n.call_void(SET_FOV, &[id, bits(fov)]);
            n.call_void(SET_NEAR, &[id, bits(0.03)]);
            n.call_void(SET_COORD, &[id, pair(eye[0], eye[1]), bits(eye[2])]);
            n.call_void(SET_ROT, &[id, pair(pitch, 0.), bits(yaw), 2, 0]);
            n.call_void(SET_ACTIVE, &[id, 1]);
        }
        self.chase = matches!(effect, Effect::Chase | Effect::Health | Effect::Hood | Effect::Shop);
        self.probe = ["shop", "enter", "first", "firstrev", "health", "hood", "nose", "crash", "wear1", "wear2", "wear3", "after", "swap", "back", "sprint", "stop", "circle", "circleright", "crawl", "rev", "quiet", "hold", "dialsrev", "out", "in", "in2", "in3", "ride1", "ride2", "ridecab", "rideside", "letgo1", "letgo2", "letgo3"]
            .contains(&name)
            .then_some((name, ped))
            .or(name.starts_with("try").then_some((name, ped)));
        self.stage = 0;
        if self.first || self.chase {
            GATE.store(0, Ordering::Release);
            self.render(host, director, false);
        } else if GATE.swap(1, Ordering::AcqRel) == 0 {
            self.render(host, director, true);
        }
        self.fastest = 0.;
        self.knocks = 0;
        self.back = unix_ms();
        if self.home.is_none_or(|(whose, ..)| whose != car) {
            self.home = Some((car, origin, heading));
        }
        self.effects(n, ped, car, effect);
        self.since = unix_ms();
        format!("view={name} eye={eye:.2?} pitch={pitch:.3} heading={yaw:.3}")
    }

    /// Back to the car's first place, `behind` metres back from it.
    fn put(&self, n: &Natives, [a, b]: Handle, behind: f32) {
        let Some((_, at, heading)) = self.home else { return };
        let [xy, z] = super::pack(world(at, heading, [-behind, 0., 0.2]));
        // SAFETY: entity pair, packed XYZ, heading, two bools, f32, void (natives.h:1538), as for the ped above.
        unsafe { n.call_void(PLACE, &[a, b, xy, z, u64::from(heading.to_bits()), 0, 0, 0]) };
    }

    fn effects(&self, n: &Natives, ped: Handle, [a, b]: Handle, effect: Effect) {
        let on = |e: Effect| u64::from(effect == e);
        // SAFETY: car pair then bools / door index, void (vicehook natives.h:7290-7338); driver
        // pair, car pair, action 1 = brake, ms (natives.h:6504).
        unsafe {
            n.call_void(INTERIOR, &[a, b, on(Effect::Interior)]);
            n.call_void(HAZARD, &[a, b, on(Effect::Hazard)]);
            if effect != Effect::Hazard {
                n.call_void(INDICATORS, &[a, b, 1, on(Effect::Blink)]); // off while the hazard lights are on would take the left side out of them
            }
            n.call_void(FULLBEAM, &[a, b, on(Effect::Beam)]);
            let effect = if effect == Effect::Chase { Effect::Gas(300., 0.) } else { effect };
            match effect {
                Effect::Brake => {
                    n.call_void(TEMP_ACTION, &[ped[0], ped[1], a, b, 1, 6000]);
                }
                Effect::Shop => {
                    make_theirs(n, [a, b]);
                    if let Some((at, heading, _)) = shop_way() {
                        let [xy, z] = super::pack(at);
                        n.call_void(PLACE, &[a, b, xy, z, u64::from(heading.to_bits()), 0, 0, 0]);
                    }
                    n.call_void(HANDBRAKE, &[a, b, 0]);
                    n.call_void(ENGINE_ON, &[a, b, 1, 1, 0]);
                }
                Effect::Drive(..) | Effect::Rev | Effect::Full | Effect::First => {
                    if matches!(effect, Effect::Drive(..)) {
                        self.put(n, [a, b], 0.);
                    }
                    n.call_void(HANDBRAKE, &[a, b, 0]);
                    n.call_void(ENGINE_ON, &[a, b, 1, 1, 0]);
                }
                Effect::Gas(ahead, left) => {
                    if let (Some(at), Some(heading)) = (super::coords(n, [a, b]), super::car_heading(n, [a, b])) {
                        let [xy, z] = super::pack(world(at, heading, [ahead, left, 0.]));
                        let f = |v: f32| u64::from(v.to_bits());
                        n.call_void(HANDBRAKE, &[a, b, 0]);
                        n.call_void(ENGINE_ON, &[a, b, 1, 1, 0]);
                        // Pair, pair, packed XYZ, m/s, style, any model, straight there, stop range.
                        n.call_void(DRIVE_TO, &[ped[0], ped[1], a, b, xy, z, f(15.), 0, 0, 16_777_216, f(4.), f(-1.)]);
                    }
                }
                Effect::Out => {
                    // Ped pair, car pair, delay, no other ped, flags (natives.h:6400).
                    n.call_void(LEAVE, &[ped[0], ped[1], a, b, 0, NONE[0], NONE[1], 0, 0]);
                }
                Effect::In => {
                    // Ped pair, car pair, ms, driver, walking pace, flags (natives.h:6328).
                    let pace = u64::from(1f32.to_bits());
                    n.call_void(ENTER, &[ped[0], ped[1], a, b, 20_000, super::DRIVER, pace, 1]);
                }
                Effect::Swap => {
                    n.call_void(PED_FLAG, &[ped[0], ped[1], STAY_PASSENGER, 1]);
                    n.call_void(WARP_OUT, &ped);
                }
                Effect::Back => {
                    n.call_void(PED_FLAG, &[ped[0], ped[1], STAY_PASSENGER, 0]);
                    n.call_void(WARP_OUT, &ped);
                }
                Effect::Hood | Effect::Leave => {
                    n.call_void(WARP_OUT, &ped);
                }
                Effect::Bump => {
                    n.call_void(FIX, &[a, b]);
                    n.call_void(DOORS_SHUT, &[a, b, 1]);
                }
                Effect::Wear => {
                    self.put(n, [a, b], 0.);
                    n.call_void(FIX, &[a, b]);
                    n.call_void(DOORS_SHUT, &[a, b, 1]);
                }
                Effect::Doors => {
                    for door in 0..6 {
                        n.call_void(DOOR_OPEN, &[a, b, door, 0, 1]);
                    }
                }
                _ => {}
            }
        }
    }

    /// Every half second: which of the three cars and drivers still exist, and how far they are from player and camera.
    fn follow(&mut self, n: &Natives, name: &str, ped: Handle) {
        let now = unix_ms();
        if now < self.looked + 500 {
            return;
        }
        self.looked = now;
        // SAFETY (all calls here): pairs on the script tick, layouts as in natives.h and VISE's notes on 1.0.2.1.
        let there = |h: Handle| unsafe { n.call::<1>(super::EXISTS, &h) }.is_some_and(|v| v[0] as u8 != 0);
        if name == "letgo1" && !std::mem::replace(&mut self.let_go, true) {
            for (c, who) in self.three.iter().skip(1) {
                for h in [Some(*c), *who].into_iter().flatten().filter(|&h| there(h)) {
                    #[repr(align(16))]
                    struct Cell(Handle);
                    let mut cell = Cell(h);
                    unsafe {
                        n.call_void(OURS, &[h[0], h[1], 1, 1]);
                        n.call_void(NOT_NEEDED, &[&raw mut cell as u64]);
                    }
                    self.spins.push(format!("letgo {h:x?} cleared={}", cell.0 == [0; 2]));
                }
            }
        }
        let camera = unsafe { n.call::<2>(CAM_COORD, &[]) }.map(unpack);
        let player = coords(n, ped);
        for (i, (c, who)) in self.three.iter().enumerate() {
            let at = there(*c).then(|| coords(n, *c)).flatten();
            let way = |from: Option<Point>| at.zip(from).map_or(-1., |(a, b)| (0..3).map(|k| (a[k] - b[k]).powi(2)).sum::<f32>().sqrt());
            self.spins.push(format!(
                "three {name} {} car{i} there={} driver={} seated={} player={:.1} camera={:.1} v={:.2}",
                now - self.since, at.is_some(), who.is_some_and(there), at.is_some() && who.is_some() && super::driver(n, *c) == *who,
                way(player), way(camera), if at.is_some() { super::speed(n, *c).unwrap_or(-1.) } else { -1. }
            ));
        }
    }

    /// The diagnosis views' own script and log lines, every tick.
    fn diagnose(&mut self, n: &Natives, car: Handle, heading: f32) {
        if let Some((name, ped)) = self.probe.filter(|p| p.0 == "trythree" || p.0.starts_with("letgo")) {
            self.follow(n, name, ped);
        }
        let (Some((name, ped)), Some(origin)) = (self.probe, coords(n, car)) else { return };
        let (now, bits) = (unix_ms(), |v: f32| u64::from(v.to_bits()));
        let t = now - self.since;
        let float = |f: u64| unsafe { n.call::<1>(f, &car) }.map_or(-1., |v| f32::from_bits(v[0] as u32));
        // SAFETY (all calls here): live pairs on the script tick, layouts as in natives.h.
        if name == "health" && t / 2500 >= self.stage as u64 && self.stage <= 11 {
            let before = float(HEALTH);
            let to = 1. - 0.1 * self.stage.min(10) as f32; // this title counts 0..1
            unsafe { n.call_void(SET_HEALTH, &[car[0], car[1], bits(to)]) };
            self.spins.push(format!("health {t} was={before:.3} set={to:.2} now={:.3} body={:.3}", float(HEALTH), float(BODY_HEALTH)));
            self.stage += 1;
        }
        // Seating a seated player elsewhere does nothing, so out first.
        if name == "back" && self.stage == 0 && t > 500 {
            self.stage = 1;
            unsafe { n.call_void(super::SEAT, &[ped[0], ped[1], car[0], car[1], super::DRIVER]) };
        }
        if name == "swap" && self.stage == 0 && t > 500 {
            self.stage = 1;
            unsafe { n.call_void(super::SEAT, &[ped[0], ped[1], car[0], car[1], 0]) };
        }
        // Whoever sits beside an open door pulls it shut; for a look at the legs it is held open.
        if name.starts_with("foot") {
            for door in 0..2 {
                unsafe { n.call_void(DOOR_OPEN, &[car[0], car[1], door, 0, 1]) };
            }
        }
        if name == "hood" || name == "nose" {
            let spots = if name == "nose" { NOSE_SPOTS } else { SPOTS };
            let actions = std::env::var("PHOENIX_PRESS").unwrap_or_default();
            // With actions to press: at the tail all the time, where the prompt shows.
            let stay = if actions.is_empty() { 9000 } else { 60_000 };
            let part = (t / stay) as usize;
            if part >= self.stage && part < spots.len() && t > 600 {
                self.stage = part + 1;
                // PHOENIX_OWNED=1: the car counts as the player's before its trunk is opened.
                if std::env::var_os("PHOENIX_OWNED").is_some_and(|v| v == "1") {
                    unsafe { n.call_void(OWNED, &[car[0], car[1], 1]) };
                    self.spins.push(format!("owned {t}"));
                }
                // PHOENIX_LOADOUT=1: the car gets the mark that the title's condition for the loadout prompt asks for (E074).
                let marked = unsafe { n.call::<1>(MARK, &[car[0], car[1], LOADOUT]) }.map_or(-1, |v| (v[0] & 0xff) as i32);
                if std::env::var_os("PHOENIX_LOADOUT").is_some_and(|v| v == "1") {
                    unsafe { n.call_void(SET_MARK, &[car[0], car[1], LOADOUT, 1]) };
                }
                self.spins.push(format!("loadout {t} before={marked} now={}", unsafe { n.call::<1>(MARK, &[car[0], car[1], LOADOUT]) }.map_or(-1, |v| (v[0] & 0xff) as i32)));
                let (spot, turn) = spots[part];
                let [xy, z] = super::pack(world(origin, heading, spot));
                unsafe { n.call_void(PLACE, &[ped[0], ped[1], xy, z, bits(heading + turn), 0, 0, 0]) };
            }
            // From 4 s at a spot: each action held for 0.8 s, then 1.7 s of rest.
            let at = t % stay;
            if at > 4000 {
                let list: Vec<_> = actions.split(',').filter(|a| !a.is_empty()).collect();
                let (i, since) = (((at - 4000) / 2500) as usize, (at - 4000) % 2500);
                // A dot in front: only tapped, since one key can do two things (hold X clears the trunk, tap X stows).
                let action = list.get(i).map(|a| (a.trim_start_matches('.'), if a.starts_with('.') { 200 } else { 800 }));
                if let Some((action, true)) = action.map(|(a, held)| (a, since < held)) {
                    if since < 30 {
                        self.spins.push(format!("press {t} {action}"));
                    }
                    let hash = action.strip_prefix("0x").and_then(|h| u64::from_str_radix(h, 16).ok())
                        .unwrap_or_else(|| u64::from(joaat(&action.to_lowercase())));
                    unsafe { n.call_void(PRESS, &[0, hash, bits(1.)]) };
                }
            }
        }
        if name == "enter" {
            const STAY: u64 = 9000;
            let (part, at) = ((t / STAY) as usize, t % STAY);
            let Some(&spot) = DOORSTEPS.get(part) else { return };
            let seat = |i: u64| unsafe { n.call::<2>(super::OCCUPANT, &[car[0], car[1], i]) } == Some(ped);
            // stage = 2 * spots begun, + 1 once the player stands there
            if self.stage == 2 * part {
                self.stage += 1;
                if part > 0 {
                    unsafe { n.call_void(WARP_OUT, &ped) };
                }
            }
            if self.stage == 2 * part + 1 && at > 800 {
                self.stage += 1;
                unsafe { n.call_void(DOORS_SHUT, &[car[0], car[1], 1]) };
                let [xy, z] = super::pack(world(origin, heading, spot));
                unsafe { n.call_void(PLACE, &[ped[0], ped[1], xy, z, bits(heading + spot[1].atan2(spot[0]) + std::f32::consts::PI), 0, 0, 0]) };
            }
            if (2000..2300).contains(&at) {
                unsafe { n.call_void(PRESS, &[0, u64::from(joaat("input_enter")), bits(1.)]) };
            }
            if now >= self.noted + 300 && at > 800 {
                self.noted = now;
                let angle = |w: &str| rotation(n, car, joaat(w)).unwrap_or([0.; 3]);
                let ([b, _, _], [l, _, _], [r, _, _]) = (angle("chassis"), angle("door_dside_f"), angle("door_pside_f"));
                let [f, side, u] = coords(n, ped).map_or([0.; 3], |p| car_frame(origin, heading, p));
                self.spins.push(format!("enter {part} {at} ped={f:.2},{side:.2},{u:.2} seat={} left={:.3} right={:.3}",
                    if seat(super::DRIVER) { "driver" } else if seat(0) { "passenger" } else { "none" }, l - b, r - b));
            }
        }
        if name == "shop" && let Some((from, way, metres)) = shop_way() {
            let press = |action: &str, value: f32| {
                let hash = action.strip_prefix("0x").and_then(|h| u64::from_str_radix(h, 16).ok()).unwrap_or_else(|| u64::from(joaat(action)));
                unsafe { n.call_void(PRESS, &[0, hash, bits(value)]) };
            };
            let ([ahead, side, up], v) = (car_frame(from, way, origin), super::speed(n, car).unwrap_or(0.));
            let driving = super::riding(n, ped) == Some(car);
            // PHOENIX_SHOP_AT: the way in begins this many seconds after the launch, so that PengVIn's scripted keys (dev.keys.always) fit.
            let launched = super::shop::seconds();
            let wait = std::env::var("PHOENIX_SHOP_AT").ok().and_then(|s| s.parse().ok()).unwrap_or(0.);
            // At walking pace to the point inside, then on the brake for 2 s. The title may take the wheel at any time.
            if self.stage == 0 && t > 1500 && launched > wait {
                if self.knocks == 0 { self.knocks = 1; self.fastest = launched; }
                if ahead < metres && launched < self.fastest + 12.5 {
                    if v < 4. { press("input_veh_accelerate", 1.); press("input_veh_car_accelerate", 1.); }
                } else {
                    self.stage = 1;
                    self.back = now;
                }
            } else if self.stage == 1 && now < self.back + 2000 && v > 0.3 {
                press("input_veh_brake", 1.);
                press("input_veh_car_brake", 1.);
            }
            // PHOENIX_PRESS from PHOENIX_PRESS_FROM seconds on (16), each held for 0.2 s of its 2.5 s; "-" waits, "a+b" presses both.
            let from_ms = std::env::var("PHOENIX_PRESS_FROM").ok().and_then(|s| s.parse().ok()).unwrap_or(16u64) * 1000;
            if t > from_ms {
                let actions = std::env::var("PHOENIX_PRESS").unwrap_or_default();
                let (i, since) = (((t - from_ms) / 2500) as usize, (t - from_ms) % 2500);
                if let Some(action) = actions.split(',').nth(i).filter(|a| !a.is_empty() && *a != "-") && since < 200 {
                    if since < 30 { self.spins.push(format!("press {t} {action}")); }
                    action.to_lowercase().split('+').for_each(|a| press(a, 1.));
                }
            }
            if now >= self.looked + 500 {
                self.looked = now;
                // What the workshop has put into the livery slots just now (E087).
                let worn = ["livery", "46268fee"].map(|s| {
                    let slot = u32::from_str_radix(s, 16).unwrap_or_else(|_| joaat(s));
                    unsafe { n.call::<1>(SLOT_ITEM, &[car[0], car[1], u64::from(slot)]) }.map_or(0, |v| v[0] as u32)
                });
                let ms = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_millis());
                self.spins.push(format!("worn ms={ms} launched={launched:.1} livery={:08x} second={:08x}", worn[0], worn[1]));
                let camera = unsafe { n.call::<2>(CAM_COORD, &[]) }.map(unpack).map(|c| car_frame(from, way, c)).unwrap_or([0.; 3]);
                self.spins.push(format!("shop {t} launched={launched:.1} ahead={ahead:.2} side={side:.2} up={up:.2} turn={:.2} v={v:.2} driving={driving} camera={:.1},{:.1},{:.1}",
                    heading - way, camera[0], camera[1], camera[2]));
            }
        }
        let effect = VIEWS.iter().find(|v| v.0 == name).map(|v| v.1);
        let measured = name == "firstrev" || matches!(effect, Some(Effect::Drive(..) | Effect::Rev | Effect::Full));
        // The first second is for landing after the car was put down.
        if measured && t > 1000 {
            let v = super::speed(n, car).unwrap_or(0.);
            let press = |names: [&str; 2], value: f32| {
                for name in names.iter().filter(|n| !n.is_empty()) {
                    unsafe { n.call_void(PRESS, &[0, u64::from(joaat(name)), bits(value)]) };
                }
            };
            const GAS: [&str; 2] = ["input_veh_accelerate", "input_veh_car_accelerate"];
            const BRAKE: [&str; 2] = ["input_veh_brake", "input_veh_car_brake"];
            match effect {
                Some(Effect::Drive(turn, hold)) if t < if name == "stop" { 4000 } else { 7000 } => {
                    // Straight on until the speed to hold is reached.
                    if v > 0.93 * hold || hold < 5. {
                        self.stage = 1;
                    }
                    if self.stage == 1 && turn != 0. {
                        press(["input_veh_move_lr", ""], turn);
                        press([if turn < 0. { "input_veh_move_left_only" } else { "input_veh_move_right_only" }, ""], turn.abs());
                    }
                    if v < hold {
                        press(GAS, 1.);
                    }
                }
                // Held on, the brake would turn into reverse gear.
                Some(Effect::Drive(..)) if v > 0.5 => press(BRAKE, 1.),
                Some(Effect::Full | Effect::First) if t > 500 => {
                    press(GAS, 1.);
                    press(["input_veh_handbrake", ""], 1.);
                }
                Some(Effect::Rev) if name != "quiet" && (3000..6000).contains(&t) => {
                    if name == "rev" {
                        press(GAS, 1.);
                    }
                    press(["input_veh_handbrake", ""], 1.);
                }
                Some(Effect::Rev) if name == "rev" && (7500..8500).contains(&t) => press(["input_veh_horn", ""], 1.),
                _ => {}
            }
        }
        if measured && now >= self.noted + 100 {
            self.noted = now;
            let [f, l, u] = self.home.map_or([0.; 3], |(_, at, h)| car_frame(at, h, origin));
            let [x, y, z] = rotation(n, car, joaat("chassis")).unwrap_or([0.; 3]);
            let v = super::speed(n, car).unwrap_or(-1.);
            // The front hubs' way to the windscreen: it changes with the springs and with nothing else.
            let place = |w| joint(n, JOINT_INDEX, car, joaat(w), origin, 6.);
            let hub = |w| Some(place(w)?.iter().zip(place("windscreen")?).map(|(p, q)| (p - q).powi(2)).sum::<f32>().sqrt());
            let [hl, hr] = ["wheel_lf", "wheel_rf"].map(|w| hub(w).unwrap_or(0.));
            self.spins.push(format!("drive {name} {t} v={v:.2} at={f:.2},{l:.2},{u:.3} turn={heading:.4} rot={x:.4},{y:.4},{z:.4} hub={hl:.4},{hr:.4}"));
        }
        if (name == "trynpc" || name.starts_with("ride")) && now >= self.looked + 500 {
            self.looked = now;
            // Nearest car within 2.5 m to the side and 15 m ahead: waiting behind one is not being stuck.
            let others: Vec<Point> = near(n, origin, 2, SET_CAR).into_iter().filter(|&c| c != car)
                .filter_map(|c| coords(n, c)).map(|c| car_frame(origin, heading, c)).filter(|c| c[0].hypot(c[1]) < 100.).collect();
            let ahead = others.iter().filter(|c| c[0] > 0. && c[0] < 15. && c[1].abs() < 2.5 && c[2].abs() < 3.).map(|c| c[0]).fold(-1f32, |m, v| if m < 0. { v } else { m.min(v) });
            let [x, y, z] = origin;
            let shown = self.npc.map(|w| show(n, w));
            self.spins.push(format!(
                "ride {name} {t} at={x:.1},{y:.1},{z:.1} turn={heading:.2} v={:.2} health={:.2} body={:.2} cars={} ahead={ahead:.1} driver={} shown={shown:?}",
                super::speed(n, car).unwrap_or(-1.), float(HEALTH), float(BODY_HEALTH), others.len(),
                super::driver(n, car).is_some_and(|w| w != NONE && Some(w) == self.npc)
            ));
        }
        if name.starts_with("try") && t >= 1000 + 700 * self.stage as u64 && self.stage < 10 {
            self.stage += 1;
            self.try_step(n, name, ped, car, heading, t, self.stage as u64 - 1);
        }
        if now < self.noted + 250 {
            return;
        }
        if name == "first" {
            let point = |f: u64, args: &[u64]| unsafe { n.call::<2>(f, args) }.map(unpack);
            if let (Some(c), Some([rx, _, rz])) = (point(CAM_COORD, &[]), point(CAM_ROT, &[2])) {
                let fov = unsafe { n.call::<1>(CAM_FOV, &[]) }.map_or(0., |v| f32::from_bits(v[0] as u32));
                let [f, l, u] = car_frame(origin, heading, c);
                self.noted = now;
                self.spins.push(format!("camera {t} at={f:.3},{l:.3},{u:.3} pitch={rx:.3} turn={:.3} fov={fov:.1}", rz - heading));
            }
        } else if name == "hood" || name == "nose" {
            self.noted = now;
            let angle = |w: &str| rotation(n, car, joaat(w)).unwrap_or([0.; 3]);
            let ([a, _, c], [b, _, e], [d, _, f]) = (angle("bonnet"), angle("boot"), angle("chassis"));
            let [f1, l1, u1] = coords(n, ped).map_or([0.; 3], |p| car_frame(origin, heading, p));
            self.spins.push(format!("{name} {t} ped={f1:.2},{l1:.2},{u1:.2} bonnet={a:.3},{c:.3} boot={b:.3},{e:.3} chassis={d:.3},{f:.3}"));
        } else if matches!(name, "out" | "in" | "in2" | "in3") {
            self.noted = now;
            let [[a, b, c], [x, y, z]] = ["door_dside_f", "chassis"].map(|w| rotation(n, car, joaat(w)).unwrap_or([0.; 3]));
            self.spins.push(format!("door {name} {t} door={a:.3},{b:.3},{c:.3} chassis={x:.3},{y:.3},{z:.3}"));
        } else if name == "after" || name == "crash" || name.starts_with("wear") {
            self.noted = now;
            let parts: Vec<_> = CAGE.iter().filter_map(|w| Some((w, joint(n, JOINT_INDEX, car, joaat(w), origin, 6.)?)))
                .map(|(w, [x, y, z])| format!("{w}={:.4},{:.4},{:.4}", x - origin[0], y - origin[1], z - origin[2])).collect();
            // SAFETY: a live car on the script tick. Number of parts that came off.
            let off = unsafe { n.call::<1>(OFF, &[car[0], car[1]]) }.map_or(-1, |v| v[0] as i32);
            let [x, y, z] = rotation(n, car, joaat("chassis")).unwrap_or([0.; 3]);
            let windows: String = (0..10u64).map(|i| unsafe { n.call::<1>(INTACT, &[car[0], car[1], i]) }.map_or('?', |v| if v[0] as i32 == 0 { '0' } else { '1' })).collect();
            self.spins.push(format!("cage {name} {t} windows={windows} rot={x:.5},{y:.5},{z:.5} health={:.3} body={:.3} off={} {}", float(HEALTH), float(BODY_HEALTH), off, parts.join(" ")));
        }
    }

    /// One step of a "try" view, every 0.7 s from the first second on: what the car says of itself, then the change.
    fn try_step(&mut self, n: &Natives, name: &str, ped: Handle, car: Handle, heading: f32, t: u64, step: u64) {
        let Some(origin) = coords(n, car) else { return };
        let ([a, b], bits) = (car, |v: f32| u64::from(v.to_bits()));
        // SAFETY (all calls here): live pairs on the script tick, layouts as in natives.h.
        let whole = |f: u64, args: &[u64]| unsafe { n.call::<1>(f, args) }.map_or(-1, |v| v[0] as i32);
        let float = |f: u64, args: &[u64]| unsafe { n.call::<1>(f, args) }.map_or(-1., |v| f32::from_bits(v[0] as u32));
        let windows: String = (0..10).map(|i| whole(INTACT, &[a, b, i]).to_string()).collect();
        self.spins.push(format!(
            "try {name} {t} step={step} windows={windows} loose={:.1} off={} health={:.3} body={:.3}",
            float(LOOSE, &car), whole(OFF, &car), float(HEALTH, &car), float(BODY_HEALTH, &car)
        ));
        let shot = |from: Point, to: Point| {
            let ([ax, az], [bx, bz]) = (super::pack(world(origin, heading, from)), super::pack(world(origin, heading, to)));
            // Packed from, packed to, damage, exact, weapon, nobody as owner, heard, speed, no flag. A shot with a person as
            // owner is never fired (letilav0/VISE, outfits-and-peds-tasks); the weapon is the police sidearm named there.
            unsafe { n.call_void(SHOT, &[ax, az, bx, bz, 50, 1, 0x5875_b5dc, 0, 0, 1, bits(-1.), 0]) };
        };
        // PHOENIX_ITEMS=key,...  PHOENIX_PARTS=slot:part,... (part 0 takes the fitted one off)  PHOENIX_LOOKS=look,...  all in hex
        let list = |name: &str| -> Vec<Vec<u64>> {
            let text = std::env::var(name).unwrap_or_default();
            text.split(',').filter(|w| !w.is_empty()).map(|w| w.split(':').filter_map(|x| u64::from_str_radix(x, 16).ok()).collect()).collect()
        };
        let turn = step as usize;
        match name {
            "tryitems" if step == 0 => {
                for key in list("PHOENIX_ITEMS").into_iter().flatten() {
                    self.spins.push(format!(
                        "item {key:08x} valid={} costs={} fits={} has={}",
                        whole(ITEM_VALID, &[key, 0]), whole(ITEM_COSTS, &[key, 0]), whole(ITEM_FITS, &[key, 0]), whole(ITEM_HAS, &[key, 0])
                    ));
                }
            }
            "tryparts" | "trypartend" | "trypartalone" => {
                let parts = list("PHOENIX_PARTS");
                if step == 0 {
                    let mut slots: Vec<u64> = parts.iter().filter_map(|p| p.first().copied()).collect();
                    slots.dedup();
                    for slot in slots {
                        let all: Vec<u32> = (0..48).collect();
                        self.spins.push(format!("offered slot={slot:08x} any shop: {:08x?}", offered(n, [a, b], slot, &all)));
                        for shop in [2u32, 7, 10, 11] {
                            self.spins.push(format!("offered slot={slot:08x} shop {shop}: {:08x?}", offered(n, [a, b], slot, &[shop])));
                        }
                    }
                }
                if let Some([slot, want]) = turn.checked_sub(1).and_then(|i| parts.get(i)).map(Vec::as_slice) {
                    self.spins.push(format!("part slot={slot:08x} wanted={want:08x} has={:08x}", whole(SLOT_ITEM, &[a, b, *slot])));
                }
                if let Some([slot, want]) = parts.get(turn).map(Vec::as_slice) {
                    let old = whole(SLOT_ITEM, &[a, b, *slot]) as u32;
                    self.spins.push(format!("part slot={slot:08x} before={old:08x}"));
                    // SAFETY: car pair and item, as the workshop's scripts call them.
                    unsafe {
                        // The same part again keeps it on, so that a picture can catch it.
                        if u64::from(old) == *want {
                        } else if old != 0 && u64::from(old) != a & 0xffff_ffff {
                            n.call_void(UNFIT, &[a, b, u64::from(old)]);
                        }
                        if *want != 0 && u64::from(old) != *want {
                            n.call_void(FIT, &[a, b, *want, 0]);
                        }
                    }
                }
            }
            // PHOENIX_SPECS=family,... in hex, PHOENIX_ITEMS=part,... the parts the stored car wears
            "trystored" if step == 0 => {
                let parts: Vec<u32> = list("PHOENIX_ITEMS").into_iter().flatten().map(|p| p as u32).collect();
                let stored = script_list(&parts);
                for spec in list("PHOENIX_SPECS").into_iter().flatten() {
                    self.spins.push(format!("stored {spec:08x} parts={} setup={:08x}", parts.len(), whole(SETUP_FROM, &[0, spec, &raw const stored as u64])));
                }
            }
            "tryuntrack" => {
                if step == 1 {
                    // SAFETY: car pair and item, as the workshop's scripts call them.
                    unsafe { n.call_void(UNFIT, &[a, b, ADVANCED_TRACKER]) };
                }
                self.spins.push(format!("tracker={:08x} step={step}", whole(SLOT_ITEM, &[a, b, u64::from(joaat("tracker"))])));
            }
            "trylooks" if step % 3 != 0 => {
                self.spins.push(format!("tracker={:08x} step={step}", whole(SLOT_ITEM, &[a, b, u64::from(joaat("tracker"))])));
            }
            "trylooks" => {
                if let Some([look, ..]) = list("PHOENIX_LOOKS").get(turn / 3).map(Vec::as_slice) {
                    // SAFETY: car pair and look, void.
                    unsafe { n.call_void(PRESET, &[a, b, *look]) };
                    self.spins.push(format!("look {look:08x}"));
                }
            }
            "trythree" => {
                if step == 0 {
                    (self.three, self.more, self.let_go) = (vec![(car, None)], Some(15.), false); // see `keep`
                }
                if step == 1 {
                    self.more = Some(23.);
                }
                let key = super::model(n, car);
                for c in near(n, origin, 2, SET_CAR) {
                    let close = coords(n, c).is_some_and(|p| (p[0] - origin[0]).hypot(p[1] - origin[1]) < 60.);
                    if close && self.three.len() < 3 && super::model(n, c) == key && !self.three.iter().any(|t| t.0 == c) {
                        self.three.push((c, None));
                    }
                }
                // Two steps from asking for a person to seating them, one more to the drive.
                let (i, player) = ((step / 3) as usize, (coords(n, ped), super::model(n, ped)));
                match step % 3 {
                    0 => {
                        self.person = i < 3;
                        if let Some(([a, b], Some([c, d]))) = i.checked_sub(1).and_then(|i| self.three.get(i).copied()) {
                            unsafe {
                                n.call_void(HANDBRAKE, &[a, b, 0]);
                                n.call_void(ENGINE_ON, &[a, b, 1, 1, 0]);
                                n.call_void(WANDER, &[c, d, a, b, bits(12.), 786_603, 0]);
                            }
                        }
                    }
                    2 => {
                        let taken = |w: Handle| w == ped || self.three.iter().any(|t| t.1 == Some(w));
                        let mut found: Vec<(f32, Handle)> = player.0.map_or(vec![], |at| near(n, at, 1, SET_PED).into_iter()
                            .filter(|&w| !taken(w) && super::model(n, w) == player.1)
                            .filter_map(|w| coords(n, w).map(|p| ((p[0] - at[0]).hypot(p[1] - at[1]), w))).collect());
                        found.sort_by(|x, y| x.0.total_cmp(&y.0));
                        if let (Some(t), Some(&(_, w))) = (self.three.get_mut(i), found.first()) {
                            t.1 = Some(w);
                            unsafe { n.call_void(PED_INTO, &[w[0], w[1], t.0[0], t.0[1], super::DRIVER]) };
                            show(n, w);
                        }
                        self.spins.push(format!("three cars={} person{i}={:x?} said={}", self.three.len(), found.first(), super::person::said()));
                    }
                    _ => {}
                }
            }
            "trynpc" => {
                let speed = super::speed(n, car).unwrap_or(-1.);
                self.spins.push(format!("npc at {:.1},{:.1},{:.1} speed={speed:.2}", origin[0], origin[1], origin[2]));
                if step == 0 {
                    (self.npc, self.npc_seated) = (None, 0); // a new car needs a new person
                }
                if step == 1 {
                    self.person = true; // see `keep`
                }
                if self.npc.is_none() && step >= 3 {
                    // The nearest-person call finds nobody even with people around (E024), so ask for everything near a point.
                    let (people, cars) = (near(n, origin, 1, SET_PED), near(n, origin, 2, SET_CAR));
                    let drivers = cars.iter().filter_map(|&c| super::driver(n, c)).filter(|w| w[0] != 0).count();
                    let mut far: Vec<(f32, Handle)> = people.iter().filter(|&&w| w != ped && super::model(n, w) == super::model(n, ped))
                        .filter_map(|&w| coords(n, w).map(|at| ((0..3).map(|k| (at[k] - origin[k]).powi(2)).sum::<f32>(), w))).collect();
                    far.sort_by(|x, y| x.0.total_cmp(&y.0));
                    // The one we made stands 2 m away and has the player's model; a passer-by would get out again (E044, `dv3`).
                    self.npc = far.first().filter(|x| x.0 < 36. || std::env::var_os("PHOENIX_DRIVE_RIDE").is_none()).map(|x| x.1);
                    self.spins.push(format!("npc {}", super::person::said()));
                    self.spins.push(format!("npc people={} cars={} drivers={drivers} nearest={:?} m {:x?} player {ped:x?}", people.len(), cars.len(), far.first().map(|x| x.0.sqrt()), self.npc));
                    if let Some([c, d]) = self.npc {
                        // SAFETY: person and car pair, driver's seat.
                        unsafe { n.call_void(PED_INTO, &[c, d, a, b, super::DRIVER]) };
                        self.npc_seated = 1;
                    }
                }
                if let (true, Some([c, d])) = (step > 3 && self.npc_seated == 1, self.npc) {
                    self.npc_seated = 2;
                    // PHOENIX_DRIVE_RIDE=1: the player rides along, or a long drive leaves the loaded streets.
                    if std::env::var_os("PHOENIX_DRIVE_RIDE").is_some() {
                        // SAFETY: player's person and car pair, first passenger seat, as in the view `swap`.
                        unsafe {
                            n.call_void(PED_FLAG, &[ped[0], ped[1], STAY_PASSENGER, 1]);
                            n.call_void(super::SEAT, &[ped[0], ped[1], a, b, 0]);
                        }
                    }
                    // SAFETY: person, car, m/s, style, no flag (natives.h:6484); the handbrake as for our own driver.
                    unsafe {
                        n.call_void(HANDBRAKE, &[a, b, 0]);
                        n.call_void(ENGINE_ON, &[a, b, 1, 1, 0]);
                        n.call_void(WANDER, &[c, d, a, b, bits(12.), 786_603, 0]);
                    }
                }
            }
            _ => {}
        }
        // Steep from outside, so that the driver is not hit.
        const FRONT: (Point, Point) = ([3., -0.4, 2.2], [0.5, -0.4, 0.]);
        const SIDE: (Point, Point) = ([0., -2.6, 1.9], [0., -0.5, -0.2]);
        unsafe {
            match (name, step) {
                ("tryglass", i @ 1..5) => {
                    let pane = ["windscreen", "window_lf", "window_rf", "windscreen_r"][i as usize - 1];
                    let Some(at) = joint(n, JOINT_INDEX, car, joaat(pane), origin, 6.) else { return };
                    // From outside towards the middle of the car, a little down.
                    let away = [origin[0] - at[0], origin[1] - at[1], -0.2];
                    let ([ax, az], [bx, bz]) = (super::pack(at), super::pack(away));
                    n.call_void(BREAK_GLASS, &[a, b, ax, az, bits(1.), bx, bz, bits(1000.), 0, 1]);
                }
                // Windscreen, side window, door below it, then the windscreen three times more.
                ("tryshot", 1) => shot(FRONT.0, FRONT.1),
                ("tryshot", 3) => shot(SIDE.0, SIDE.1),
                ("tryshot", 5) => shot([0., -2.6, 0.4], [0., -0.5, -0.2]),
                ("tryshot", i @ 7..10) => shot([3., -0.5 + 0.1 * (i - 7) as f32, 2.2], [0.5, -0.5 + 0.1 * (i - 7) as f32, 0.]),
                ("trywinoff", i @ 0..8) => { n.call_void(WINDOW_OFF, &[a, b, i]); }
                ("trywindown", 0) => { n.call_void(WINDOWS_DOWN, &car); }
                ("trywindown", 7) => (0..8).for_each(|i| { n.call_void(WINDOW_UP, &[a, b, i]); }),
                ("trydirt", 0) => { n.call_void(DIRT, &[a, b, bits(1.)]); }
                ("trydirt", 3) => { n.call_void(DIRT, &[a, b, bits(15.)]); }
                ("trydirt", 6) => { n.call_void(DIRT, &[a, b, 0]); }
                ("trydoors", i @ 0..6) => { n.call_void(DOOR_BROKEN, &[a, b, i, 0]); }
                ("tryfix", 0) => { n.call_void(FIX, &car); }
                ("tryfacts", 0) => self.spins.push(format!(
                    "facts colours={} doors={} passengers={} layout={:08x} top={:.2} accel={:.3} tyres_burst={} sprayable={} convertible={} plate={:08x}",
                    whole(COLOURS, &car), whole(DOORS, &car), whole(PASSENGERS, &car), whole(LAYOUT, &car),
                    float(TOP_SPEED, &car), float(ACCELERATION, &[a, b, 0]), whole(TYRES_BURST, &car),
                    whole(SPRAYABLE, &car), whole(CONVERTIBLE, &[a, b, 0]), whole(PLATE, &car)
                )),
                ("tryfacts", 1) => { n.call_void(MOD_KIT, &[a, b, 0]); }
                _ => {}
            }
        }
    }

    /// Every tick of the phase: takes the picture back if the title stopped rendering ours.
    pub fn keep(&mut self, host: &Host, n: &Natives, car: Handle, heading: f32) {
        let Some((camera, director)) = self.camera else { return };
        self.diagnose(n, car, heading);
        if let (Some(back), Some(at), Some(key)) = (self.more.take(), coords(n, car), super::model(n, car)) {
            // `payload` itself goes 6 m ahead.
            let asked = super::payload(key, world(at, heading, [-back - 6., 0., 0.3]), heading)
                .is_some_and(|msg| host.events().emit("pengvin:spawn_vehicle", &msg, 0));
            self.spins.push(format!("three asked for a car {back} m behind: {asked}"));
        }
        if std::mem::take(&mut self.person)
            && let (Some((ped, at, _)), Some(key)) = (super::player(n), super::player(n).and_then(|(p, _, _)| super::model(n, p)))
        {
            let asked = super::person::ask(host, key, [at[0] + 1.5, at[1] + 1.5, at[2]], heading);
            self.spins.push(format!("npc person asked={asked} model={key:x} player={ped:x?}"));
        }
        if let Some((name, speed)) = self.rolling
            && let Some(origin) = coords(n, car)
        {
            let v = super::speed(n, car).unwrap_or(0.);
            let now = unix_ms();
            if !matches!(name, "sprint" | "stop" | "crawl" | "circle" | "circleright") && self.spins.len() < 12 && v > 2. && now > self.since + 1500 && name != "after" {
                let turns: Vec<_> = ["wheel_lf", "wheel_rf", "wheel_lr", "wheel_rr"]
                    .iter()
                    .filter_map(|w| rotation(n, car, joaat(w)))
                    .map(|[x, y, z]| format!("{x:.3},{y:.3},{z:.3}"))
                    .collect();
                self.spins.push(format!("{} {v:.2} {}", now - self.since, turns.join(" ")));
            }
            if name.starts_with("bump") && self.fastest < 0. && now > self.back {
                // Stopped by a knock: give the lids a moment, then back off for a harder one.
                self.knocks += 1;
                self.back = now + 600;
                self.fastest = 0.;
            }
            let resting = name.starts_with("bump") && self.knocks > 0 && now < self.back;
            let backing = name.starts_with("bump") && !resting && now < self.back + 1300;
            let speed = if name.starts_with("bump") { speed + HARDER * f32::from(self.knocks) } else { speed };
            // Without a crash before it: 190 m to the first obstacle.
            let speed = if name == "bumpnose" && self.knocks == 0 { 14. } else { speed };
            keep_shut(n, car, name);
            let hits = name == "crash" || name.starts_with("wear") || name.starts_with("bump");
            if (hits || name == "after") && now >= self.looked + 100 {
                self.looked = now;
                let parts: Vec<_> = LIDS
                    .iter()
                    .filter_map(|w| Some((w, rotation(n, car, joaat(w))?)))
                    .map(|(w, [x, y, z])| format!("{w}={x:.4},{y:.4},{z:.4}"))
                    .collect();
                // Where it is and how it is turned, against its first place: does the place of impact explain the damage (DAM-008)?
                let place = self.home.map_or(String::new(), |(_, at, h)| {
                    let ([f, l, u], turn) = (car_frame(at, h, origin), super::car_heading(n, car).unwrap_or(h) - h);
                    format!(" pos={f:.2},{l:.3},{u:.2},{turn:.4} health={:.3}", unsafe { n.call::<1>(HEALTH, &car) }.map_or(-1., |v| f32::from_bits(v[0] as u32)))
                });
                self.spins.push(format!("lids {name}{} {} {v:.2} {}{place}", self.knocks, now - self.since, parts.join(" ")));
            }
            if hits && !backing && !resting {
                // Stopped from full speed within a tick or two: it hit something.
                if self.fastest > 0.6 * speed && v < 0.6 * self.fastest {
                    self.fastest = -v;
                }
                self.fastest = if self.fastest < 0. { self.fastest } else { self.fastest.max(v) };
            }
            if speed > 0. && !resting && (!hits || self.fastest >= 0.) {
                super::forward(n, car, if backing { -BUMP } else { speed });
            }
            let (eye, to) = framing(name, [0.; 3], [0.; 3]);
            let heading = super::car_heading(n, car).unwrap_or(heading);
            let (eye, to) = (world(origin, heading, eye), world(origin, heading, to));
            let [pitch, yaw] = aim(eye, to);
            let bits = |v: f32| u64::from(v.to_bits());
            let id = u64::from(camera as u32);
            // SAFETY: as in `show`.
            unsafe {
                n.call_void(SET_COORD, &[id, bits(eye[0]) | bits(eye[1]) << 32, bits(eye[2])]);
                n.call_void(SET_ROT, &[id, bits(pitch), bits(yaw), 2, 0]);
            }
        }
        if self.chase {
            return;
        }
        if self.first {
            // Once our camera is gone.
            if !self.pressed && unix_ms() > self.since + 600 {
                self.pressed = true;
                TOGGLE.store(1, Ordering::Release);
            }
            return;
        }
        // SAFETY: a u32 in the live director.
        let state = unsafe { host.memory().read_val::<u32>(director + RENDER_STATE) };
        if state.is_some_and(|s| s > 1) {
            self.render(host, director, true);
            self.retakes += 1;
        }
    }

    /// `name start end` in unix ms: the runner picks the pictures taken inside it.
    pub fn window(&self, step: u8) -> String {
        format!("{}\t{}\t{}\n", view(step).0, self.since, unix_ms())
    }

    /// Gives the picture back and shuts the doors. Safe to call when nothing was made.
    pub fn end(&mut self, host: &Host, n: &Natives, car: Option<Handle>) -> Option<String> {
        let (camera, director) = self.camera.take()?;
        GATE.store(0, Ordering::Release);
        // SAFETY: camera id -> bool (flight.rs `DoesCamExist`).
        let live = unsafe { n.call::<1>(EXISTS, &[u64::from(camera as u32)]) }.is_some_and(|v| v[0] as u32 != 0);
        self.render(host, director, false);
        Self::locked(host, || {
            // SAFETY: (director, camera id), void; does nothing for an id it does not own.
            let _ = unsafe {
                host.memory()
                    .call_win64(host.title_base() + DESTROY, &[director as u64, u64::from(camera as u32)])
            };
        });
        if let Some([a, b]) = car {
            // SAFETY: car pair, instantly, void.
            unsafe { n.call_void(DOORS_SHUT, &[a, b, 1]) };
            self.put(n, [a, b], 60.); // out of the next car's way
        }
        self.fastest = 0.;
        let retakes = std::mem::take(&mut self.retakes);
        Some(format!("views_done camera={camera} live={live} retakes={retakes}"))
    }
}

/// The seated player's bones in the car's frame, one log line.
pub fn skeleton(n: &Natives, ped: Handle, car: Handle, heading: f32) -> Option<String> {
    let (origin, root) = (coords(n, car)?, coords(n, ped)?);
    let parts: Vec<_> = BONES
        .iter()
        .filter_map(|&(name, id)| {
            let [f, l, u] = car_frame(origin, heading, bone(n, ped, id, root)?);
            Some(format!("{name}={f:.3},{l:.3},{u:.3}"))
        })
        .collect();
    let joints = JOINTS.iter().filter_map(|name| {
        let [f, l, u] = car_frame(origin, heading, joint(n, JOINT_INDEX, car, joaat(name), origin, 4.)?);
        Some(format!("{name}={f:.3},{l:.3},{u:.3}"))
    });
    // How the game turns the panes below their door: nothing on a closed stock car.
    let turns = ["door_dside_f", "window_lf_mover", "window_lf"].iter().filter_map(|w| {
        let [x, y, z] = rotation(n, car, joaat(w))?;
        Some(format!("{w}_turn={x:.3},{y:.3},{:.3}", z - heading))
    });
    let parts: Vec<_> = parts.into_iter().chain(joints).chain(turns).collect();
    let speed = super::speed(n, car).unwrap_or(-1.);
    (!parts.is_empty()).then(|| format!("speed={speed:.1} {}", parts.join(" ")))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn world_inverts_the_car_frame_and_aim_points_at_the_target() {
        let (car, heading) = ([10., 20., 5.], 0.7);
        for p in [[1., 2., 0.5], [-3., 0.4, -1.]] {
            let back = car_frame(car, heading, world(car, heading, p));
            assert!((0..3).all(|k| (back[k] - p[k]).abs() < 1e-5), "{back:?}");
        }
        // Title heading: 0 looks north (+y), +pi/2 looks west (-x).
        let [pitch, yaw] = aim([0.; 3], [0., 1., 0.]);
        assert!(pitch.abs() < 1e-6 && yaw.abs() < 1e-6);
        let [pitch, yaw] = aim([0.; 3], [-1., 0., 1.]);
        assert!((yaw - std::f32::consts::FRAC_PI_2).abs() < 1e-6 && (pitch - std::f32::consts::FRAC_PI_4).abs() < 1e-6);
    }

    #[test]
    fn name_hash_matches_the_known_bones() {
        for (name, id) in [("skel_head", BONES[0].1), ("skel_pelvis", BONES[2].1), ("skel_l_foot", BONES[5].1)] {
            assert_eq!(joaat(name), id, "{name}");
        }
    }

    #[test]
    fn every_view_is_framed_and_cabin_views_stay_on_the_passenger_side() {
        for side in [1., -1.] {
            let (head, pelvis) = ([0., 0.4 * side, 0.6], [-0.1, 0.4 * side, 0.]);
            for (name, _, fov) in VIEWS {
                let (eye, to) = framing(name, head, pelvis);
                assert!(eye != to && (3.0..90.0).contains(&fov), "{name}");
            }
            for name in ["beside", "seat"] {
                assert!(framing(name, head, pelvis).0[1] * side < 0.4, "{name}");
            }
            assert!(framing("window", head, pelvis).0[1] * side > 1.5);
        }
        assert_eq!(pick("eye, seat").unwrap(), [5, 8]);
        assert!(pick("eye,nowhere").is_err());
        assert_eq!(count(), DEFAULT as u8);
    }
}
