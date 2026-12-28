"""Lets the game's windscreen stickers and sunstrips show on a car of ours (E089, WOR-007): glassmarks.py SET CAR...   changes the set in place
A stock windscreen says at each corner which window it belongs to (first byte of channel 24: 93 left half, 94 right half, rear window 97 and 98) and where it lies on two pictures:
its other three bytes are 255 (the second one is darker towards the upper edge). Channel 30 is the livery's view from above, channel 31 a picture of the glass alone (middle at 0.25 or, behind, 0.75; upper edge at 0.01; one scale for both directions, as large as fits).
Vehicle Forge writes 0, 0, 0, 60 and no place, so the workshop sells the stickers and nothing shows; with number and place alone only the glass's shine changes (ks4), with 255 they show (ks6). Run it on a finished set; twice does no harm. --check CAR|FILE.zft... only reads."""
import hashlib, json, sys
from pathlib import Path

import numpy as np

import panes, stations
from anatomy import joints
from bytemap import Map
from checkcar import sections
from liverymap import LIVERY
from locations import DONORS

NUMBER = {"windscreen": (93, 94), "windscreen_r": (97, 98)}


def corners(v, g):
    """(joint, places of its corners in the file's graphics half per channel, corners in car space) of every windscreen surface, all detail levels"""
    from position_buffer import decode_positions
    names = [n for n, _ in joints(Map("", v, g))]
    for _, kind, n, ch, buffer in stations.surfaces(v, g):
        if kind == panes.GLASS and all(c in ch for c in (24, 30, 31)) and ch[30][1] == ch[31][1] == 4:
            j = stations.joint_of(g, n, ch); xyz = decode_positions(g, *buffer, n)
            for k in np.unique(j):
                if names[k] in NUMBER:
                    s = np.where(j == k)[0]; yield names[k], {c: ch[c][0]+4*s for c in (24, 30, 31)}, xyz[s]


def frame(x):
    """direction down the glass, where it starts, and the scale of its picture"""
    top, low = x[x[:, 2].argmax()], x[x[:, 2].argmin()]; d = (low-top)*[0, 1, 1]; d /= max(np.linalg.norm(d), 1e-6); down = x@d
    return d, down.min(), min(.495/max(2*abs(x[:, 0]).max(), .1), .233/max(np.ptp(down), .1))


def places(x, rear, d, zero, scale):
    X = np.c_[x, np.ones(len(x))]
    return {30: X@np.array(LIVERY["top"]).T, 31: np.c_[.75+scale*x[:, 0] if rear else .25-scale*x[:, 0], .01+scale*(x@d-zero)]}


def mark(path, frames):
    """new bytes of one model file, and the number of corners"""
    _, v, g = sections(path); raw = bytearray(path.read_bytes()); start = 16+len(v); n = 0
    for joint, at, x in corners(v, g):
        rear = joint == "windscreen_r"; frames.setdefault(joint, frame(x))      # from the near file, so all distances agree
        for c, uv in places(x, rear, *frames[joint]).items():
            for i, row in zip(at[c], np.rint(np.clip(uv, 0, 1)*8192).astype("<i2")):
                raw[start+i:start+i+4] = row.tobytes()
        for i, right in zip(at[24], x[:, 0] >= 0):
            raw[start+i:start+i+4] = bytes((NUMBER[joint][int(right)], 255, 255, 255))
        n += len(x)
    return raw, n


def marked(v, g):
    """(corners of windscreens with number and place, all of them)"""
    good = n = 0
    for joint, at, _ in corners(v, g):
        for a, b in zip(at[24], at[31]):
            n += 1; good += g[a] in NUMBER[joint] and g[a+2] == g[a+3] == 255 and g[b:b+4] not in (b"\0\0\0\0", b"\0\0\0\x20")
    return good, n


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        raise SystemExit(__doc__)
    if a[0] == "--check":
        for f in a[1:]:
            f = Path(f) if f.endswith(".zft") else DONORS/f"{f}_hi.zft"; print(f"{f.stem}: {'%d of %d' % marked(*sections(f)[1:])} corners of the windscreens carry number and place")
        raise SystemExit
    root = Path(a[0]); index = json.loads((root/"index.json").read_text())
    for car in a[1:]:
        frames = {}
        for suffix in "_hi", "_mid", "":
            p = root/"sdk_addons"/f"{car}{suffix}.zft"; raw, n = mark(p, frames)
            p.unlink(); p.write_bytes(raw); index["stagedFiles"][f"sdk_addons/{p.name}"] = hashlib.sha256(raw).hexdigest()   # a new file: sets may share theirs by hard links
            print(f"{p.stem}: {n} corners of {', '.join(frames) or 'no windscreen'}")
    p = root/"index.json"; text = json.dumps(index, indent=2)+"\n"; p.unlink(); p.write_text(text)
