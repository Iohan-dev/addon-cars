"""Vehicle name keys for the local catalog. No game files required."""
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAR = tomllib.loads((ROOT / "car.toml").read_text())
MASK = 2**64 - 1


def key(name):
    """Low word of MurmurHash3 x64-128, seed zero, ASCII model names."""
    data = name.lower().encode("ascii")
    c1, c2 = 0x87c37b91114253d5, 0x4cf5ad432745937f

    def rol(x, n):
        x &= MASK
        return ((x << n) | (x >> (64 - n))) & MASK

    def final(x):
        x = ((x ^ (x >> 33)) * 0xff51afd7ed558ccd) & MASK
        x = ((x ^ (x >> 33)) * 0xc4ceb9fe1a85ec53) & MASK
        return x ^ (x >> 33)

    a = b = 0
    for pos in range(0, len(data), 16):
        block = data[pos:pos + 16]
        lo = int.from_bytes(block[:8], "little")
        hi = int.from_bytes(block[8:], "little")
        a ^= (rol(lo * c1, 31) * c2) & MASK
        if len(block) == 16:
            a = ((rol(a, 27) + b) * 5 + 0x52dce729) & MASK
        b ^= (rol(hi * c2, 33) * c1) & MASK
        if len(block) == 16:
            b = ((rol(b, 31) + a) * 5 + 0x38495ab5) & MASK
    a ^= len(data)
    b ^= len(data)
    a = (a + b) & MASK
    return (final(a) + final((a + b) & MASK)) & MASK


def check(stock, model):
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,47}", model):
        raise ValueError("invalid internal model name")
    candidate = key(model)
    if not candidate or model in stock:
        raise ValueError("reserved model name")
    for name, ident in stock.items():
        if (ident & 0xffffffff) == (candidate & 0xffffffff):
            raise ValueError(f"vehicle or phone ID collides with {name}")
    return candidate


if __name__ == "__main__":
    for name in (CAR["stock_reference"], "blista2", CAR["model"]):
        print(name, f"0x{key(name):016X}")
