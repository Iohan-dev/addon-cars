"""What every byte of a stock vehicle fragment (.zft) is. Read-only.

  bytemap.py CAR[_hi|_mid]...       summary per kind of record, and how much is understood
  bytemap.py --rest CAR...          the ranges no record explains, largest first
  bytemap.py --list CAR...          every record in file order
  bytemap.py --all                  one line for each of the seven cars and three detail levels
  bytemap.py --types                the same for the six vehicles of other types
  bytemap.py --seam CAR...          where the game splits the file, and whether the records respect it
  bytemap.py --rebuild CAR...       takes the file apart, puts the pieces in a random order with new pointers, reads that
                                    file again, then puts them back and compares with the original

Starts at the root and follows every pointer by a stated layout; a range no pointer explains stays unexplained, and two
records that overlap stop the run. Status: known (what the fields mean is known), layout (the structure is known, not all
of its meaning), text, zero (padding of zero bytes), garbage (non-zero bytes between two records, left by the exporter).

Layouts: OpenRage 5f5c0d5 (MIT), Vehicle Forge's donor code, and our own reading; checked here on the seven cars."""
import bisect
import collections
import random
import re
import struct
import sys

import numpy as np

from car import CARS, TYPES, fragment

V, P = 0x50000000, 0x60000000
KNOWN, LAYOUT = "known", "layout"
TIERS = ("", "_mid", "_hi")


class Overlap(ValueError):
    pass


class Map:
    strict = True

    def __init__(self, name, v=None, p=None):
        if v is None:
            f = fragment(name)
            v, p = bytes(f.v), bytes(f.p)
        self.name, self.v, self.p = name, v, p
        self.claims = {}   # (section, start) -> (end, kind, status)
        self.words = set()  # places of the pointers followed
        self.walk()
        self.fill()

    # --- reading
    def u(self, fmt, at):
        return struct.unpack_from("<" + fmt, self.v, at)[0]

    def ptr(self, at):
        q = self.u("Q", at)
        if not q:
            return None
        if not V <= q < V+len(self.v):
            raise ValueError(f"{self.name}: no pointer at {at:#x}: {q:#x}")
        self.words.add(at)
        return q-V

    def take(self, at, size, kind, status=KNOWN, section="v"):
        """Claims a record. True if it is new, so that shared records are walked once."""
        if at is None or not size:
            return False
        old = self.claims.get((section, at))
        if old:
            if old != (at+size, kind, status):
                raise Overlap(f"{self.name}: {kind} at {at:#x} ({size:#x}) is already {old}")
            return False
        self.claims[section, at] = (at+size, kind, status)
        return True

    def count(self, at, n, size=8):
        """The number of elements that C++ stores before an array it allocated. Always there in stock files; two public motorcycles
        made with another converter leave it out and load, so strict = False passes over it."""
        if self.u("Q", at-size) != n or any(self.v[at-size+8:at]):
            if not self.strict:
                return
            raise ValueError(f"{self.name}: no element count before {at:#x}")
        self.take(at-size, size, "element count before an array")

    def text(self, at, kind="text"):
        if at is not None:
            self.take(at, self.v.index(b"\0", at)+1-at, kind, "text")

    def array(self, at, stride, kind, status=KNOWN, width="H"):
        """A slot {pointer, count, capacity}: claims count*stride bytes and gives (place, count)."""
        size = struct.calcsize(width)
        to, n, room = self.ptr(at), self.u(width, at+8), self.u(width, at+8+size)
        if n > room or (to is None) != (room == 0):
            raise ValueError(f"{self.name}: bad array slot for {kind} at {at:#x}: {n} of {room}")
        self.take(to, room*stride, kind, status)
        return to, n

    # --- the records
    def walk(self):
        self.take(0, 0x100, "root")
        blocks = self.ptr(8)  # the game writes the address of each loaded block into the zeros behind the two counts
        self.take(blocks, 0x10+8*(self.v[blocks+8]+self.v[blocks+9]), "page map")
        self.text(self.ptr(0xa8), "name of the file")
        self.drawable(self.ptr(0x18))
        self.physics()
        self.cage()
        self.glass()
        pose = self.ptr(0x90)  # only seen in the truck and the motorcycle: one 3x4 matrix per joint
        if self.take(pose, 0x20+48*(self.u("H", pose+16) if pose is not None else 0), "pose: a matrix for each joint", LAYOUT):
            if self.u("H", pose+16) != self.joints or self.u("H", pose+18) != self.joints:
                raise ValueError(f"{self.name}: pose with {self.u('H', pose+16)} matrices for {self.joints} joints")
        for slot in (0x40, 0x48, 0x50, 0x58, 0x70, 0x78, 0x98):
            if self.u("Q", slot):
                raise ValueError(f"{self.name}: root slot {slot:#x} is set, never seen before")

    def drawable(self, d):
        self.take(d, 0x110, "drawable")
        self.count(d, 1, 16)
        self.text(self.ptr(d+0xa8), "name of the drawable")
        self.text(self.ptr(d+0xe8), "the word skel")
        self.skeleton(self.ptr(d+0x18))
        self.materials(self.ptr(d+0x10))
        for level in range(4):
            self.level(self.ptr(d+0x50+8*level))
        limits = self.ptr(d+0x90)
        if self.take(limits, 0x40, "joint limits: head", LAYOUT):
            self.take(self.ptr(limits+0x30), 48*self.u("I", limits+0x28), "joint limits")
        self.parts(self.ptr(d+0xb0))

    def skeleton(self, s):
        self.take(s, 0x78, "skeleton: head")
        n, buckets = self.u("H", s+0x6c), self.u("I", s+0x18)
        self.joints = n
        bones = self.ptr(s+0x28)
        self.count(bones, n, 16)  # read when the car is unloaded; in stock files it follows the root
        self.take(bones, 0x50*n, "skeleton: joints")
        for i in range(n):
            self.text(self.ptr(bones+0x50*i+0x30), "joint name")
        self.take(self.ptr(s+0x20), 8*buckets, "skeleton: joint by name hash", LAYOUT)
        self.take(self.ptr(s+0x30), 0x40*n, "skeleton: inverse bind matrices")
        self.take(self.ptr(s+0x38), 0x40*n, "skeleton: local matrices")
        self.take(self.ptr(s+0x40), 2*n, "skeleton: parent of each joint")
        names = self.ptr(s+0x48)
        tree = self.u("H", names+2)
        order = struct.unpack_from(f"<{n}H", self.v, names+tree)
        if self.u("H", names) != n or sorted(order) != list(range(n)):
            raise ValueError(f"{self.name}: the name tree does not fit the joints")
        self.take(names, tree, "skeleton: search tree of the joint names")
        self.take(names+tree, 2*n, "skeleton: joints in the order of the name tree")
        lamps = self.ptr(s+0x50)
        if lamps is not None:  # only in _mid and _hi
            k = self.u("I", lamps+0x88)
            self.take(lamps-0x28, 0xe0, "lamp joints: head", LAYOUT)
            self.take(lamps+0xb8, 4*k, "lamp joints: joint")
            self.take(lamps+0xb8+4*k, 4*k, "lamp joints: a size", LAYOUT)
            self.ptr(lamps+0x58)

    def materials(self, g):
        self.take(g, 0x40, "shader group: head")  # +0x30: a second list, read until its zero entry; empty in all stock cars seen
        table, n = self.ptr(g+0x10), self.u("H", g+0x18)
        self.take(table, 8*n, "shader group: pointers")
        for i in range(n):
            self.material(self.ptr(table+8*i))

    def material(self, m):
        if not self.take(m, 0x40, "material: head"):
            return
        info, block = self.ptr(m+0x20), self.ptr(m+8)
        buffers, slots, count = self.v[info], self.v[info+1], self.v[info+4]
        self.take(info, 8+8*count, "material: parameter list")
        ends = [0]*buffers
        for k in range(count):
            w = self.u("I", info+12+8*k)
            if w & 3 == 3:
                b = w >> 2 & 63
                ends[b] = max(ends[b], (w >> 8 & 0x3fff)+4*(w >> 22))
        at = block+8*buffers
        if buffers+slots:
            for b, end in enumerate(ends):
                if self.ptr(block+8*b) != at:
                    raise ValueError(f"{self.name}: constant buffer out of place at {block:#x}")
                at += end+15 & ~15
            self.take(block, at-block, "material: values")
        if slots:
            table = self.ptr(m+0x10)
            self.take(table, 8*slots, "material: texture slots")
            for k in range(slots):
                self.texture(self.ptr(table+8*k))

    def texture(self, t):
        if t is None or not self.take(t, 0x50, "texture reference: head", LAYOUT):
            return
        entry = self.ptr(t+0x30)
        # stock mule_mid has the seam in the middle: the game does not read across it, but the halves are kept together otherwise
        halves = (entry-0x10, entry) if entry == seam(len(self.v)) else (entry-0x10,)
        if [self.take(a, 0x20//len(halves), "texture reference: {6, name hash, name, key}") for a in halves][0]:
            name = self.ptr(entry)
            if name != entry-0xb:  # an empty name points at a zero byte of the entry itself
                self.text(name, "texture name")

    def level(self, at):
        if at is None:
            return
        self.take(at, 0x10, "detail level: head")
        models, n = self.ptr(at), self.u("H", at+8)
        self.take(models, 8*n, "detail level: model pointers")
        for i in range(n):
            self.model(self.ptr(models+8*i))

    def model(self, m):
        self.take(m, 0x38, "model")
        n = self.u("H", m+0x36)
        table = self.ptr(m+8)
        self.take(table, 8*n, "model: geometry pointers")
        self.take(self.ptr(m+0x18), 32*(n+(n > 1)), "model: boxes")
        self.take(self.ptr(m+0x20), 2*n, "model: material of each geometry")
        self.take(self.ptr(m+0x28), 144*n, "model: joints each geometry uses")
        for i in range(n):
            self.geometry(self.ptr(table+8*i))

    def geometry(self, g):
        self.take(g, 0x50, "geometry")
        vb, holder = self.ptr(g+8), self.ptr(g+0x40)
        self.buffer(vb, "vertices")
        self.take(self.ptr(vb+0x40), 0x140, "geometry: vertex layout")
        self.take(holder, 0x10, "geometry: triangle groups")
        self.buffer(self.ptr(holder), "triangles")

    def buffer(self, b, what):
        size = 0x50 if what == "vertices" else 0x40
        if not self.take(b, size, f"buffer of {what}: head"):
            return
        self.take(self.ptr(b+0x28), 0x20, f"buffer of {what}: view", LAYOUT)
        at = self.u("Q", b+0x18)-P
        self.words.add(b+0x18)
        self.take(at, self.u("I", b+8)*self.u("H", b+0xc), what, KNOWN, "p")

    def parts(self, at):
        """Drawable +0xb0: level > models > geometries > turned boxes, as ranges {first, end}; four numbers per geometry."""
        if at is None:
            return
        self.take(at, 0x50, "mesh boxes: head")
        for o, stride, kind, status in ((0, 4, "four numbers of each geometry", LAYOUT), (0x10, 4, "models of each level", KNOWN), (0x20, 4, "geometries of each model", KNOWN),
                                        (0x30, 4, "boxes of each geometry", KNOWN), (0x40, 80, "turned box {min, max, axes}", KNOWN)):
            self.array(at+o, stride, "mesh boxes: " + kind, status)

    # --- collision
    def physics(self):
        groups, children, archetype = self.ptr(0x20), self.ptr(0x28), self.ptr(0x10)
        self.groups, self.children = self.u("H", 0x34), self.u("H", 0x36)
        if groups is None and children is None and archetype is None and not self.children:      # workshop lids for the front have no body for physics
            return
        self.take(groups, 0x70*self.groups, "parts (fragment groups)", LAYOUT)
        self.count(groups, self.groups)
        self.count(children, self.children, 16)
        self.take(children, 0x50*self.children, "collision children")
        for i in range(self.children):
            self.bound(self.ptr(children+0x50*i+0x30))
        self.take(archetype, 0xd0, "physics: mass and inertia")
        self.ptr(archetype+0x18)
        self.bound(self.ptr(archetype+0x20))
        shapes = self.ptr(0x38)
        if shapes is not None:
            self.take(shapes, 0x18, "shapes by joint: head")
            table, n = self.ptr(shapes), self.u("I", shapes+0x10)
            self.take(table, 0x40*n, "shapes by joint")
            for i in range(n):
                self.bound(self.ptr(table+0x40*i+0x20))

    SIZES = {0: ("sphere", 0x70), 1: ("capsule", 0x80), 2: ("tapered capsule", 0x90), 3: ("box", 0x70), 8: ("disc", 0x80),
             9: ("cylinder", 0x80), 13: ("hull of eight corners", 0x100), 14: ("cone", 0x90)}

    def bound(self, b):
        kind = self.v[b+0x10]
        if kind in self.SIZES:
            name, size = self.SIZES[kind]
            self.take(b, size, f"collision {name}")
        elif kind == 6:
            self.composite(b)
        elif kind == 4:
            self.mesh(b)
        else:
            raise ValueError(f"{self.name}: collision type {kind} at {b:#x}")

    def composite(self, b):
        self.take(b, 0xb0, "collision of the whole car: head")
        n = self.u("H", b+0x98)
        table = self.ptr(b+0x70)
        self.take(table, 8*n, "collision of the whole car: pointers")
        for i in range(n):
            self.bound(self.ptr(table+8*i))
        for o in (0x78, 0x80):
            self.take(self.ptr(b+o), 64*n, "collision of the whole car: matrices")
        self.take(self.ptr(b+0x88), 16*n, "collision of the whole car: what each part hits", LAYOUT)
        table = self.ptr(b+0x90)
        if self.take(table, 0x10, "collision child by shape hash: head {groups, count, table}"):
            self.take(self.ptr(table+8), 144*self.u("I", table), "collision child by shape hash: groups of 16")
        tree = self.ptr(b+0xa0)
        if self.take(tree, 0x70, "collision of the whole car: search tree head"):
            self.take(self.ptr(tree+0x50), 16*self.u("I", tree+0x5c), "collision of the whole car: search tree")

    def mesh(self, b):
        if not self.take(b, 0x130, "collision mesh: head"):
            return
        n, faces, materials = self.u("I", b+0xd0), self.u("I", b+0xd4), self.v[b+0x120]
        self.take(self.ptr(b+0xb0), 6*n, "collision mesh: vertices")
        self.take(self.ptr(b+0x78), 6*n, "collision mesh: shrunk vertices", LAYOUT)
        self.take(self.ptr(b+0x88), 16*faces, "collision mesh: triangles")
        self.take(self.ptr(b+0xf0), 8*materials, "collision mesh: surface materials")
        self.take(self.ptr(b+0x118), faces, "collision mesh: material of each triangle")
        counts, table = self.ptr(b+0xc0), self.ptr(b+0xc8)
        if counts is not None:
            self.take(counts, 32, "collision mesh: octant counts")
            self.take(table, 64, "collision mesh: octant pointers")
            for i in range(8):
                self.take(self.ptr(table+8*i), 4*self.u("I", counts+4*i), "collision mesh: octant vertices")
        three = self.ptr(b+0x108)
        if self.take(three, 48, "collision mesh: three lists, head", LAYOUT):
            self.lists(three, "collision mesh: three lists")
        pieces = self.ptr(b+0xf8)
        if self.take(pieces, 0x40, "collision pieces: head", LAYOUT):
            m = self.u("I", pieces)
            for o in (8, 0x18):
                self.take(self.ptr(pieces+o), 6*m, "collision pieces: 6-byte entries", LAYOUT)
            self.ptr(pieces+0x28)
            todo = [self.ptr(pieces+0x20)]
            while todo:
                node = todo.pop()
                if node is not None and self.take(node, 0xf0, "collision pieces: cut into two halves", LAYOUT):
                    todo += self.cut(node)

    def cut(self, node):
        """{parent cut, half of it this one divides, half A, half B, vertices the cut added}. Gives the cuts of its halves."""
        self.ptr(node), self.ptr(node+8)
        for c in (node+0x10, node+0x70):
            self.array(c+0x20, 4, "collision piece: vertices used", width="I")
            self.array(c+0x30, 16, "collision piece: triangles", width="I")
            self.array(c+0x40, 1, "collision piece: material of each triangle", width="I")
            three = self.ptr(c+0x58)
            if self.take(three, 48, "collision piece: three lists, head", LAYOUT):
                self.lists(three, "collision piece: three lists")
        self.array(node+0xd0, 8, "collision piece: vertices on cut edges", width="I")
        return [self.ptr(node+0x60), self.ptr(node+0xc0)]

    def lists(self, at, kind):
        for slot in (0, 0x10, 0x20):
            n, to = self.u("I", at+slot), self.ptr(at+slot+8)
            self.take(to, (4 if slot == 0x20 else 2)*n, kind, LAYOUT)

    # --- damage cage
    CAGE = ((0x20, 48, "place of each joint", KNOWN), (0x30, 22, "bodies", LAYOUT), (0x40, 12, "nodes", KNOWN),
            (0x50, 2, "body or group of each cell", LAYOUT), (0x60, 32, "cells", KNOWN),
            (0x70, 8, "place of nested nodes", KNOWN), (0x80, 12, "links at +0x80", LAYOUT),
            (0x90, 48, "collision shapes", LAYOUT), (0xa0, 8, "place of collision vertices, first", KNOWN),
            (0xb0, 8, "place of collision vertices, second", KNOWN), (0xc0, 2, "shape of each collision child", KNOWN),
            (0xd0, 32, "box of each cell", KNOWN), (0xe0, 112, "distance grid of each shape", LAYOUT),
            (0xf0, 360, "records at +0xf0", LAYOUT), (0x128, 120, "records at +0x128", LAYOUT))

    SOFT = ((0, 16, "nodes"), (0x30, 36, "36-byte entries"), (0x50, 44, "44-byte entries"), (0x70, 24, "24-byte entries"),
            (0x80, 40, "springs"), (0x130, 32, "32-byte entries"), (0x140, 16, "entries at +0x140"), (0x150, 336, "336-byte entries"))

    def cage(self):
        r, e = self.ptr(0xa0), self.ptr(0xe8)
        if r is None:
            return
        self.take(r, 0x138, "damage cage: head", LAYOUT)
        for o, stride, kind, status in self.CAGE:
            self.array(r+o, stride, "damage cage: " + kind, status)
        body = self.ptr(r+0xf0)
        for i in range(self.u("H", r+0xf8)):
            for o, stride, kind in self.SOFT:
                self.array(body+360*i+o, stride, "soft body: " + kind, LAYOUT)
        tear = self.ptr(r+0x128)
        for i in range(self.u("H", r+0x130)):
            row = tear+120*i
            if self.ptr(row+8) is None:
                continue
            self.take(self.ptr(row+8), 8*self.u("I", row), "tearing: points held in cells", LAYOUT)
            self.take(self.ptr(row+0x18), 8*self.u("I", row+0x10), "tearing: joints of each entry", LAYOUT)
            for o in (0x20, 0x30):
                self.take(self.ptr(row+o), 4*self.u("H", row+o+8), "tearing: bit set", LAYOUT)
            self.take(self.ptr(row+0x48), 8*self.u("I", row+0x40), "tearing: 8-byte entries", LAYOUT)
        box = self.ptr(r+0x100)
        if self.take(box, 0x80, "damage cage: car box in small cells, head", LAYOUT):
            self.take(self.ptr(box+0x28), 32*self.u("I", box+0x20), "damage cage: small cells, box of each", LAYOUT)
            cells = self.ptr(box+0x38)
            self.take(cells, 64*self.u("I", box+0x30), "damage cage: small cells, four lists each", LAYOUT)
            for i, at in enumerate(range(cells, cells+64*self.u("I", box+0x30), 16)):
                self.take(self.ptr(at+8), (4, 16, 2, 2)[i % 4]*self.u("I", at), "damage cage: small cells, list", LAYOUT)
            for o in range(0x40, 0x80, 16):
                self.take(self.ptr(box+o+8), 16*self.u("I", box+o), "damage cage: small cells, nodes", LAYOUT)
        fields = self.ptr(r+0xe0)
        for i in range(self.u("H", r+0xe8)):
            self.array(fields+112*i+0x58, 4, "damage cage: distances on a grid", LAYOUT, "I")
        self.take(self.ptr(r+0x108), 0x200, "damage cage: record at +0x108", LAYOUT)
        if e is not None:
            self.take(e, 0xd0, "damage of a car: head", LAYOUT)
            for o, stride, kind in ((0x10, 16, "16-byte entries"), (0x20, 8, "per joint"), (0x30, 8, "per cage body")):
                self.array(e+o, stride, "damage of a car: " + kind, LAYOUT)

    def glass(self):
        g = self.ptr(0xf0)
        if g is not None:
            self.take(g, self.u("I", g+8), "breakable windows")

    # --- the rest
    def fill(self):
        """Orders the records, refuses overlaps and names the bytes between them."""
        self.gaps = []
        for section, body in (("v", self.v), ("p", self.p)):
            at = 0
            for start, end, kind in sorted((s, c[0], c[1]) for (k, s), c in self.claims.items() if k == section):
                if start < at:
                    raise Overlap(f"{self.name}: {kind} at {start:#x} starts inside the record before it, which ends at {at:#x}")
                if start > at:
                    self.gaps.append((section, at, start))
                if start < seam(len(body)) < end:
                    raise Overlap(f"{self.name}: {kind} at {start:#x} crosses the seam between the two blocks the game loads")
                at = end
            if at > len(body):
                raise Overlap(f"{self.name}: the last record passes the end")
            if at < len(body):
                self.gaps.append((section, at, len(body)))
        for section, a, b in self.gaps:
            zero = not any((self.v if section == "v" else self.p)[a:b])
            self.claims[section, a] = (b, "zero bytes between records" if zero else "bytes no record explains", "zero" if zero else "unknown")
        q = np.frombuffer(self.v, "<u8")
        near = (q >= V) & (q < V+len(self.v)) | (q >= P) & (q < P+len(self.p))
        self.loose = [int(i)*8 for i in np.flatnonzero(near) if int(i)*8 not in self.words]

    def kinds(self):
        out = {}
        for (section, at), (end, kind, status) in sorted(self.claims.items()):
            row = out.setdefault((section, kind, status), [0, 0])
            row[0] += 1
            row[1] += end-at
        return out

    def status(self):
        out = collections.Counter()
        for (_, at), (end, _, status) in self.claims.items():
            out[status] += end-at
        return out


GLUED = ("skeleton: joints in the order", "lamp joints: joint", "lamp joints: a size")  # found by an offset, not by a pointer


def pieces(m):
    """The virtual section as pieces that may move: runs of records that start at a multiple of 16.
    Zero bytes stay with the record before them: some are fields or the end mark of a list (experiment E002)."""
    cuts, before = [], ""
    for (section, at), (end, kind, status) in sorted(m.claims.items()):
        if section == "v" and at % 16 == 0 and status != "zero" and not kind.startswith(GLUED) and before != "element count before an array":
            cuts.append(at)
        before = kind
    return list(zip(cuts, cuts[1:]+[len(m.v)]))


def seam(size):
    """The game loads a section in two blocks at unrelated addresses: all full 64 KiB, and the rest. No record may cross this place."""
    return size & ~0xffff


def fit(size, parts):
    """The pieces in the given order, except that later ones are drawn forward where the next would cross the seam."""
    room, before, after = seam(size), [], []
    for x in parts:
        if x[1]-x[0] <= room:
            before.append(x)
            room -= x[1]-x[0]
        else:
            after.append(x)
    if room:  # fill the first block exactly: choose again among the last pieces of the first block and the first ones left over
        keep = max(1, len(before)-120)
        mixed = before[keep:]+after[:120]
        sums = [1]  # bit i: some of the pieces so far add up to 16*i bytes
        for a, b in mixed:
            sums.append(sums[-1] | sums[-1] << (b-a >> 4))
        want = room+sum(b-a for a, b in before[keep:]) >> 4
        if not sums[-1] >> want & 1:
            raise ValueError(f"the pieces do not fill the first block: {room} bytes left")
        chosen = set()
        for x, old in zip(reversed(mixed), reversed(sums[:-1])):
            if not old >> want & 1:
                chosen.add(x)
                want -= x[1]-x[0] >> 4
        before, after = before[:keep]+[x for x in mixed if x in chosen], [x for x in mixed if x not in chosen]+after[120:]
    return before+after


def arrange(v, words, parts):
    """The section with its pieces in the given order and every pointer in `words` moved along. Gives it and the new places."""
    starts, new, place = [a for a, _ in sorted(parts)], {}, 0
    for a, b in parts:
        new[a] = place
        place += b-a

    def move(at):
        a = starts[bisect.bisect_right(starts, at)-1]
        return new[a]+at-a
    out = bytearray(b"".join(v[a:b] for a, b in parts))
    for w in words:
        q = struct.unpack_from("<Q", v, w)[0]
        struct.pack_into("<Q", out, move(w), V+move(q-V) if q < P else q)
    return bytes(out), [(new[a], new[a]+b-a) for a, b in sorted(parts)], {move(w) for w in words}


def shuffle(m, seed, only=""):
    """The virtual section with its pieces in a random order; the root stays first. `only` is a pattern for the first
    record of a piece: then just those pieces are shuffled, behind the others, which keep their order."""
    first, *rest = pieces(m)
    stay = [x for x in rest if not re.search(only, m.claims["v", x[0]][1])]
    move = [x for x in rest if x not in set(stay)]
    random.Random(seed).shuffle(move)
    return arrange(m.v, m.words, fit(len(m.v), [first, *stay, *move]))


def across(m, only):
    """The section in stock order, but with the first piece that fits the pattern laid halfway across the seam (experiment E006)."""
    rest = pieces(m)
    x = next(x for x in rest if re.search(only, m.claims["v", x[0]][1]))
    rest.remove(x)
    room, i = seam(len(m.v))-(x[1]-x[0])//2, 0
    while rest[i][1]-rest[i][0] <= room:
        room -= rest[i][1]-rest[i][0]
        i += 1
    return arrange(m.v, m.words, rest[:i]+[x]+rest[i:])


def shuffled(m, spec, tier):
    """shuffle() from the text SEED[/TIERS[/PATTERN]] of copycar.py; TIERS are letters: b (base), m, h. None if this file stays.
    The seed "across" calls across() instead."""
    seed, tiers, only = (spec.split("/", 2)+["", ""])[:3]
    if tiers and (tier[1:2] or "b") not in tiers:
        return None
    return across(m, only)[0] if seed == "across" else shuffle(m, seed+tier, only)[0]


def write(section, writes, tier, graphics=False):
    """Replaces bytes in place: rows of (tier, place, hex), used by copycar.py --write. A place like g0x100 is in the graphics half."""
    for t, at, data in writes:
        if t == tier and graphics == at.startswith("g"):
            at, data = int(at.lstrip("g"), 0), bytes.fromhex(data)
            print(f"  {tier or 'base'} {at:#x}: {section[at:at+len(data)].hex()} -> {data.hex()}")
            section[at:at+len(data)] = data


def rebuild(m, seed=1):
    other, back, words = shuffle(m, seed)
    again = Map(m.name, other, m.p)
    count = lambda x: {k: v for k, v in x.kinds().items() if k[2] != "zero"}  # two runs of zeros may have become neighbours
    same = count(again) == count(m) and again.words == words
    moved = sum(a != b for a, b in zip(back, pieces(m)))
    print(f"{m.name}: {len(back)} pieces, {moved} moved, {len(m.words)} pointers rewritten; shuffled file reads the same: {same}; "
          f"put back: {'byte-identical' if arrange(other, again.words, back)[0] == m.v else 'DIFFERENT'}")


def line(m):
    total, s = len(m.v)+len(m.p), m.status()
    return f"{m.name:14} {total:9} bytes: " + ", ".join(f"{k} {s[k]} ({100*s[k]/total:.3f}%)" for k in ("known", "layout", "text", "zero", "unknown")) \
        + f"; {len(m.loose)} pointers not followed"


def main(args):
    flags, cars = {a for a in args if a.startswith("--")}, [a for a in args if not a.startswith("--")]
    if "--all" in flags:
        cars = [c+t for c in CARS for t in TIERS]
    if "--types" in flags:
        cars = [c+t for c in TYPES for t in TIERS]
    for name in cars:
        m = Map(name)
        if "--root" in flags:
            own = {a: k for (s, a), (_, k, _) in m.claims.items() if s == "v"}
            print(name, "; ".join(f"{o:#x} {own[m.u('Q', o)-V]}" for o in range(8, 0x100, 8) if m.u("Q", o)-V in own))
            continue
        if "--rebuild" in flags:
            rebuild(m)
            continue
        if "--seam" in flags:
            at, blocks = m.ptr(8), lambda n: (n >= 0x10000)+(n % 0x10000 != 0)
            inside = [(a, e) for (s, a), (e, _, st) in m.claims.items() if s == "v" and st != "zero"]
            free = [x for x in range(0x10000, len(m.v), 0x10000) if not any(a < x < e for a, e in inside)]
            print(f"{name}: {len(m.v):#x} bytes, 64 KiB boundaries no record crosses: {' '.join(map(hex, free))}; the last one is free: {free[-1] == seam(len(m.v))}; "
                  f"block counts {m.v[at+8]}+{m.v[at+9]} follow the sizes: {(m.v[at+8], m.v[at+9]) == (blocks(len(m.v)), blocks(len(m.p)))}")
            continue
        print(line(m))
        if "--rest" in flags:
            for n, s, a in sorted(((e-a, s, a) for (s, a), (e, _, st) in m.claims.items() if st == "unknown"), reverse=True)[:40]:
                print(f"  {s} {a:#8x} {n:7} bytes  {(m.v if s == 'v' else m.p)[a:a+24].hex(' ', 4)}")
            print("  pointers not followed at", [hex(x) for x in m.loose[:20]])
        elif "--list" in flags:
            for (s, a), (e, kind, st) in sorted(m.claims.items()):
                print(f"  {s} {a:#8x} {e-a:8} {st:7} {kind}")
        elif not flags & {"--all", "--types"}:
            for (s, kind, st), (n, size) in sorted(m.kinds().items(), key=lambda x: -x[1][1]):
                print(f"  {size:9} bytes in {n:4}  {st:7} {'graphics: ' if s == 'p' else ''}{kind}")


if __name__ == "__main__":
    main(sys.argv[1:])
