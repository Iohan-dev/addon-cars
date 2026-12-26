"""python3 -m unittest test_struts (from this folder, with numpy)."""
import unittest
import numpy as np
import struts as S


class Struts(unittest.TestCase):
    def test_cut_keeps_the_area_and_joins_both_parts(self):
        p = np.array([[0, 0, 0], [0, 1, 0], [0, 1, 1], [0, 0, 1.]]); f = np.array([[0, 1, 2], [0, 2, 3]])
        points, data, low, high, new = S.clip(p, p[:, 1:], f, .3)
        area = lambda faces: np.linalg.norm(np.cross(points[faces[:, 1]]-points[faces[:, 0]], points[faces[:, 2]]-points[faces[:, 0]]), axis=1).sum()/2
        self.assertAlmostEqual(area(low), .3); self.assertAlmostEqual(area(high), .7)
        self.assertLessEqual(points[low][:, :, 1].max(), .3+1e-9); self.assertGreaterEqual(points[high][:, :, 1].min(), .3-1e-9)
        np.testing.assert_allclose(points[:, 1:], data); self.assertEqual(len(new), 3)

    def test_cap_covers_the_cut_and_faces_as_asked(self):
        ring = np.array([[0, .3, 0], [.01, .3, 0], [.01, .3, 1], [0, .3, 1], [.005, .3, 1.02]])
        for up in (True, False):
            p, n, f = S.cap(ring, up); t = p[f]; c = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
            self.assertTrue(((c[:, 1] > 0) == up).all()); self.assertAlmostEqual(np.abs(c[:, 1]).sum()/2, .01+.0001)


if __name__ == "__main__":
    unittest.main()
