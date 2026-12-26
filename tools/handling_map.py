"""Offline handling research for 1.0.2.1. Prints to stdout only.

Run with build/forge-venv/bin/python -I -B. The two archives are read through
the same verified inputs as Forge. No resource preparation or clone/extend.
All offsets are decimal bytes in a record, including offsets in nested arrays.
"""
import argparse
import csv
import hashlib
import os
import struct
import sys
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from statistics import median

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from locations import CLONE as FORGE, GAME

import handling_catalog as hc
import late_vehicle_package as stock
from metadata_control import PLAIN

CLASSES = {0: "COMPACT", 4: "MUSCLE", 7: "SUPER", 8: "MOTORCYCLE", 20: "COMMERCIAL"}
AXLES = ("FrontAxle", "MiddleAxle", "RearAxle", "AllAxles")
# Name proposals are accepted only where the stock LSCH field hash AND type match.
FLOATS = {
    65: "fMass fInitialDragCoeff",
    93: "fEngineInertia fEngineTorqueMultiplier",
    111: "fGearboxMaxSpeed fSpeedLimiter fReverseSpeedLimiter fFinalDriveRatio",
    86: "fSteeringLock fBrakeForce fBrakeBias fTractionBias fLowSpeedTractionLossMult",
    8: "fRoadTractionPeak fRoadTractionSliding fOffRoadTractionPeak fOffRoadTractionSliding "
       "fTractionPeak fTractionSliding",
    112: "fDownforceBias fMinDownforceScale fMaxDownforceScale fMaxSpeed",
    105: "fSuspensionForceMaxScale fSuspensionCompDamp fSuspensionReboundDamp "
         "fSuspensionRaise fRollCentreHeightPercentage fBumpStopStiffness",
    71: "DownforceModifier",
    85: "fGearboxMaxSpeed fFinalDriveRatio",
}
MISSING = ("fInitialDriveForce fDriveForce fEnginePower fInitialDriveMaxFlatVel "
           "nInitialDriveGears fTractionCurveMax fTractionCurveMin fSuspensionForce "
           "fDownforceModifier").split()


def require(test, message):
    if not test:
        raise ValueError(message)


def read(fmt, data, offset=0):
    return struct.unpack_from("<" + fmt, data, offset)[0]


def stock_models():
    # reference_data.stock_index uses the same model table, but discards names
    # and handling keys. Read them here, including aliases and mixed-case names.
    with (GAME / "packs.rpf").open("rb") as stream:
        stream.seek(stock.ENTRY)
        body = zlib.decompressobj().decompress(stream.read(stock.STORED), PLAIN + 1)
    require(len(body) == PLAIN and hashlib.sha256(body).hexdigest() == stock.BASE_SHA,
            "unsupported stock vehicle definitions")
    directory = stock.directory(body)
    enums = stock.system(read("Q", body, 48))
    enum = next(i for i in range(enums, enums + 24 * read("H", body, 74), 24)
                if read("I", body, i) == 0x320e22c4)
    for code, label in CLASSES.items():
        pos = stock.system(read("Q", body, enum + 8)) + 16 * code
        require(read("I", body, pos) == code and
                read("I", body, pos + 8) == hc.hash32("VC_" + label), "class enum changed")
    models = {}
    for kind, size, ptr in directory:
        if kind == stock.MODEL:
            require(size % 1152 == 0, "incomplete vehicle definition")
            for pos in range(stock.system(ptr), stock.system(ptr) + size, 1152):
                name = stock.string_bytes(body, directory, read("Q", body, pos + 8))
                name = name.decode("ascii").lower()
                require(name not in models, "duplicate vehicle")
                models[name] = (read("I", body, pos + 172), body[pos + 568])
    require(len(models) == 327, "wrong vehicle count")
    return models


@dataclass
class Profile:
    index: int
    key: int
    parent: int
    direct: dict  # block -> record offset in pool


class Catalog:
    def __init__(self):
        data = hc.original(GAME / "data.rpf")
        self.blocks = hc.split(data)
        self.kinds = {j: read("I", data, 8 + 16 * (j - 1)) for j in self.blocks}
        start = struct.unpack_from(">I", data, 4)[0]
        end = start + struct.unpack_from(">I", data, start + 4)[0]
        # research/component_catalog.py, LSCH descriptor and field arrays
        pos = start + 8
        while pos + 32 <= end and data[pos + 16:pos + 24] == b"\xaa" * 8:
            pos += 32
        self.fields, sizes = {}, {}
        for row in range(start + 8, pos, 32):
            kind = read("I", data, row)
            sizes[kind] = read("I", data, row + 24)
            count = read("H", data, row + 30)
            self.fields[kind] = list(struct.iter_unpack("<4I", data[pos:pos + 16 * count]))
            pos += 16 * count
        require(pos == end and len(sizes) == 199, "LSCH boundary mismatch")
        self.stride = {j: sizes[t] for j, t in self.kinds.items() if t in sizes}
        self.stride.update({16: 4, 27: 16})  # scalar ratios and padded spring points
        for j, size in {**hc.STRIDES, 79: 72, 105: 240, 8: 52, 13: 48, 118: 20}.items():
            require(self.stride[j] == size, f"wrong stride for block {j}")
        for j, name in {65: "Chassis", 93: "Engine", 111: "Drivetrain", 86: "Wheels",
                        96: "Suspension", 71: "ActiveAero", 112: "WheelsDownforce"}.items():
            require(self.kinds[j] == hc.hash32(name + "HandlingData"), f"wrong type {j}")
        require(self.kinds[105] == hc.hash32("SuspensionInfo"), "wrong axle type")
        self.check_axles(data, end)
        self.check_links()
        self.profiles = self.load_profiles()
        self.models = stock_models()
        self.names = defaultdict(list)
        for name, (key, _) in self.models.items():
            self.names[key].append(name)
        counts = Counter(p.key for p in self.profiles)
        self.unique = {p.key: p for p in self.profiles if counts[p.key] == 1}
        require(self.names.keys() <= self.unique.keys(), "ambiguous stock binding")
        self.phoenix = self.unique[hc.hash32("phoenix")]
        require(self.names[self.phoenix.key] == ["phoenix"], "unexpected donor key")
        require(self.phoenix.direct.keys() == hc.STRIDES.keys(), "wrong donor children")

    @cache
    def field(self, j, name, tag):
        fields = self.fields[self.kinds[j]]
        matches = [o for k, o, t, _ in fields if k == hc.hash32(name) and t & 255 == tag]
        require(len(matches) == 1, f"missing or ambiguous {j} {name}")
        return matches[0]

    def check_axles(self, data, start):
        # Both flags fields link to this LENM enum. Entries are bit indices.
        enum = 0xff757183
        for j in (8, 105):
            require(any(k == hc.hash32("Axles") and r == enum
                        for k, _, _, r in self.fields[self.kinds[j]]), "wrong axle enum")
        require(data[start:start + 4] == b"LENM", "missing enum section")
        pos = start + 8
        while data[pos + 8:pos + 16] == b"\xee" * 8:
            pos += 24
        for row in range(start + 8, pos, 24):
            n = read("I", data, row + 16)
            if read("I", data, row) == enum:
                pairs = [struct.unpack_from("<I4xI", data, pos + 16*i) for i in range(n)]
                require(pairs == [(i, hc.hash32(name)) for i, name in enumerate(AXLES)],
                        "unexpected axle names")
                return
            pos += 16 * n
        raise ValueError("missing axle enum")

    def check_links(self):
        for j, name, tag, off in [
            (79, "HandlingName", 0x4a, 8), (79, "ParentName", 0x4a, 12),
            (79, "HandlingData", 0x5c, 16), (86, "WheelTyreData", 0x52, 504),
            (8, "Axles", 0x65, 4), (105, "Axles", 0x65, 216),
            (93, "fTorqueCurve", 5, 8), (111, "fGearRatios", 0x52, 184),
            (85, "fGearRatios", 0x52, 16), (105, "SpringForceScales", 0x5c, 24),
            (65, "CentreOfMassOffset", 0x33, 32), (65, "InertiaMultiplier", 0x33, 48),
            (118, "X", 0x21, 0), (118, "Y", 0x21, 4),
        ]:
            require(self.field(j, name, tag) == off, f"unexpected offset {j} {name}")
        nested, = [r for _, off, tag, r in self.fields[self.kinds[93]] if off == 216 and tag == 5]
        require((hc.hash32("fPeakEngineTorque"), 88, 0x21, 0) in self.fields[nested],
                "unexpected embedded engine field")
        for j, off, child in [(96, 8, 105), (86, 504, 8), (13, 32, 118)]:
            fields = self.fields[self.kinds[j]]
            desc, = [t for k, o, t, _ in fields if o == off and t & 255 == 0x52]
            require(fields[desc >> 16][3] == self.kinds[child], "wrong array element type")
        tags = {k for fs in self.fields.values() for k, *_ in fs}
        require(all(hc.hash32(name) not in tags for name in MISSING), "review legacy names")

    def span(self, ptr, count, j):
        off = ptr >> 20
        size = 8 if j == 7 else self.stride[j]
        require((not count and not ptr) or
                (ptr & 0xfffff == j and off % size == 0 and
                 off + size * count <= len(self.blocks[j])), f"bad reference to {j} +{off}")
        return range(off, off + count * size, size)

    def array(self, j, off, child, *, wide=False):
        if wide:
            count, used, ptr = struct.unpack_from("<IIQ", self.blocks[j], off)
        else:
            ptr, count, used = struct.unpack_from("<QHH", self.blocks[j], off)
        require(count == used, "array length/capacity mismatch")
        return self.span(ptr, count, child)

    def load_profiles(self):
        entries = self.array(62, 0, 7)
        require(len(entries) == 1097 and len(self.blocks[79]) == 72 * len(entries),
                "unexpected root count")
        result = []
        linked = set()
        for i, slot in enumerate(entries):
            ptr = read("Q", self.blocks[7], slot)
            off, = self.span(ptr, 1, 79)
            require(off == i * 72, "unexpected root order")
            key, parent = struct.unpack_from("<II", self.blocks[79], off + 8)
            direct = {}
            for at in self.array(79, off + 16, 7, wide=True):
                ref = read("Q", self.blocks[7], at)
                j = ref & 0xfffff
                record, = self.span(ref, 1, j)
                require(j not in direct and ref not in linked, "repeated component reference")
                linked.add(ref)
                direct[j] = record
            result.append(Profile(i, key, parent, direct))
        require(len(linked) == sum(len(self.blocks[j]) // self.stride[j]
                                  for j in {r & 0xfffff for r in linked}), "missing components")
        return result

    def inherited(self, profile):
        """Hypothesis only. Nearest whole component wins, no modifier application."""
        result, seen = {}, set()
        while True:
            require(profile.index not in seen, "parent cycle")
            seen.add(profile.index)
            for j, off in profile.direct.items():
                result.setdefault(j, off)
            if not profile.parent:
                return result
            profile = self.unique[profile.parent]

    def expand(self, direct):
        """Follow the additional arrays relevant to the requested fields."""
        records = {j: (off,) for j, off in direct.items()}
        for j, off, child in [(86, 504, 8), (96, 8, 105), (111, 184, 16), (85, 16, 16)]:
            if j in direct:
                require(child not in records, "ambiguous nested record")
                records[child] = self.array(j, direct[j] + off, child)
        if 93 in direct:
            ptr = read("Q", self.blocks[93], direct[93] + 16)
            if ptr:
                records[13] = self.span(ptr, 1, 13)
                records[118] = self.array(13, records[13][0] + 32, 118)
        if 105 in records:
            records[27] = [pt for a in records[105] for pt in self.spring(a)]
        return records

    def spring(self, axle):
        return self.array(105, axle + 24, 27, wide=True)

    def values(self, records, j, offset):
        return [read("f", self.blocks[j], pos + offset) for pos in records.get(j, ())]

    def check_anchors(self, records):
        for name, (j, offset, default, *_) in hc.FIELDS.items():
            require(self.field(j, name, 0x21) == offset, f"anchor offset {name}")
            expected = struct.pack("<f", default)
            require(len(records[j]) == (2 if j in (8, 105) else 1) and
                    all(self.blocks[j][a+offset:a+offset+4] == expected for a in records[j]),
                    f"anchor value {name}")


def measurements(cat, records):
    # Preserve empty arrays as count=0. A missing component stays absent.
    values = {}
    for j, names in FLOATS.items():
        if not records.get(j):
            continue
        for name in names.split():
            off = cat.field(j, name, 0x21)
            values[j, off, name] = median(cat.values(records, j, off))
    if 65 in records:
        for off, axis in zip((32, 36, 40), "xyz"):
            values[65, off, "CentreOfMassOffset." + axis] = cat.values(records, 65, off)[0]
    if 93 in records:
        values[93, 304, "fPeakEngineTorque"] = cat.values(records, 93, 304)[0]
    if records.get(118):
        values[13, 40, "torque point count (u16)"] = len(records[118])
        values[118, 4, "max torque curve Y"] = max(cat.values(records, 118, 4))
    for j, count_off in [(111, 192), (85, 24)]:
        if j in records:
            ratios = cat.values(records, 16, 0)
            values[j, count_off, "fGearRatios count (u16)"] = len(ratios)
            if ratios:
                values[16, 0, f"positive ratios via {j}"] = sum(x > 0 for x in ratios)
    if 105 in records:
        curves = [cat.spring(a) for a in records[105]]
        values[105, 24, "SpringForceScales count"] = median([len(pts) for pts in curves])
        first = [read("f", cat.blocks[27], pts[0] + 4) for pts in curves if pts]
        if first:
            values[27, 4, "first spring point Y"] = median(first)
    return values


def display(value):
    return "-" if value is None else f"{value:.7g}"


def confidence(key):
    if key[0] == 16:
        return "medium"  # positive ratio count as forward gears
    if key[0] == 27:
        return "medium"  # association of Y with scale
    return "high"  # serialized field identity only


def summary(cat, metrics, inherit):
    phoenix = metrics[cat.phoenix.index]
    keys = sorted(set().union(*metrics))
    print(f"profiles={len(metrics)} keys={len(set(p.key for p in cat.profiles))} "
          f"components={sum(len(p.direct) for p in cat.profiles)} "
          f"models={len(cat.models)} anchors={len(hc.FIELDS)}")
    print("Hypothetical nearest parent fallback" if inherit else "Direct profiles only")
    print("One sample per profile. Repeated records use their median. "
          "Confidence covers layout, in-game effects unverified.")
    print(f"{'block +off':>10}  {'field':30} {'Phoenix':>10} {'n':>5} "
          f"{'min':>11} {'median':>11} {'max':>11}  confidence")
    for key in keys:
        j, offset, name = key
        vals = [row[key] for row in metrics if key in row]
        print(f"{j:5} +{offset:<3}  {name:30} {display(phoenix.get(key)):>10} {len(vals):5}"
              f" {display(min(vals)):>11} {display(median(vals)):>11} "
              f"{display(max(vals)):>11}  {confidence(key)}")
    print("No LSCH field match for " + ", ".join(MISSING))
    print("Ratios at 111+184 -> 16. Torque at 93+16 -> 13+32 -> 118. Tyres at 86+504 -> 8. "
          "Axles at 96+8 -> 105. Spring points at 105+32 -> 27.")
    print("Read fGearboxMaxSpeed as a gearbox setting. Block 112 fMaxSpeed belongs to "
          "WheelsDownforceHandlingData. No unit conversion or observed top speed.")


def evidence(cat, expanded, metrics):
    donor = expanded[cat.phoenix.index]
    print(f"handling SHA-256 {hc.STOCK}\nvehicle body SHA-256 {stock.BASE_SHA}")
    print(f"LSCH {len(cat.fields)} schemas, {sum(map(len, cat.fields.values()))} field rows")
    print("Duplicate keys", {f"{k:08x}": n for k, n in
                             Counter(p.key for p in cat.profiles).items() if n > 1})
    print("Parents", sum(bool(p.parent) for p in cat.profiles),
          "direct blocks", len({j for p in cat.profiles for j in p.direct}),
          "empty profiles", sum(not p.direct for p in cat.profiles))
    print("Stock models", len(cat.models), "distinct keys", len(cat.names),
          "direct hash matches", sum(k == hc.hash32(n) for n, (k, _) in cat.models.items()))
    print("Phoenix", cat.phoenix.index, f"{cat.phoenix.key:08x}",
          "block -> offsets", {j: list(rows) for j, rows in donor.items()})
    print("Phoenix ratios", list(map(display, cat.values(donor, 16, 0))))
    print("Phoenix torque points", [(display(x), display(y)) for x, y in
                                     zip(cat.values(donor, 118, 0), cat.values(donor, 118, 4))])
    for a in donor[105]:
        print("Phoenix spring mask", read("I", cat.blocks[105], a + 216),
              [(display(read("f", cat.blocks[27], pt)), display(read("f", cat.blocks[27], pt + 4)))
               for pt in cat.spring(a)])
    for j, off in [(8, 4), (105, 216)]:
        print("Axle masks", j, dict(Counter(read("I", cat.blocks[j], a + off)
                                            for r in expanded for a in r.get(j, ()))))
    ratios = [cat.values(r, 16, 0) for r in expanded if 111 in r]
    print("Block 111 arrays", len(ratios), "empty", ratios.count([]),
          "negative first", sum(v[0] < 0 for v in ratios if v),
          "negative later", sum(x < 0 for v in ratios for x in v[1:]),
          "strictly descending positives", sum(all(x > y for x, y in zip(pos, pos[1:]))
              for v in ratios if v for pos in [[x for x in v if x > 0]]))
    pairs = [(read("f", cat.blocks[8], a + 36), read("f", cat.blocks[8], a + 40))
             for r in expanded for a in r.get(8, ())]
    print("Tyre records", len(pairs), "road peak > sliding", sum(x > y for x, y in pairs),
          "equal", sum(x == y for x, y in pairs), "both zero", pairs.count((0, 0)))
    curves = [cat.spring(a) for r in expanded for a in r.get(105, ())]
    print("Spring arrays", dict(Counter(map(len, curves))), "points", sum(map(len, curves)))
    springs = [[struct.unpack_from("<4f", cat.blocks[27], p) for p in pts] for pts in curves if pts]
    print("Nonempty", len(springs), "first Y maximal",
          sum(pts[0][1] == max(t[1] for t in pts) for pts in springs),
          "X repeated in lanes 3,4", sum(x == z == w for pts in springs for x, _, z, w in pts))
    torque = [cat.values(r, 118, 4) for r in expanded if r.get(118)]
    print("Torque curves", len(torque), "points", sum(map(len, torque)),
          "max Y = 1", sum(max(v) == 1 for v in torque))
    for j, o in [(93, 304), (112, 28), (105, 4)]:
        vals = [x for r in expanded for x in cat.values(r, j, o)]
        print(f"{j}+{o} most common", Counter(vals).most_common(1), "of", len(vals))
    print("Class medians, with sample counts")
    for code, label in CLASSES.items():
        rows = [metrics[cat.unique[k].index] for k, t in cat.models.values() if t == code]
        print(label, len(rows), end="")
        for j, o in [(65, 8), (93, 32), (111, 156), (16, 0), (8, 36), (8, 40), (86, 180)]:
            vals = [v for row in rows for (block, off, _), v in row.items() if (block, off) == (j, o)]
            if vals:
                print(f"  {j}+{o}={display(median(vals))}({len(vals)})", end="")
        print()
    print("block +offset | name hash | block 28 mentions | name")
    mentions = Counter(read("I", cat.blocks[28], a)
                       for a in range(0, len(cat.blocks[28]), cat.stride[28]))
    named = [(j, cat.field(j, name, 0x21), name)
             for j, names in FLOATS.items() for name in names.split()]
    named += [(65, 32, "CentreOfMassOffset"), (93, 8, "fTorqueCurve"),
              (93, 304, "fPeakEngineTorque"), (111, 184, "fGearRatios"),
              (85, 16, "fGearRatios"), (86, 504, "WheelTyreData"),
              (105, 24, "SpringForceScales")]
    for j, offset, name in sorted(named):
        k = hc.hash32(name)
        print(f"{j} +{offset} | {k:08x} | {mentions[k]} | {name}")


def profile_table(cat, metrics):
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    keys = sorted(set().union(*metrics))
    writer.writerow(["index", "key", "parent", "models", "direct_block_offsets"] +
                    [f"{j}+{o} {name}" for j, o, name in keys])
    for p, row in zip(cat.profiles, metrics):
        writer.writerow([p.index, f"{p.key:08x}", f"{p.parent:08x}", ",".join(cat.names.get(p.key, ())),
                         ",".join(f"{j}+{o}" for j, o in p.direct.items())] +
                        [row.get(k, "") for k in keys])


def dump(cat, expanded):
    print("profile\tkey\tblock\trecord_start\tbyte_offset\tuint32\tint32\tfloat32")
    for p, records in zip(cat.profiles, expanded):
        for j, starts in {79: (p.index * 72,), **records}.items():
            for start in starts:
                prefix = f"{p.index}\t{p.key:08x}\t{j}\t{start}\t"
                for off in range(0, cat.stride[j], 4):
                    u, = struct.unpack_from("<I", cat.blocks[j], start + off)
                    signed = read("i", cat.blocks[j], start + off)
                    value = read("f", cat.blocks[j], start + off)
                    print(f"{prefix}{off}\t{u}\t{signed}\t{value:.9g}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--summary", action="store_true", help="field statistics (default)")
    output.add_argument("--profiles", action="store_true", help="TSV, one row per root entry")
    output.add_argument("--dump", action="store_true", help="TSV, every direct and selected nested word")
    output.add_argument("--evidence", action="store_true", help="links, checks and class comparisons")
    parser.add_argument("--inherit", action="store_true",
                        help="use hypothetical whole-component parent fallback with --summary or --profiles")
    args = parser.parse_args()
    if args.inherit and (args.dump or args.evidence):
        parser.error("--inherit applies only to summary and profile tables")
    cat = Catalog()
    direct = [cat.expand(p.direct) for p in cat.profiles]
    cat.check_anchors(direct[cat.phoenix.index])
    if args.dump:
        dump(cat, direct)
        return
    rows = [cat.expand(cat.inherited(p)) for p in cat.profiles] if args.inherit else direct
    metrics = [measurements(cat, r) for r in rows]
    if args.profiles:
        profile_table(cat, metrics)
    elif args.evidence:
        evidence(cat, direct, metrics)
    else:
        summary(cat, metrics, args.inherit)


if __name__ == "__main__":
    main()
