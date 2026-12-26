"""Package an unmodified stock donor under a new ID, to test a donor profile's startup side alone.

Run in the Forge clone with its LOCALAPPDATA: copycar.py DONOR NEWID OUT [--wheels] [--sizes=JSON] [--omit=ENTRY,...] [--shuffle=SEED[/TIERS[/PATTERN]]] [--write=TIER:PLACE:HEX,...]
NEWID must be as long as DONOR: the three name strings are replaced in place and nothing moves, unless
--shuffle puts all records of the three files in a random order (bytemap.py) as a test of the byte map.
TIERS (letters b, m, h) and PATTERN (records, see bytemap.py --list) limit that to some files and kinds of records.
--write changes single bytes for a one-variable experiment, for example _hi:0x100:ff00 (TIER is empty, _mid or _hi; PLACE is in the stock file, with a g before it in the graphics half).
The package holds stock game data, so it stays private."""
import json, os, struct, sys
from pathlib import Path
from locations import CLONE, DONORS, GAME
import reference_data
import project, startup_package
import bytemap
from donor_profiles import info_path
from fragment_names import drawable_name_field, name_fields, name_pointer

donor, new, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
if len(new) != len(donor) or new == donor:
    raise SystemExit("the new ID must have the donor's length")
seed = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--shuffle=")]
writes = [w.split(":") for a in sys.argv if a.startswith("--write=") for w in a.split("=", 1)[1].split(",")]
raw = out.with_name(out.name+"-fragments")
raw.mkdir(parents=True)
for suffix in ("", "_hi", "_mid"):
    path, _ = reference_data.reference(donor+suffix+".zft")
    data = bytearray(path.read_bytes())
    end = 16+(struct.unpack_from("<I", data, 8)[0] & ~15)
    section = data[16:end]
    name, _ = name_fields(section)
    dname, field = drawable_name_field(section)
    if name != donor+suffix or dname != name:
        raise SystemExit(f"unexpected names {name} {dname}")
    for at in {name_pointer(section, 0xa8), name_pointer(section, field)}:
        section[at:at+len(donor)] = new.encode()
    bytemap.write(section, writes, suffix)
    graphics = data[end:]
    bytemap.write(graphics, writes, suffix, True)
    data[end:] = graphics
    if seed:
        m = bytemap.Map(donor+suffix, bytes(section), bytes(data[end:]))
        section = bytearray(bytemap.shuffled(m, seed[0], suffix) or section)
    data[16:end] = section
    left = section.count(donor.encode())
    print(donor+suffix, "renamed;", left, "other strings contain the donor's name")
    (raw/(new+suffix+".zft")).write_bytes(data)
env = reference_data.environment(project.HOME, compile_only=True)
info = info_path(reference_data.reference(donor+".zft")[0].parent, donor)
fit = dict(private_handling_info=True, native_labels=True, wheel_table="--wheels" in sys.argv)
sizes = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--sizes=")]
if sizes:
    fit["wheel_table"] = json.loads(sizes[0])
omit = [a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--omit=")]
if omit:
    fit["omit_visuals"] = omit[0]
files, body, manifest = startup_package.build(raw, Path(env["archive"]), new, info, Path(env["catalog"]), fit=fit, donor=donor)
if seed:
    manifest["shuffled"] = seed[0]
if writes:
    manifest["written"] = writes
manifest["identity"] = dict(name=new.title(), manufacturer="Donor test", version="0.1.0")
out.mkdir()
for k, v in files.items():
    (out/k).write_bytes(v)
(out/"startup.body").write_bytes(body)
(out/"package.json").write_text(json.dumps(manifest, indent=2)+"\n")
print("package", out, sorted(files), "startup body", len(body))
