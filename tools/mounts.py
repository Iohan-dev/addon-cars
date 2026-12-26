"""Read-only: how the soft parts of a car (bumpers, mirrors, wings, soft bonnets) are held. Usage: mounts.py CAR...
Per part: number of mounts, the limit of whole mounts at which it comes off, and what each mount starts with (byte +0x14c, times 10/255; 0 means 1)."""
import struct, sys
from anatomy import Map, bodies, joints


def parts(m):
    """[(part, limit, [start of each mount])] from the damage cage: soft bodies +0xf0 (0x168 each), mounts +0x150 (0x150 each)"""
    r = m.ptr(0xa0); names = [n for n, _ in joints(m)]; rows = bodies(m); q = m.ptr(r+0xf0)
    for i in range(m.u("H", r+0xf8)):
        a = q+0x168*i; k = m.u("H", a+0x158); t = m.ptr(a+0x150) if k else 0
        yield names[next(x[6] for x in rows if x[8] == i)], struct.unpack_from("<b", m.v, a+0x160)[0], [m.v[t+0x150*j+0x14c] for j in range(k)]


if __name__ == "__main__":
    for car in sys.argv[1:]:
        print(car+":", "; ".join(f"{n} {len(s)} mounts, limit {lim}, start {'/'.join(f'{x*10/255:.2f}' if x else '1' for x in s)}" for n, lim, s in parts(Map(car)) if s))
