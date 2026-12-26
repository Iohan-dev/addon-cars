"""Finds names for hashed workshop slots: every one, two and three of our car words joined by "_" or nothing. Prints slot, parts, parts with a model, name."""
import collections

import numpy as np

from mods import tables

WORDS = """primary secondary tertiary main trim interior exterior pearl pearlescent paint paintjob respray colour color wheel wheels tyre tyres tire tires rim rims front rear left right
f r l side skirt skirts bumper bumpers spoiler wing roof hood bonnet boot trunk grill grille exhaust exhausts engine brakes brake brakepads gearbox transmission suspension armour armor turbo tune
ecu chip window windows tint glass livery liveries plate plates plateholder holder number licence license horn horns light lights headlight headlights headlamp taillights tail lamp lamps neon neons
underglow xenon seat seats steering dash dashboard dial dials gauge gauges door doors speaker speakers hydraulics hydraulic fender fenders flare flares wheelarch arch arches splitter diffuser canard canards
mirror mirrors rollcage cage roll bar bars rack aerial antenna ornament ornaments shifter gear lever knob plaque plaques strut struts air filter block body kit kits panel panels vent vents scoop
scoops intake intakes stripe stripes decal decals sticker stickers wrap finish material type style custom misc extra extras tank fuel cap chassis frame lip cover covers mod mods handling performance
drivetrain nitro nitrous tread design smoke bullbar winch snorkel step steps rail rails bed tow hitch mudguard mudguards mudflap mudflaps mud floor mat mats upholstery lining accent caliper calipers
disc discs radio audio sound stereo dirt wear rust age condition history damage base default standard stock common upper lower inner outer quarter quarters set display screen gadget gadgets camera sensor
tuning tier level upgrade kind size width height stance camber track ride tilt visor sun sunroof soft top softtop hardtop canopy cargo prop props items toolbox box boxes luggage basket handlebar handlebars
fork forks chain saddle pegs swingarm sidestep sidesteps lift jacks tools spare holders carrier bike boat propeller hull rudder sail deck siren beacon taxi sign advert ads front2 no 1 2 3 4 a b c
wrap metal chrome gold matte metallic carbon graphic graphics art theme pattern background foreground layer number_plate wheelie parachute hub hubcap hubcaps centre center nut nuts bolt bolts lug""".split()


def feed(state, word):
    """the hash state after these letters; state may be an array"""
    for c in word.encode():
        state = (state+c) & 0xffffffff; state = (state+(state << 10)) & 0xffffffff; state = state ^ state >> 6
    return state


def end(s):
    s = (s+(s << 3)) & 0xffffffff; s = s ^ s >> 11
    return (s+(s << 15)) & 0xffffffff


def search(want):
    words = list(dict.fromkeys(WORDS)); found = {}; want = np.array(sorted(want), np.uint64)
    level = [""]; state = np.zeros(1, np.uint64)
    for depth in range(3):
        ends, states, hold = [], [], []
        for w in words:
            for join in ("_", "") if depth else ("",):
                s = feed(feed(state, join), w); h = end(s); hit = np.nonzero(np.isin(h, want))[0]
                for i in hit:
                    found.setdefault(int(h[i]), []).append((depth, level[i]+join+w))
                if depth < 2 and (depth == 0 or join == "_"):
                    states.append(s); hold.append([x+join+w for x in level])
        if depth < 2:
            state = np.concatenate(states); level = [x for h in hold for x in h]
    return {h: " / ".join(n for d, n in sorted(v) if d == min(v)[0]) for h, v in found.items()}


if __name__ == "__main__":
    mods, _, _ = tables([])
    count = collections.Counter(m["slot"] for m in mods); model = collections.Counter(m["slot"] for m in mods if m["7e5d1612"])
    from schema import joaat
    found = search({int(k, 16) if len(k) == 8 and all(c in "0123456789abcdef" for c in k) else joaat(k) for k in count})
    for k, n in count.most_common():
        h = int(k, 16) if len(k) == 8 and all(c in "0123456789abcdef" for c in k) else joaat(k)
        print(f"{h:08x}\t{n}\t{model[k]}\t{found.get(h) or (k if k != f'{h:08x}' else '')}")
