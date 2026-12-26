"""Closes the Furai's lines of light where they cross (E068, E073). Called by furai_fit.py; checked by tools/lab/crossings.py.
Each line runs along the edge of a carbon blade, and the lines weave through each other like the blades. Where two cross, the upper one's
blade covers the lower line for 2 to 6 cm, and an upper line that is off covers it too. So, from every place somebody looks from:
 - the lowest nose line comes out in front of the turn signal, which used to pass 6 mm before it (LIFT);
 - the upper line's blade is drawn in behind its own line where the crossing is seen, and widens again on both sides;
 - an upper line that can be off while the lower one shines is narrowed there as well (PINCH).
Nothing is cut away, so no hole can show. Lengths in metres of the source model: right, up, back."""
import sys
from pathlib import Path
import numpy as np
from vehicle_lighting import array, islands

sys.path += [str(p) for up in Path(__file__).resolve().parents for p in (up/"vehicle-research/tools", up/"tools") if (p/"lamppoints.py").is_file()][:1]
from lamppoints import evenly

LIFT, LIP, BEHIND, PINCH = .026, .001, .006, .22        # metres: how far the lowest line comes out; what stays of a blade beside its line, this far behind it; share of a line's width
EDGE, RAMP = .02, .05                   # narrow this far beyond the crossings seen, then widen over RAMP
# Where people look from: the places of crossings.py on the left side, as right, up, back
place = lambda x, ahead, up: np.array([x, up-.258, .1285-ahead])/.973
FRONT = [place(*p) for p in ((-1.2, 4.3, .5), (-.4, 4.1, .3), (0, 5.5, .6), (.9, 4.3, .5), (-2.2, 3.6, .9), (-1.0, 4.0, 1.4))]
REAR = [place(*p) for p in ((0, -5, .7), (-.5, -4.1, .5), (.6, -4.6, .6), (-1.5, -4.2, 1.), (-2.2, -3.4, .9), (-.4, -4.2, 1.5))]
GLOWS = {"upper": {"day", "turn"}, "low": {"day", "turn"}, "middle": {"turn"}, "bar": {"day", "turn", "brake"}, "inner": {"day", "turn", "brake"}, "turn": {"turn"}, "stop": {"brake"}}


class Strand:
    """one line on one side: its middle, and its pieces as (mesh, corners), first the glowing ones, then the carbon"""
    def __init__(self, name, line):
        self.name, self.line, self.light, self.blade = name, line, [], []
        self.way = np.r_[0, np.linalg.norm(np.diff(line, axis=0), axis=1).cumsum()]

    def nearest(self, points):
        """for each point the nearest place of the line and the way there"""
        a, d = self.line[:-1], np.diff(self.line, axis=0); best = np.full(len(points), 9.); at = np.zeros((len(points), 3)); way = np.zeros(len(points))
        for k in range(len(a)):
            t = np.clip((points-a[k])@d[k]/(d[k]@d[k]), 0, 1); q = a[k]+t[:, None]*d[k]; r = np.linalg.norm(points-q, axis=1); m = r < best
            best[m], at[m], way[m] = r[m], q[m], self.way[k]+t[m]*(self.way[k+1]-self.way[k])
        return best, at, way


def seen(a, b, eye):
    """[(way on a, way on b, a lies nearer)] of every place where two lines cross as seen from the eye"""
    axis = (a.line.mean(0)+b.line.mean(0))/2-eye; axis /= np.linalg.norm(axis); right = np.cross(axis, [0, 1, 0]); right /= np.linalg.norm(right); up = np.cross(right, axis)
    flat = lambda p: np.c_[(p-eye)@right, (p-eye)@up]/((p-eye)@axis)[:, None]
    p, q = flat(a.line), flat(b.line); r, s = np.diff(p, axis=0)[:, None], np.diff(q, axis=0)[None]; w = q[None, :-1]-p[:-1, None]
    turn = lambda x, y: x[..., 0]*y[..., 1]-x[..., 1]*y[..., 0]; det = turn(r, s); det = np.where(abs(det) < 1e-15, np.nan, det); t, u = turn(w, s)/det, turn(w, r)/det
    out = []
    for i, j in np.argwhere((t >= 0) & (t < 1) & (u >= 0) & (u < 1)):
        x, y = a.line[i]+t[i, j]*(a.line[i+1]-a.line[i]), b.line[j]+u[i, j]*(b.line[j+1]-b.line[j])
        out.append((a.way[i]+t[i, j]*(a.way[i+1]-a.way[i]), b.way[j]+u[i, j]*(b.way[j+1]-b.way[j]), np.linalg.norm(x-eye) < np.linalg.norm(y-eye)))
    return out


def covered(faces, line, eye):
    """(points on the faces, points of the line behind them) where they hide a stretch of the line that shows again on both sides"""
    ray = line-eye; a, e1, e2 = faces[:, 0], faces[:, 1]-faces[:, 0], faces[:, 2]-faces[:, 0]
    h = np.cross(ray[:, None], e2[None]); det = (e1*h).sum(2); det = np.where(abs(det) < 1e-15, np.nan, det); s = eye-a; q = np.cross(s, e1)
    u, v, t = (s*h).sum(2)/det, ray@q.T/det, (e2*q).sum(1)/det; t = np.where((u >= 0) & (v >= 0) & (u+v <= 1) & (t > .05) & (t < .999), t, np.inf).min(1)
    hit = np.isfinite(t); clear = np.flatnonzero(~hit); hit &= (np.arange(len(t)) > clear.min(initial=9**9)) & (np.arange(len(t)) < clear.max(initial=-1))
    return eye+t[hit, None]*ray[hit], line[hit]


def bump(way, first, last, ramp=RAMP):
    """1 between first and last, smoothly 0 within the ramp outside"""
    t = np.clip(1-np.maximum(np.maximum(first-way, way-last), 0)/ramp, 0, 1); return t*t*(3-2*t)


def close(doc, rest, world):
    """furai_fit's step: moves corners of the lines and blades, returns the binary chunk"""
    blob = bytearray(rest[8:]); matrices = world(doc); new, mesh, where = {}, {}, {}
    def load(name, texture):
        i = next(i for i, n in enumerate(doc["nodes"]) if n.get("name") == name)
        for k, prim in enumerate(doc["meshes"][doc["nodes"][i]["mesh"]]["primitives"]):
            if doc["materials"][prim["material"]]["name"].split(" ")[1:2] == [texture]:
                key = (name, k); m = matrices[i]; mesh[key] = prim, m
                new[key] = array(doc, blob, prim["attributes"]["POSITION"]).reshape(-1, 3)@m[:3, :3].T+m[:3, 3]; faces = array(doc, blob, prim["indices"]).reshape(-1, 3)
                for ids in islands(faces.reshape(-1)).values():
                    ids = np.array(sorted(ids)); yield key, ids, faces[np.isin(faces[:, 0], ids)]
    lens = lambda faces, key, sign: (lambda t: t[t.mean(1)[:, 0]*sign > 0])(new[key][faces])
    white = [x for x in load("bodyshell", "dy_h_lg_on") if new[x[0]][x[1]][:, 2].max() < 0 and len(x[2]) > 9]
    dark = {"nose": list(load("bodyshell", "dy_h_lg")), "l": list(load("taillight_l", "dy_lg_r")), "r": list(load("taillight_r", "dy_lg_r"))}
    red = {l: sorted(load(f"taillight_{l}", "dy_lg_r_on"), key=lambda x: len(x[2]))[1:] for l in "lr"}      # without the scrap: brake line, inner bar, turn signal, outer bar
    carbon = [x for x in load("bodyshell", "dy_cb")]
    white.sort(key=lambda x: new[x[0]][x[1]][:, 1].max()); report = []
    for sign, l in ((-1, "l"), (1, "r")):
        flip = np.array([-sign, 1, 1])
        for pieces, names, eyes, copies in ((white, ("low", "middle", "upper"), FRONT, dark["nose"]), (red[l], ("stop", "inner", "turn", "bar"), REAR, dark[l])):
            loose = []; strands = [Strand(name, evenly(lens(x[2], x[0], sign))) for x, name in zip(pieces, names)]
            for s, x in zip(strands, pieces):
                s.light.append(x)
            for group, kind in ((copies, "light"), (carbon, "blade")):
                for key, ids, faces in group:
                    points = new[key][ids]; ours = points[:, 0]*sign > (-.001 if kind == "light" else .02)
                    if ours.mean() < (.4 if kind == "light" else .95):
                        continue
                    # a piece belongs to the line it runs along: more than half of the line lies within 25 mm of its corners
                    share = [((d := np.linalg.norm(s.line[::3, None]-points[None], axis=2).min(1)) < .025).mean()-np.median(d) for s in strands]
                    if max(share) > .5:
                        getattr(strands[int(np.argmax(share))], kind).append((key, ids, faces))
                    elif kind == "blade":
                        loose.append((key, ids, faces))
            eyes = [e*flip for e in eyes]; away = np.concatenate([s.line for s in strands]).mean(0)-np.mean(eyes, 0); away /= np.linalg.norm(away)
            if names[0] == "low":
                low, middle, _ = strands; ways = [x for e in eyes for x, _, nearer in seen(low, middle, e) if not nearer]
                at = np.array([np.interp(np.mean(ways), low.way, low.line[:, k]) for k in range(3)]); out = np.array([.2*sign, .3, -.93])          # outwards, up, ahead: the way the nose looks there
                lift = lambda p: LIFT*np.clip((.13-np.linalg.norm(p-at, axis=1))/.07, 0, 1)[:, None]*out
                for key, ids, _ in low.light+low.blade:
                    p = new[key][ids]; ok = p[:, 0]*sign > 0; new[key][ids[ok]] = p[ok]+lift(low.nearest(p[ok])[1])
                low.line = low.line+lift(low.line)
            for a in strands:
                for b in strands:
                    if a is b:
                        continue
                    cross = [x for eye in eyes for x, _, nearer in seen(a, b, eye) if nearer]; faces = np.concatenate([new[key][f] for key, _, f in a.blade])
                    hide = [x for eye in eyes for x in a.nearest(covered(faces, b.line, eye)[0])[2]]; pinch = bool(GLOWS[b.name]-GLOWS[a.name])
                    for blade, ways in ((True, sorted(cross+hide)), (False, sorted(cross) if pinch else [])):
                        for part in np.split(np.array(ways), np.flatnonzero(np.diff(ways) > .12)+1) if ways else ():
                            first, last = part[0]-EDGE*(1 if blade else .4), part[-1]+EDGE*(1 if blade else .4); report.append(f"{a.name}_{l} over {b.name}: {'blade' if blade else 'line'} {(last-first)*100:.0f} cm")
                            for key, ids, *_ in a.blade if blade else a.light:
                                p = new[key][ids]; ok = p[:, 0]*sign > 0; p = p[ok]; far, q, way = a.nearest(p); w = bump(way, first, last, RAMP if blade else RAMP/2)[:, None]
                                new[key][ids[ok]] = p+w*(q+BEHIND*(.3 if pinch else 1)*away+(p-q)*np.minimum(1, LIP/(far+1e-9))[:, None]-p if blade else (q-p)*(1-PINCH))
            for key, ids, faces in loose:                       # caps between the blades: moved back behind a line they hide
                for b in strands:
                    front, back = (np.concatenate(x) for x in zip(*(covered(new[key][faces], b.line, eye) for eye in eyes)))
                    if len(front):
                        p = new[key][ids]; near = np.linalg.norm(p[:, None]-front[None], axis=2).min(1); deep = np.linalg.norm(back-front, axis=1).max()+.01
                        new[key][ids] = p+deep*np.clip(1.5-near/.05, 0, 1)[:, None]*away; report.append(f"cap_{l} over {b.name}: back {deep*1000:.0f} mm")
            if any(not s.blade for s in strands):
                raise ValueError(f"no carbon blade found for {[s.name for s in strands if not s.blade]}")
    for key, points in new.items():
        prim, m = mesh[key]; data = ((points-m[:3, 3])@np.linalg.inv(m[:3, :3]).T).astype("<f4"); blob += bytes(-len(blob) % 4)
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=data.nbytes, target=34962)); blob += data.tobytes()
        doc["accessors"].append(dict(bufferView=len(doc["bufferViews"])-1, componentType=5126, count=len(data), type="VEC3", min=data.min(0).tolist(), max=data.max(0).tolist()))
        prim["attributes"]["POSITION"] = len(doc["accessors"])-1
    blob += bytes(-len(blob) % 4); doc["buffers"][0]["byteLength"] = len(blob); print("light lines:", "; ".join(report))
    return len(blob).to_bytes(4, "little")+b"BIN\0"+bytes(blob)
