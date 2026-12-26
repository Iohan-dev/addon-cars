"""Puts the donor's lamps onto the Furai's own lenses, as the last step of furai.sh build.
  furai_lamps.py DIR SET      DIR: folder of dyfurai.vehicle and dyfurai.glb. SET: the startup set, changed in place
Without this the glow points stay where the Vitello has them, some of them 30 cm in the air, and the lenses stay dark. Every bar is
made the way stock strips are (LAM-006, E058): its points run along its middle, its mesh hangs on the lamp's joint, and every vertex
names its own place on the row of points. So the bar glows as a whole and no single points show."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

RESEARCH = Path(__file__).resolve().parents[3]/"vehicle-research/tools"
if not RESEARCH.is_dir():                                    # in the published folder the research tools lie at the top
    RESEARCH = Path(__file__).resolve().parents[4]/"tools"
sys.path.insert(0, str(RESEARCH))
import stations                                             # also puts the Forge clone on the path
import project
from complex_drawable import scene_instances
from lamppoints import addressed, evenly, halves
from meta import joaat
from reference_data import reference
from vehicle_lighting import array, islands
from vehicle_scene import affine, compose

CAR, DONOR = "dyfurai", "vitello"
BULB, STRIP = 0, 0x40000


def surfaces(folder):
    """{(node, material without its number): [(corners of the triangles in native axes, one array per connected piece)]}"""
    doc, blob = project.read_geometry_source(folder/f"{CAR}.glb")
    config = json.loads((folder/f"{CAR}.vehicle").read_text())["config"]
    fit = scene_instances(doc, config, reference(DONOR+"_hi.zft")[1], placement_only=True)
    found = {}

    def visit(i, matrix):
        n = doc["nodes"][i]
        matrix = compose(matrix, affine(n))
        for prim in doc["meshes"][n["mesh"]]["primitives"] if "mesh" in n else ():
            name = doc["materials"][prim["material"]]["name"].split(" ")
            m = np.asarray(matrix)
            x, y, z = (array(doc, blob, prim["attributes"]["POSITION"]).reshape(-1, 3)@m[:3, :3].T+m[:3, 3]).T
            points, faces = np.c_[x, -z, y], array(doc, blob, prim["indices"]).reshape(-1, 3)
            for ids in islands(faces.reshape(-1)).values():
                found.setdefault((n["name"], " ".join(name[:2])), []).append(points[faces[np.isin(faces[:, 0], ids)]])
        for c in n.get("children", ()):
            visit(c, matrix)
    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(i, fit)
    return found


def side(triangles, sign):
    return triangles[triangles.mean(1)[:, 0]*sign > 0]


def lamps(found):
    """lamp -> (kind, [(piece of lens or None, its points)]). The mod has no lens for the indicators, so one line of each group is theirs:
    in front the middle one of the three round the nose, at the back the longer of the two crossing lines."""
    glow, out = "vehicle_lightsemissive ", {}
    white = found["bodyshell", glow+"dy_h_lg_on"]; tall = lambda t: t[:, :, 2].max()
    nose = sorted((t for t in white if t[:, :, 1].min() > 0 and len(t) > 9), key=tall)       # lowest, middle, uppermost
    scraps = [t for t in white if t[:, :, 1].min() > 0 and len(t) <= 9]                      # ends of the lowest line
    flank = [t for t in white if t[:, :, 1].max() < 0]
    panel = np.concatenate(found["bodyshell", glow+"dy_lg_r_on"]); brake = [(panel, evenly(panel))]
    for sign, l in ((-1, "l"), (1, "r")):
        # One half of the lens each, as on stock cars: a high beam without a surface shows as bare white dots (E068)
        high, low = halves(np.concatenate(found[f"headlight_{l}", glow+"dy_h_lg_on"]))
        red = sorted(found[f"taillight_{l}", glow+"dy_lg_r_on"], key=len)                    # scrap, brake line, inner bar, indicator line, outer bar
        ends, stop, inner, turn, bar = red; line = evenly(inner)
        out[f"headlight_{l}"], out[f"headlight_hi_{l}"] = (BULB, [low]), (BULB, [high])
        lowest = np.concatenate([side(t, sign) for t in (nose[0], *scraps)])
        out[f"drlight_{l}f"] = STRIP, [(side(nose[2], sign), evenly(side(nose[2], sign))), (lowest, evenly(side(nose[0], sign)))]
        out[f"indicator_{l}m"] = STRIP, [(side(nose[1], sign), evenly(side(nose[1], sign)))]
        out[f"indicator_{l}m1"] = STRIP, [(t, evenly(t)) for t in flank if t[:, :, 0].mean()*sign > 0 and len(t) > 1]
        out[f"taillight_{l}"] = STRIP, [(bar, evenly(bar)), (np.concatenate([inner, ends]), line)]
        out[f"indicator_{l}r"] = STRIP, [(turn, evenly(turn))]
        out[f"reversinglight_{l}"] = BULB, [(None, line[[abs(line[:, 0]).argmin()]])]
        brake.append((stop, evenly(stop)))
    out["brakelight_m"] = STRIP, brake
    plate = np.concatenate(found["bodyshell", "vehicle_licenseplate"]).reshape(-1, 3)
    top = plate[plate[:, 2] > plate[:, 2].max()-.01]
    out["platelight"], out["platelight1"] = ((BULB, [(None, top[[abs(top[:, 0]-x).argmin()]])]) for x in (-.07, .07))
    return out


def layout(places, room):
    """setfield.py options for a table filled anew, lamp after lamp, in the rows the compiler added behind the donor's (room in all), and {lamp: [[x, y, z, place on the row]] of its lens vertices}"""
    points, table = stations.catalogue(DONOR); names = {joaat(n): n for n in places}; lines, lenses, first = [], {}, len(points)
    if missing := set(names)-set(table):
        raise SystemExit(f"the donor has no lamp {sorted(names[h] for h in missing)}")
    for h, (old, count, flag) in table.items():
        name = names.get(h)
        if name is None:                                        # doors, boot: the donor's own rows, left as they are
            continue
        flag, parts = places[name]; xyz = np.concatenate([p for _, p in parts]); count = len(xyz)
        rows = np.c_[xyz, (np.arange(count)+.5)/count]; lines.append(f"{CAR}:lamp.{name}={first},{count},{flag}"); start = 0
        for lens, p in parts:
            if lens is not None:
                lenses.setdefault(name, []).extend(addressed(lens, p, start, count))
            start += len(p)
        lines += [f"{CAR}:object.coronaPositions[{first+i}]=({x:.3f},{y:.3f},{z:.3f},{u:.6g})" for i, (x, y, z, u) in enumerate(rows)]
        first += count
    if first > room:
        raise SystemExit(f"{first} points, the car's list has room for {room}: compile with VF_LAMP_POINTS={CAR}:ROWS")
    return lines, lenses, first-len(points)


def main(folder, target):
    first, second = (target.with_name(target.name+f"-lamps{k}") for k in (1, 2))
    for p in (first, second):
        shutil.rmtree(p, ignore_errors=True)
    tool = lambda name, *args: subprocess.run([sys.executable, "-B", "-W", "ignore", name, *map(str, args)], cwd=RESEARCH, check=True, stdout=subprocess.DEVNULL)
    lines, lenses, count = layout(lamps(surfaces(folder)), len(stations.points(target, CAR)[0]))
    with tempfile.TemporaryDirectory(prefix="lamps-") as t:      # its path must not hold a space
        (Path(t)/"lenses.json").write_text(json.dumps(lenses)); (Path(t)/"rows.txt").write_text("\n".join(lines))
        tool("patchset.py", target, first, CAR, f"lenses {t}/lenses.json")
        tool("setfield.py", first, second, f"@{t}/rows.txt")
    shutil.rmtree(first)
    shutil.rmtree(target)
    second.rename(target)
    print(f"lamps: {count} points, {len(lenses)} lamps with lenses of their own")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*(Path(p).resolve() for p in sys.argv[1:]))
