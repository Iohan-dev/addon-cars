"""Print a Markdown card (Python 3.11+, NumPy). See --help.
In CAR_DIR/real.toml use [length_mm] or another FIGURES key with value = 4689,
unit = "mm", source = "https://…" and optional note, reason and basis strings.
For tyre_front/tyre_rear use unit = "size" and value = "195/50 R20" (section width
and nominal outer diameter). For [[pictures]] use view, game (path) and real (URL).
Optional game.json uses the same numeric keys and units, each with {"value": 4690,
"from": "checkcar.py"} or a list of those objects. Supply only measurements.
Compare matching basis strings. Defaults for 0–100 and turn are "standing start"
and "kerb to kerb". Use "one-foot rollout" when applicable. Limits are 2%/10%.
Named runs use the first qualifying step. Sprint interpolates to 100 km/h from
the near-rest sample at launch; braking excludes drops above 35 m/s². Crawl gives
chassis path diameter, turned into kerb to kerb with the real wheelbase and track. Supply measured top speed via JSON.
"""
import argparse, json, os, re, sys, tomllib
from collections import defaultdict
from math import isfinite
from pathlib import Path
from statistics import median
from urllib.parse import quote, urlsplit

import numpy as np

FIGURES = {
    "length_mm": ("Length", "mm"), "width_mm": ("Width", "mm"),
    "height_mm": ("Height", "mm"), "wheelbase_mm": ("Wheelbase", "mm"),
    "track_front_mm": ("Front track", "mm"), "track_rear_mm": ("Rear track", "mm"),
    "tyre_width_front_mm": ("Front tyre width", "mm"), "tyre_diameter_front_mm": ("Front tyre diameter", "mm"),
    "tyre_width_rear_mm": ("Rear tyre width", "mm"), "tyre_diameter_rear_mm": ("Rear tyre diameter", "mm"),
    "ground_clearance_mm": ("Ground clearance", "mm"), "weight_kg": ("Weight", "kg"),
    "power_kw": ("Power", "kW"), "accel_0_100_s": ("0–100 km/h", "s"),
    "top_speed_kmh": ("Top speed", "km/h"), "brake_100_0_m": ("100–0 km/h braking", "m"),
    "turning_circle_m": ("Turning circle", "m"),
}
BASES = {"accel_0_100_s": "standing start", "turning_circle_m": "kerb to kerb"}
DRIVE = re.compile(r"wheels=(\S+) step=(\d+) drive (sprint|stop|crawl) (\d+) "
                   r"v=(\S+) at=([^,]+),([^,]+),\S+ turn=(\S+)")
TARGET = 100 / 3.6


def read_drive(log, slot="extra"):
    """Extract one measurement per figure for the selected wheels label."""
    steps, found = defaultdict(list), {}
    for match in DRIVE.finditer(log):
        car, step, view, *sample = match.groups()
        if car == slot:
            steps[int(step), view].append(tuple(map(float, sample)))
    for (step, view), samples in sorted(steps.items()):
        ms, v, x, y, heading = np.array(samples).T
        if not np.isfinite(samples).all() or (np.diff(ms) <= 0).any() or (v < 0).any():
            continue
        t = ms / 1000
        origin = f"{slot}, {view}, step {step}"
        if view == "crawl":
            steady = (t > 4.5) & (t < 7) & (v > 1)
            if steady.sum() >= 6 and np.ptp(t[steady]) >= 0.5:
                rate = np.polyfit(t[steady], np.unwrap(heading[steady]), 1)[0]
                if abs(rate) > .01:
                    diameter = float(2 * v[steady].mean() / abs(rate))
                    found.setdefault("turning_circle_m", {"value": diameter, "basis": "chassis path", "from": origin})
            continue
        brake_at = 7 if view == "sprint" else 4
        if view == "sprint":
            still = np.flatnonzero((t >= .8) & (t <= 1.25) & (v <= .1))
            crossed = np.flatnonzero((v[:-1] < TARGET) & (v[1:] >= TARGET) & (t[1:] < brake_at))
            if still.size and crossed.size and still[-1] <= crossed[0]:
                i = crossed[0]
                hit = np.interp(TARGET, v[i:i+2], t[i:i+2])
                found.setdefault("accel_0_100_s", {"value": float(hit - t[still[-1]]), "from": origin})
        for i in np.flatnonzero((v[:-1] >= TARGET) & (v[1:] < TARGET)):
            part = (v[i] - TARGET) / (v[i] - v[i+1])
            rest = np.flatnonzero((t > t[i]) & (v == 0))
            if not rest.size or t[i] + part * (t[i+1] - t[i]) < brake_at:
                continue
            j = rest[0]
            if (np.diff(v[i:j+1]) < -35 * np.diff(t[i:j+1])).any():
                continue
            distance = np.hypot(x[j] - x[i] - part * (x[i+1] - x[i]),
                                y[j] - y[i] - part * (y[i+1] - y[i]))
            if distance > 0:
                found.setdefault("brake_100_0_m", {"value": float(distance), "from": origin})
    return found


def read_runs(runs_dir, names, slot="extra"):
    readings = defaultdict(list)
    for name in dict.fromkeys(names):
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise ValueError(f"invalid run name: {name}")
        log = Path(runs_dir) / name / "mods/.pengvin/logs/phoenix-drive.log"
        for key, row in read_drive(log.read_text(errors="replace"), slot).items():
            readings[key].append(dict(row, **{"from": f"{name} ({row['from']})"}))
    return dict(readings)


def kerb(path, wheelbase, track):
    """Circle of the outer front tyre from the circle of the car's middle, which lies half way between the axles (m)."""
    rear = ((path/2)**2 - (wheelbase/2)**2)**.5
    return 2*((rear + track/2)**2 + wheelbase**2)**.5


def cell(value):
    return " ".join(str(value).splitlines()).replace("|", r"\|")


def url(value):
    return isinstance(value, str) and not any(c.isspace() for c in value) and (
        (parts := urlsplit(value)).scheme in ("http", "https") and bool(parts.netloc))


def link(label, target):
    return f"[{cell(label)}](<{quote(target, safe='/:?#%&=@!$+,;~')}>)"


def number(row, key):
    value = row.get("value")
    if type(value) not in (int, float) or not isfinite(value) or value <= 0:
        raise ValueError(f"{key}: expected a positive finite value")
    return value


def tyre_figures(real):
    for axle in ("front", "rear"):
        if (row := real.pop(f"tyre_{axle}", None)) is None:
            continue
        match = re.fullmatch(r"(\d+)/(\d+)\s*R(\d+(?:\.\d+)?)", str(row.get("value", "")))
        if not match or row.get("unit") != "size":
            raise ValueError(f"tyre_{axle}: expected a tyre size such as 195/50 R20")
        width, ratio, rim = map(float, match.groups())
        note = " · ".join(filter(None, (row["value"], row.get("note"))))
        for label, value in (("width", width), ("diameter", 25.4*rim + 2*width*ratio/100)):
            real.setdefault(f"tyre_{label}_{axle}_mm", dict(row, value=value, unit="mm", note=note))


def card(name, real, game):
    real = dict(real)
    pictures = real.pop("pictures", [])
    for key, row in real.items():
        source = row.get("source")
        if not url(source):
            raise ValueError(f"{key}: source must be an HTTP(S) URL")
    tyre_figures(real)
    if unknown := (real.keys() | game.keys()) - FIGURES.keys():
        raise ValueError(f"unknown figures: {', '.join(sorted(unknown))}")
    out = [f"# {cell(name)}", "", "| Figure | Real | Source | Game and provenance | Difference | Verdict |",
           "| --- | --- | --- | --- | --- | --- |"]
    for key, (label, unit) in FIGURES.items():
        actual, rows = real.get(key), game.get(key, [])
        groups = defaultdict(list)
        for row in rows if isinstance(rows, list) else [rows]:
            origin = row.get("from")
            if not isinstance(origin, str) or not origin.strip():
                raise ValueError(f"{key}: measurement needs 'from'")
            groups[row.get("basis", BASES.get(key))].append((number(row, key), cell(origin)))
        figures, reference, source, difference = [], "—", "—", "—"
        verdict = "not measured" if not groups else "no real figure"
        for basis, samples in groups.items():
            values, origins = zip(*samples)
            spread = f"; spread {max(values)-min(values):g} {unit}" if len(values) > 1 else ""
            method = f", {cell(basis)}" if basis else ""
            figures.append(f"{median(values):g} {unit}{spread} ({', '.join(origins)}{method})")
        if actual is not None:
            value = number(actual, key)
            if actual.get("unit") != unit:
                raise ValueError(f"{key}: expected unit {unit}")
            basis = actual.get("basis", BASES.get(key))
            note = " · ".join(cell(x) for x in (actual.get("basis"), actual.get("note")) if x)
            reference = f"{value:g} {unit}" + (f" ({note})" if note else "")
            url_or_label = actual["source"]
            source = link("Source", url_or_label)
            if basis in groups:
                delta = median(sample for sample, _ in groups[basis]) - value
                percent = delta * 100 / value
                difference = f"{delta:+g} {unit} ({percent:+.1f} %)"
                reason = (actual.get("reason") or "").strip()
                verdict = ("within limit" if abs(percent) <= (2 if unit == "mm" else 10)
                           else f"differs, {cell(reason)}" if reason else "differs, no reason given")
            elif groups:
                verdict = "different methods"
        out.append(f"| {label} | {reference} | {source} | {'<br>'.join(figures) or 'not measured'} | {difference} | {verdict} |")
    if pictures:
        out += ["", "| View | Our picture | Real photo |", "| --- | --- | --- |"]
    for picture in pictures:
        if not url(picture.get("real")):
            raise ValueError("picture: real photo needs an HTTP(S) URL")
        ours = picture["game"]
        out.append(f"| {cell(picture['view'])} | {link(ours, ours)} | {link('Photo', picture['real'])} |")
    return "\n".join(out) + "\n"


def read_toml(path):
    return tomllib.loads(path.read_text(encoding="utf-8"))


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("car", nargs="?", type=Path, default=Path.cwd())
    for opt in ("real", "game"):
        cli.add_argument(f"--{opt}", type=Path)
    cli.add_argument("--name")
    cli.add_argument("--model", help="model name in the set, for a car without car.toml")
    cli.add_argument("--set", type=Path, help="startup set: sizes are measured on the car's finished files (tyres.py)")
    cli.add_argument("--runs", nargs="+", default=[])
    cli.add_argument("--slot", default="extra")
    cli.add_argument("--runs-dir", type=Path, default=Path(os.environ.get("LAB_RUNS") or Path(__file__).resolve().parents[2]/"vfs-port/build/lab/runs"))
    args = cli.parse_args(argv)
    try:
        car = args.car / "car.toml"
        name = args.name or (read_toml(car).get("name") if car.is_file() else None) or args.car.name
        real = read_toml(args.real or args.car / "real.toml")
        path = args.game or args.car / "game.json"
        game = json.loads(path.read_text()) if args.game or path.is_file() else {}
        if args.set:
            import tyres
            model = args.model or read_toml(car)["model"]
            for key, metres in tyres.sizes(args.set, model).items():
                game.setdefault(key, []).append({"value": round(float(metres)*1000), "from": f"files of {args.set.name}"})
        for key, readings in read_runs(args.runs_dir, args.runs, args.slot).items():
            other = game.get(key, [])
            game[key] = (other if isinstance(other, list) else [other]) + readings
        if "wheelbase_mm" in real and "track_front_mm" in real:
            for row in game.get("turning_circle_m", []):
                if row.get("basis") == "chassis path":
                    row.update(value=round(kerb(row["value"], real["wheelbase_mm"]["value"]/1000, real["track_front_mm"]["value"]/1000), 2), basis="kerb to kerb", **{"from": row["from"]+", from the path of the car's middle"})
        print(card(name, real, game), end="")
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as error:
        print(f"FAIL {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
