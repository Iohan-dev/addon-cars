"""Puts the glow points of a donor's lamps onto the lenses of a new body. Prints options for setfield.py, one per line; changes nothing.
  lamppoints.py CAR MODEL_hi.zft DONOR LAMP[=[-]LENSJOINT][:COUNT]...
LAMP: a lamp of the donor's catalogue (stations.py -v DONOR). LENSJOINT: the joint whose glowing surface in MODEL takes the points, if not LAMP;
with "-" its mirror image (for a lens on the other side that hangs on another joint).
COUNT: use only so many points, over the whole lens, and make the lamp one of bulbs (flag 0): the way to light a tail lens of another shape (E027).
The points of one lamp are spread over the outer half of the lens, as far from each other as possible, and keep their address u.
setfield.py reads the options from a file: setfield.py SET NEWSET @FILE"""
import sys

import numpy as np

import stations
from meta import joaat


def spread(xyz, count, whole=False):
    """count vertices of the outer half (or the whole lens), each the farthest from those already taken"""
    ahead = xyz[:, 1]*np.sign(xyz[:, 1].mean())
    if not whole:
        xyz, ahead = xyz[ahead >= np.median(ahead)], ahead[ahead >= np.median(ahead)]
    at, far = [int(ahead.argmax())], np.full(len(xyz), 9.)
    while len(at) < count:
        far = np.minimum(far, np.linalg.norm(xyz-xyz[at[-1]], axis=1))
        at.append(int(far.argmax()))
    return xyz[at]



def along(triangles, count):
    """count points on the middle line of a long thin piece, from one end to the other, however it bends. triangles: their corners, n x 3 x 3"""
    corners, ids = np.unique(triangles.reshape(-1, 3).round(4), axis=0, return_inverse=True); ids = ids.reshape(-1, 3)
    edges = np.unique(np.sort(np.concatenate([ids[:, [0, 1]], ids[:, [1, 2]], ids[:, [2, 0]]]), axis=1), axis=0)
    long = np.linalg.norm(corners[edges[:, 0]]-corners[edges[:, 1]], axis=1)

    def reach(start):
        """way over the edges from the corner or corners start to every corner"""
        d = np.full(len(corners), np.inf); d[start] = 0
        while True:
            new = d.copy()
            for x, y in ((0, 1), (1, 0)):
                np.minimum.at(new, edges[:, x], d[edges[:, y]]+long)
            if (new >= d-1e-9).all():
                return d
            d = new
    def side(tip, far):
        """the whole short side that the corner tip belongs to: from the corner alone the line would bend towards it"""
        near = np.linalg.norm(at-corners[tip], axis=1); close, inner = at[near < wide], at[(near > wide) & (near < 2*wide)]
        if not len(close) or not len(inner):
            return tip
        ahead = inner.mean(0)-close.mean(0); ahead /= np.linalg.norm(ahead); by = (np.linalg.norm(corners-corners[tip], axis=1) < 1.6*wide) & np.isfinite(far)
        depth = (corners-corners[tip])@ahead; return np.flatnonzero(by & (depth < depth[by].min()+.35*wide))
    farthest = lambda d: int(np.where(np.isfinite(d), d, -1).argmax())
    tip = farthest(reach(int(corners[:, 0].argmin()))); far = reach(tip); end = farthest(far)
    ids = ids[np.isfinite(far[ids]).all(1)]; a, b, c = (corners[ids[:, k]] for k in range(3)); area = np.linalg.norm(np.cross(b-a, c-a), axis=1); rng = np.random.default_rng(1)
    pick = rng.choice(len(area), 20000, p=area/area.sum()); s, t = np.sqrt(rng.random((20000, 1))), rng.random((20000, 1))
    w = np.c_[1-s, s*(1-t), s*t]; at = (corners[ids[pick]]*w[:, :, None]).sum(1); wide = area.sum()/2/far[end]
    # The share of the way between both ends, not the way itself: in a bend the inner edge is shorter.
    start, stop = reach(side(tip, far)), reach(side(end, far)); share = start/np.where(np.isfinite(start+stop), start+stop, 1)
    d = (share[ids[pick]]*w).sum(1); place = np.minimum((d/d.max()*count).astype(int), count-1)
    return np.array([at[place == k].mean(0) for k in range(count) if (place == k).any()])


def evenly(triangles, step=.010):
    """points on the middle line of a long thin piece, one every step metres. Stock strips have one every 10 mm; from about 25 mm on the gaps show as dark spots (E068)"""
    line = along(triangles, 60); return along(triangles, max(2, round(np.linalg.norm(np.diff(line, axis=0), axis=1).sum()*60/59/step)))


def addressed(triangles, line, first, count):
    """[x, y, z, u] of every corner of a lens: u is its place on the lamp's row of count points, of which line are those from first on"""
    corners = np.unique(triangles.reshape(-1, 3), axis=0); a, step = line[:-1], np.diff(line, axis=0); at = np.zeros(len(corners)); best = np.full(len(corners), 9.)
    for k in range(len(step)):
        t = np.clip((corners-a[k])@step[k]/max(step[k]@step[k], 1e-12), 0, 1); d = np.linalg.norm(corners-a[k]-t[:, None]*step[k], axis=1)
        at, best = np.where(d < best, k+t, at), np.minimum(best, d)
    return np.c_[corners, (first+at+.5)/count].tolist()


def middle(triangles):
    """the point of a lens nearest its middle"""
    a, b, c = (triangles[:, k] for k in range(3)); area = np.linalg.norm(np.cross(b-a, c-a), axis=1); at = triangles.mean(1); centre = (at*area[:, None]).sum(0)/area.sum()
    near = np.concatenate([at, triangles.reshape(-1, 3)]); return near[[np.linalg.norm(near-centre, axis=1).argmin()]]


def halves(triangles):
    """a headlamp lens cut across its length where both halves have the same area: [(corners, one point in the middle)] for its front and its rear half.
    High and low beam take one each, as on stock cars: a beam without a surface of its own shows as bare white dots (E068)"""
    a, b, c = (triangles[:, k] for k in range(3)); area = np.linalg.norm(np.cross(b-a, c-a), axis=1); corners = np.unique(triangles.reshape(-1, 3), axis=0)
    _, _, axes = np.linalg.svd(corners-corners.mean(0), full_matrices=False); way = axes[0]*np.sign(axes[0][1])                 # towards the car's front
    at = triangles.mean(1)@way; order = at.argsort(); cut = at[order][np.searchsorted(area[order].cumsum(), area.sum()/2)]
    front = corners@way > cut; near = lambda p: p[[np.linalg.norm(p-(p.min(0)+p.max(0))/2, axis=1).argmin()]]
    return [(p, near(p)) for p in (corners[front], corners[~front])]


def is_long(triangles):
    """a lens at least 25 cm long and four times as long as wide is lit as a strip, not as bulbs"""
    line = along(triangles, 20); length = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()*20/19
    a, b, c = (triangles[:, k] for k in range(3)); area = np.linalg.norm(np.cross(b-a, c-a), axis=1).sum()/2
    return length > .25 and length > 4*area/length

if __name__ == "__main__":
    if len(sys.argv) < 5:
        raise SystemExit(__doc__)
    car, model, donor, *lamps = sys.argv[1:]
    points, table = stations.catalogue(donor)
    lens = stations.lenses(model)
    for lamp in lamps:
        lamp, _, want = lamp.partition(":")
        lamp, _, joint = lamp.partition("=")
        first, count, _ = table[joaat(lamp)]
        xyz = np.concatenate([part[0] for part in lens[joint.lstrip("-") or lamp]])
        if joint[:1] == "-":
            xyz = xyz*[-1, 1, 1]
        if want:
            if not 0 < int(want) <= count:
                raise SystemExit(f"{lamp} has {count} points of its own in the table")
            count = int(want)
            print(f"{car}:lamp.{lamp}={first},{count},0")
        for i, p in enumerate(spread(xyz, count, bool(want))):
            print(f"{car}:object.coronaPositions[{first+i}]=({p[0]:.3f},{p[1]:.3f},{p[2]:.3f},{points[first+i, 3]:.6g})")
