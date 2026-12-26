"""python3 -m unittest test_nose_lid (from this folder, with numpy)."""
import unittest
import numpy as np
import nose_lid as L


def skin(n=37):
    """A curved, jittered nose without the exact lines of the outline in it."""
    rng = np.random.default_rng(3)
    x, z = np.meshgrid(np.linspace(-.8, .8, n), np.linspace(-2.1, -1.2, n))
    x[1:-1, 1:-1] += rng.uniform(-.008, .008, (n-2, n-2))
    y = .1-.2*x**2-.1*(z+1.2)**2
    p = np.c_[x.ravel(), y.ravel(), z.ravel()]
    q = np.arange(n*n).reshape(n, n)
    a, b, c, d = q[:-1, :-1].ravel(), q[:-1, 1:].ravel(), q[1:, 1:].ravel(), q[1:, :-1].ravel()
    return p, np.c_[p[:, [0, 2]], np.tile([0, 1, 0], (len(p), 1))], np.r_[np.c_[a, c, b], np.c_[a, d, c]]


def area(p, f):
    t = p[f]
    return np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1).sum()/2


class NoseLid(unittest.TestCase):
    def setUp(self):
        self.ring = L.outline()
        self.p, self.d, self.f = skin()
        self.points, self.data, self.body, self.lid = L.carve(self.p, self.d, self.f, self.ring)

    def test_nothing_is_lost_and_the_cut_follows_the_outline(self):
        self.assertAlmostEqual(area(self.points, self.body)+area(self.points, self.lid), area(self.p, self.f), places=9)
        loop = L.border(self.points, self.lid)
        self.assertLess(np.abs(L.depth(loop[:, [0, 2]], self.ring).min(1)).max(), 2e-6)
        ring = self.ring
        plan = lambda q: abs((q[:, 0]*np.roll(q[:, 1], -1)-np.roll(q[:, 0], -1)*q[:, 1]).sum()/2)
        self.assertAlmostEqual(plan(loop[:, [0, 2]]), plan(ring), places=5)

    def test_neighbours_stay_joined(self):
        # Open edges of lid and body together are the sheet's own rim: no cracks at the cuts.
        both = np.r_[self.body, self.lid]
        rim = L.border(self.points, both)
        self.assertTrue(((np.abs(np.abs(rim[:, 0])-.8) < 1e-6) | (np.abs(rim[:, 2]+2.1) < 1e-6) | (np.abs(rim[:, 2]+1.2) < 1e-6)).all())

    def test_texture_places_follow_the_surface(self):
        np.testing.assert_allclose(self.data[:, :2], self.points[:, [0, 2]], atol=1e-12)

    def test_gap_and_tub(self):
        moved = L.shrink(self.points, self.data[:, 2:5], self.ring)
        lid = L.kept(moved, self.lid)
        used = np.unique(lid)
        self.assertGreater(L.depth(moved[used][:, [0, 2]], self.ring).min(), L.GAP-1e-4)
        loop = L.border(self.points, self.lid)
        p, n, f = L.tub(loop)
        t = p[f]
        face = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
        self.assertTrue((((np.array([0, -.2, -1.68])-t.mean(1))*face).sum(1) > 0).all())  # seen from inside
        self.assertTrue(((face*n[f[:, 0]]).sum(1) > 0).all())
        lp, ln, lf = L.lid_lining(moved, self.data[:, 2:5], lid, L.border(moved, lid))
        t = lp[lf]
        face = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
        self.assertGreater(((face*ln[lf[:, 0]]).sum(1) > 0).mean(), .99)
        edge = face[np.abs(ln[lf[:, 0], 1]) < .5]
        middle = t.mean(1)[np.abs(ln[lf[:, 0], 1]) < .5]
        self.assertTrue((((middle-[0, 0, -1.68])*edge)[:, [0, 2]].sum(1) > 0).all())  # edge faces out

    def test_a_hole_is_refused(self):
        inside = np.argmin(np.linalg.norm(self.points[self.lid].mean(1)[:, [0, 2]]-[0, -1.68], axis=1))
        with self.assertRaises(ValueError):
            L.border(self.points, np.delete(self.lid, inside, 0))


if __name__ == "__main__":
    unittest.main()
