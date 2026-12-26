"""Resample GLB images the native encoder refuses (portrait or non power of two). UVs are unchanged."""
import io, json, struct, sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
b = open(src, "rb").read()
n = struct.unpack_from("<I", b, 12)[0]; doc = json.loads(b[20:20+n])
blob = b[20+n+8:20+n+8+struct.unpack_from("<I", b, 20+n)[0]]
pow2 = lambda x: 1 << (x-1).bit_length()
images = {doc["images"][i]["bufferView"]: i for i in range(len(doc["images"]))}
out = bytearray(); changed = 0
for k, v in enumerate(doc["bufferViews"]):
    data = blob[v.get("byteOffset", 0):v.get("byteOffset", 0)+v["byteLength"]]
    if k in images:
        im = Image.open(io.BytesIO(data)); w, h = im.size
        W, H = pow2(w), pow2(h)
        if H > W: W = H
        if (W, H) != (w, h):
            buf = io.BytesIO(); im.resize((W, H), Image.LANCZOS).save(buf, "PNG")
            data = buf.getvalue(); doc["images"][images[k]]["mimeType"] = "image/png"; changed += 1
            print("image", images[k], (w, h), "->", (W, H))
    while len(out) % 4: out.append(0)
    v["byteOffset"] = len(out); v["byteLength"] = len(data); out += data
while len(out) % 4: out.append(0)
doc["buffers"][0]["byteLength"] = len(out)
j = json.dumps(doc, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
total = 12 + 8 + len(j) + 8 + len(out)
open(dst, "wb").write(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(j), b"JSON") + j
                      + struct.pack("<I4s", len(out), b"BIN\0") + out)
print(changed, "images resampled")
