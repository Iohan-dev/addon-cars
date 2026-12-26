"""How evenly a car's light strips glow in the close pictures of a test run (E068).
  evenness.py RUN VIEW CAR SET|stock [LAMP...]     RUN: folder below build/lab/runs. VIEW: extra-stripnear, extra2-lampnear ...
SET: the startup set of a car of ours. Follows every strip by projecting the lamp's own points with the view's camera, shifted by the few pixels the
car stands off its place, and gives per lamp: pixels and centimetres seen, mean brightness (0-255) and the variation over less than 12 cm as a share of it.
--shift X,Y takes the pixels found in a run at night (by day the search finds other bright things). --show FILE writes the picture with the lines followed."""
import re, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

PORT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(p) for p in (PORT.parent/"vehicle-research/tools", PORT.parents[1]/"tools") if p.is_dir()]
import stations
from meta import joaat

NAMES = {joaat(n): n for k in ("drlight", "taillight", "brakelight", "indicator", "reversinglight", "headlight") for e in ("l", "r", "lf", "rf", "lr", "rr", "lm", "rm", "lm1", "rm1", "m") for n in [f"{k}_{e}"]}
VIEWS = (PORT.parent/"phoenix77gt/drive/views.rs").read_text()

HUD = (0, 500, 230, 720), (0, 180, 290, 270), (960, 630, 1280, 720)    # map, messages, notices of the game


def camera(view):
    """eye, target (ahead, left, up of the car's origin) and height of the picture in degrees, from the test mod's own table"""
    fov = float(re.search(rf'\("{view}", Effect::\w+, ([\d.]+)\)', VIEWS)[1])
    row = re.search(rf'"{view}"[^=\n]*=> \(\[([^\]]*)\], \[([^\]]*)\]\)', VIEWS)
    return *(np.array([float(x) for x in g.split(",")]) for g in row.groups()), fov


def project(points, view, size):
    """pixels of points given as right, ahead, up"""
    eye, to, fov = camera(view); p = np.c_[points[:, 1], -points[:, 0], points[:, 2]]; unit = lambda v: v/np.linalg.norm(v)
    ahead = unit(to-eye); right = unit(np.cross(ahead, [0, 0, 1.])); up = np.cross(right, ahead); d = p-eye; z = d@ahead; f = size[1]/2/np.tan(np.radians(fov/2))
    return np.c_[size[0]/2+f*(d@right)/z, size[1]/2-f*(d@up)/z]


def strips(car, where):
    points, table = stations.catalogue(car) if where == "stock" else stations.points(where, car)
    for h, (first, count, flag) in table.items():
        if flag and count > 5:
            xyz = points[first:first+count, :3]; cut = np.flatnonzero(np.linalg.norm(np.diff(xyz, axis=0), axis=1) > .2)+1
            for k, part in enumerate(np.split(xyz, cut)):
                if len(part) > 5:
                    yield NAMES.get(h, "%08x" % h)+(f"/{k+1}" if len(cut) else ""), part


def fine(xyz, step=.002):
    way = np.r_[0, np.linalg.norm(np.diff(xyz, axis=0), axis=1).cumsum()]; at = np.arange(0, way[-1], step)
    return np.c_[[np.interp(at, way, xyz[:, k]) for k in range(3)]].T, step


def profile(light, xy, half=7):
    """brightness of the band of pixels across the line, at every place of it: the brightest pixel alone is white everywhere at night"""
    t = np.gradient(xy, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; n = np.c_[-t[:, 1], t[:, 0]]; h, w = light.shape; total = np.zeros(len(xy))
    for k in range(-half, half+1):
        x, y = (xy+k*n).round().astype(int).T; ok = (x >= 0) & (x < w) & (y >= 0) & (y < h); v = np.zeros(len(xy)); v[ok] = light[y[ok], x[ok]]; total += v
    return total/(2*half+1)


def main(run, view, car, where, *lamps, show=None, shift=None):
    image = Image.open(PORT/f"build/lab/runs/{run}/views/{view}.png").convert("RGB"); light = np.asarray(image).astype(float).max(2); draw = ImageDraw.Draw(image)
    lines = [(n, *fine(p)) for n, p in strips(car, where) if not lamps or n.split("/")[0] in lamps]; best = None
    pix = [project(p, view.split("-")[1], image.size) for _, p, _ in lines]; every = np.concatenate(pix)[::5]
    for dx in range(-90, 91, 3) if shift is None else shift[:1]:
        for dy in range(-90, 91, 3) if shift is None else shift[1:]:
            x, y = (every+[dx, dy]).round().astype(int).T; ok = (x >= 0) & (x < light.shape[1]) & (y >= 0) & (y < light.shape[0])
            score = light[y[ok], x[ok]].mean() if ok.sum() > min(100, len(every)/2) else 0
            if best is None or score > best[0]:
                best = score, dx, dy
    score, dx, dy = best; print(f"{run} {view}: car stands {dx}, {dy} pixels off its place, mean brightness on the lines {score:.0f}")
    for (name, p, step), xy in zip(lines, pix):
        xy = xy+[dx, dy]; seen = ((xy > 6) & (xy < np.array(image.size)-6)).all(1)
        for x0, y0, x1, y1 in HUD:
            seen &= ~((xy >= [x0, y0]) & (xy < [x1, y1])).all(1)
        draw.line([tuple(q) for q in xy], fill=(255, 0, 0))
        if seen.sum()*step < .15:
            continue
        v = profile(light, xy)[seen]; n = round(.12/step); smooth = np.convolve(np.pad(v, n//2, "edge"), np.ones(n+1-n % 2)/(n+1-n % 2), "valid")[:len(v)]; lit = v.mean()
        if lit < 40:
            print(f"  {name}: {seen.sum()*step*100:.0f} cm in the picture, dark or hidden ({lit:.0f})"); continue
        print(f"  {name}: {seen.sum()*step*100:.0f} cm, brightness {lit:.0f}, lowest tenth {np.quantile(v, .1):.0f}, variation {100*(v-smooth).std()/lit:.1f} %")
    if show:
        image.save(show)


if __name__ == "__main__":
    a = sys.argv[1:]; opt = {}
    for key in ("--show", "--shift"):
        if key in a:
            i = a.index(key); opt[key[2:]] = a[i+1]; del a[i:i+2]
    if len(a) < 4:
        raise SystemExit(__doc__)
    if "shift" in opt:
        opt["shift"] = [int(x) for x in opt["shift"].split(",")]
    main(*a, **opt)
