"""Packs the vehicle table for a startup set. It must fit in the place of the stock entry, which zlib's own level 9 misses.
libdeflate does it in 4 s, zopfli (what Vehicle Forge uses) in about 40. `import fastpack` makes Forge's code use it too."""
import ctypes, os
import zopfli.zlib
from metadata_append import pad_deflate
from metadata_control import STORED
SLOW = zopfli.zlib.compress


def compress(data, numiterations=None):
    try:
        lib = ctypes.CDLL("libdeflate.so.0")
    except OSError:
        return SLOW(data, numiterations=numiterations or 5)
    lib.libdeflate_alloc_compressor.restype = ctypes.c_void_p
    lib.libdeflate_zlib_compress.restype = ctypes.c_size_t
    level = ctypes.c_void_p(lib.libdeflate_alloc_compressor(12))
    room = ctypes.create_string_buffer(len(data)+1024)
    n = lib.libdeflate_zlib_compress(level, bytes(data), len(data), room, len(room))
    lib.libdeflate_free_compressor(level)
    return room.raw[:n]


zopfli.zlib.compress = compress


def pack(body):
    """the body as it is stored in packs.rpf, padded to the stock entry's size"""
    for press in (compress, lambda x: SLOW(x, numiterations=5)):   # zopfli saves another 10 KB of 9.1 MB in about 90 s, which a second car in the set can need
        out = press(body)
        if len(out) <= STORED-25:
            return pad_deflate(out, STORED)
        if os.environ.get("VR_DRAFT"):   # a step in the middle of a build: only the last one has to fit, which saves 90 s each time
            return out
    raise SystemExit(f"packed table too large: {len(out)} of {STORED}")
