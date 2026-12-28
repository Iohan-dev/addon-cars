"""A picture of its own for a workshop part (E085). addparts.py uses it for a part with `material = "..."`.
A stock part has no picture inside, and near the camera its files lack the shader that shows one. The shader's record is copied from the stock car, and Vehicle Forge's compiler
puts the picture into the part's file, just as it does for the pictures of a whole car."""
import json
import struct

import donorfacts, locations

NEAR, FAR = "412da645", "476ac73a"                      # the shader for pictures in the finest file, and in the two others
LIMITS = {"_hi": None, "_mid": 512, "": 64}             # pixels per side, as for a car
CORNER = {"_hi": (0x3c, "c540ff21"), "_mid": (0x3c, "c140ff21"), "": (0x28, "0080003f")}       # part number and second value per corner, as the compiler writes them for a car's pictures
VIRTUAL = 0x50000000


def shaders(f):
    """the shader records of a file, with the picture and number slots the compiler needs"""
    v, table, out = f.v, f.ptr(f.group+16), []
    for i in range(struct.unpack_from("<H", v, f.group+24)[0]):
        out.append(reflect(f, f.ptr(table+8*i)))
    return out


def reflect(f, record):
    v, info = f.v, f.ptr(record+32); slots = f.ptr(record+16) if v[info+1] else None; numbers, pictures = [], []
    for k in range(v[info+4]):
        name, what = struct.unpack_from("<II", v, info+8+8*k)
        if what & 3 == 0 and struct.unpack_from("<Q", v, slots+8*(what >> 2))[0]:
            pictures.append(dict(param=what >> 2, param_hash=f"{name:08x}"))
        elif what & 3 == 3:
            numbers.append(dict(buffer=what & 255, offset=what >> 8 & 16383, count=what >> 22, hash=f"{name:08x}"))
    return dict(record_off=record, name_hash=f"{struct.unpack_from('<I', v, record)[0]:08x}", textures=pictures, constants=numbers)


def borrow(f, source, family):
    """copies a shader's record from another file, with the names of the shared pictures it uses; returns its place"""
    from reference_fragment import append
    s = source; v = s.v; record = next((x["record_off"] for x in shaders(s) if x["name_hash"] == family), None)
    if record is None:
        raise SystemExit(f"FAIL the donor has no shader {family}")
    info, block, slots = s.ptr(record+32), s.ptr(record+8), s.ptr(record+16); size, count = slots-block, v[info+1]
    if size < 0:
        raise SystemExit("FAIL shader: numbers and pictures lie the other way round")
    new = append(f.v, v[record:record+64]); mine = append(f.v, v[block:slots+8*count]); f.link(new+8, mine); f.link(new+16, mine+size)
    for i in range(v[info]):
        f.link(mine+8*i, mine+s.ptr(block+8*i)-block)
    f.link(new+32, append(f.v, v[info:info+8+8*v[info+4]]))
    for i in range(count):
        if not struct.unpack_from("<Q", v, slots+8*i)[0]:
            continue
        picture = s.ptr(slots+8*i)
        if struct.unpack_from("<2Q", v, picture+24) != (0, 0) or struct.unpack_from("<Q", v, picture+40)[0]:
            raise SystemExit("FAIL shader: a picture lies in the donor's own file")
        name = s.ptr(picture+48)-16; kind, short, _, long = struct.unpack_from("<4Q", v, name)
        there = append(f.v, struct.pack("<4Q", kind, short, 0, long)); f.link(there+16, there+5); p = append(f.v, v[picture:picture+80]); f.link(p+48, there+16); f.link(mine+size+8*i, p)
    return new


def source(path, material):
    """(material, its picture as bytes) of a glTF file"""
    import glb_geometry
    doc, blob = glb_geometry.read_geometry_source(path); m, = [m for m in doc["materials"] if m.get("name") == material] or [None]
    if m is None or "baseColorTexture" not in m.get("pbrMetallicRoughness", {}):
        raise SystemExit(f"FAIL {path.name}: no material {material} with a picture")
    image = doc["images"][doc["textures"][m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]; view = doc["bufferViews"][image["bufferView"]]; at = view.get("byteOffset", 0)
    m = json.loads(json.dumps(m)); m["pbrMetallicRoughness"]["baseColorTexture"]["index"] = 0
    return m, bytes(blob[at:at+view["byteLength"]])


def put(f, tier, donor, look, work):
    """puts the picture into a part's file; returns the number of the shader that shows it"""
    from automotive import plan
    from native_materials import MaterialCompiler
    from reference_fragment import ReferenceFragment
    material, picture = look; work.mkdir(parents=True, exist_ok=True); (work/"picture").write_bytes(picture); have = shaders(f); family = NEAR if tier == "_hi" else FAR
    if family not in {x["name_hash"] for x in have}:
        have.append(reflect(f, borrow(f, ReferenceFragment(donorfacts.DONORS/f"{donor}{tier}.zft"), family)))
    look = dict(materials=[material], textures=[dict(source=0)], images=[dict(path="picture")]); look["automotive"] = plan(look)
    if look["automotive"][0]["shader"] != NEAR:
        raise SystemExit(f"FAIL material {material.get('name')}: only solid pictures, no glass and no lamp")
    helper = locations.CLONE/"compiler/texture_dictionary/target/release/vehicle-texture-dictionary"
    return MaterialCompiler(f, dict(shaders=have), work/"textures", helper, LIMITS[tier]).compile(look, work)
