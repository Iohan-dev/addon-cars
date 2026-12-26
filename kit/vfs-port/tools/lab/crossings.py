"""Where something hides the Furai's lines of light (E073). Reads the built geometry, no game needed; about 30 seconds.
  crossings.py DIR [LAMP] [--all] DIR: folder of dyfurai.vehicle and dyfurai.glb (after furai.sh, or furai_fit.py fit)
For every line, seen from six places on each side: centimetres hidden by dark things (the body, a line that is off then) and by lines that shine
at the same time. Only breaks count: stretches with the line visible on both sides, since the ends run under the bodywork. Ends with 1 if dark
things hide more than 3 mm of a line. --all names every hidden stretch."""
import multiprocessing, os, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from pathlib import Path
import numpy as np

PORT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(PORT/"tools/gta5")]
import furai_lamps

UNLIT = ("default dy_h_lg", "default dy_lg_r")
LIMIT = .3                           # cm
FRONT = [(-1.2, 4.3, .5), (-.4, 4.1, .3), (0, 5.5, .6), (.9, 4.3, .5), (-2.2, 3.6, .9), (-1.0, 4.0, 1.4)]        # right, ahead, up; for the left side
REAR = [(0, -5, .7), (-.5, -4.1, .5), (.6, -4.6, .6), (-1.5, -4.2, 1.), (-2.2, -3.4, .9), (-.4, -4.2, 1.5)]
SIDE = [(-3.5, 0, .5), (-3.2, 1.2, 1.), (-3.2, -1.5, .6), (-2.5, -.5, 1.4), (-4, -.4, .3), (-2.8, .6, .8)]
# (line, its number, when it is looked at): what else shines then. In front the day lines flash with the indicator.
SHINES = {"day": ("drlight", "headlight", "taillight"), "turn": ("drlight", "headlight", "taillight", "indicator"), "brake": ("drlight", "headlight", "taillight", "brakelight")}


def scene(folder):
    found = furai_lamps.surfaces(folder); lamps = furai_lamps.lamps(found); own = {}
    for lamp, (_, parts) in lamps.items():
        for k, (lens, line) in enumerate(parts):
            if lens is not None and np.ndim(lens) == 3:
                for t in np.asarray(lens).reshape(-1, 9).round(5):
                    own[tuple(t)] = f"{lamp}/{k}"
    lines = [(f"{lamp}/{k}", line) for lamp, (_, parts) in lamps.items() for k, (lens, line) in enumerate(parts) if lens is not None and np.ndim(lens) == 3]
    tris, who = [], []
    for (node, material), pieces in found.items():
        if node.startswith(("wheel", "hub", "seat")) or "glass" in material:
            continue
        for t in pieces:
            names = [f"{node} {material}"]*len(t)
            if material.startswith(UNLIT):           # the shape a line has when it is off lies in the same place: it counts as that line
                far = np.array([np.linalg.norm(t.mean(1)[:, None]-line[None], axis=2).min(1) for _, line in lines]); k = far.argmin(0)
                names = [lines[k[i]][0] if far[k[i], i] < .015 else names[i] for i in range(len(t))]
            tris.append(t); who += [own.get(tuple(r), n) for r, n in zip(t.reshape(-1, 9).round(5), names)]
    return lamps, np.concatenate(tris), np.array(who)


def samples(lens):
    """points on the outside of a line: its middle line, about 1 mm apart, and its triangles"""
    line = furai_lamps.evenly(lens, .004); fine = np.concatenate([a+np.linspace(0, 1, 4, endpoint=False)[:, None]*(b-a) for a, b in zip(line[:-1], line[1:])])
    a, b, c = (lens[:, k] for k in range(3)); n = np.cross(b-a, c-a); n /= np.linalg.norm(n, axis=1)[:, None]+1e-12
    return fine, a, b, c, n


def onto(eye, points, a, b, c):
    """per point the place where the look from the eye through it meets the line itself first; None where the line turns away"""
    out = np.full(len(points), np.nan); d = points-eye; far = np.linalg.norm(d, axis=1); d /= far[:, None]; e1, e2 = b-a, c-a
    for i in range(len(points)):
        t, _ = hits(eye, d[i], a, e1, e2); t = t[(t > far[i]-.03) & (t < far[i]+.03)]; out[i] = t.min() if len(t) else np.nan
    return d, out


def hits(eye, d, a, e1, e2):
    h = np.cross(d, e2); det = (e1*h).sum(1); ok = np.flatnonzero(abs(det) > 1e-14); s = eye-a[ok]; q = np.cross(s, e1[ok])
    u, v, t = (s*h[ok]).sum(1)/det[ok], (q@d)/det[ok], (e2[ok]*q).sum(1)/det[ok]; hit = (u >= 0) & (v >= 0) & (u+v <= 1) & (t > .05); return t[hit], ok[hit]


def look(lens, me, when, eyes, tris, who):
    """[(eye, kind, cm, by what, middle of the stretch)]"""
    fine, a, b, c, _ = samples(lens); mid = fine.mean(0); reach = np.linalg.norm(fine-mid, axis=1).max()+.35
    keep = (np.linalg.norm(tris.mean(1)-mid, axis=1) < reach) & (who != me); T, W = tris[keep], who[keep]; A, E1, E2 = T[:, 0], T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]; centre = T.mean(1); size = np.linalg.norm(T-centre[:, None], axis=2).max(1)
    step = np.linalg.norm(np.diff(fine, axis=0), axis=1).mean()*100; out = []
    for eye in eyes:
        eye = np.array(eye, float); d, at = onto(eye, fine, a, b, c); by = np.full(len(fine), "", object)
        for i in np.flatnonzero(np.isfinite(at)):
            near = np.flatnonzero(np.linalg.norm(np.cross(centre-eye, d[i]), axis=1) < size); t, k = hits(eye, d[i], A[near], E1[near], E2[near]); ok = t < at[i]-.0004
            if ok.any():
                by[i] = W[near[k[ok][t[ok].argmin()]]]
        clear = np.flatnonzero(np.isfinite(at) & (by == "")); start = 0
        for i in range(1, len(by)+1):
            if i == len(by) or by[i] != by[start]:
                if by[start] and clear.size and clear[0] < start and clear[-1] >= i:
                    lit = by[start].startswith(SHINES[when]); out.append((tuple(eye.tolist()), "lit" if lit else "dark", (i-start)*step, by[start], fine[(i+start)//2].round(2).tolist()))
                start = i
    return out


def one(job):
    """the report of one line; runs in a process of its own"""
    lamp, k, every = job; lens = np.asarray(LAMPS[lamp][1][k][0]); m = LAMPS[lamp][1][k][1].mean(0); eyes = SIDE if "m1" in lamp else FRONT if m[1] > 0 else REAR
    eyes = [(float(x*(-1 if m[0] > 0 else 1)), float(y), float(z)) for x, y, z in eyes]; when = "turn" if "indicator" in lamp else "brake" if "brake" in lamp else "day"
    found = look(lens, f"{lamp}/{k}", when, eyes, TRIS, WHO); total = lambda e, s: sum(x[2] for x in found if x[0] == e and x[1] == s)
    dark, lit = ([total(e, s) for e in eyes] for s in ("dark", "lit"))
    text = [" ".join([f"{'FAIL' if max(dark) > LIMIT else 'ok  '} {lamp+'/'+str(k):18} dark cm", *(f"{x:4.1f}" for x in dark), "| lit", *(f"{x:4.1f}" for x in lit)])]
    text += [f"       from {e}: {s} {cm:.1f} cm at {at} by {by}" for e, s, cm, by, at in found if every and cm > .15]
    return max(dark), "\n".join(text)


def main(folder, every=False, only=""):
    global LAMPS, TRIS, WHO
    LAMPS, TRIS, WHO = scene(folder); jobs = [(lamp, k, every) for lamp, (kind, parts) in LAMPS.items() if kind == furai_lamps.STRIP and only in lamp for k, (lens, _) in enumerate(parts) if len(lens) >= 9]
    with multiprocessing.get_context("fork").Pool(12) as pool:
        out = pool.map(one, jobs, 1)
    print("\n".join(t for _, t in out)); return int(max(d for d, _ in out) > LIMIT)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--all"]
    if not args:
        raise SystemExit(__doc__)
    raise SystemExit(main(Path(args[0]).resolve(), "--all" in sys.argv, *args[1:2]))
