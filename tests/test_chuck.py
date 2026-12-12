import math
import unittest

from myford_tools.core.chuck import (klotz, machinerys_handbook, offset_for_shim, plain_jaw_radius,
                                     shim_for_offset)


def _dist_point_segment(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def simulated_packing(d, e, w):
    """Independent check: move the plain jaws (flat faces of width w at 120 and 240 degrees) in
    until they just touch the offset work, then measure the gap at the packed jaw."""
    r = d / 2
    cx, cy = -e, 0.0

    def touches(rj):
        for ang in (120, 240):
            a = math.radians(ang)
            ux, uy = math.cos(a), math.sin(a)
            vx, vy = -uy, ux
            ax, ay = rj * ux - w / 2 * vx, rj * uy - w / 2 * vy
            bx, by = rj * ux + w / 2 * vx, rj * uy + w / 2 * vy
            if w == 0:
                dist = math.hypot(ax - cx, ay - cy)
            else:
                dist = _dist_point_segment(cx, cy, ax, ay, bx, by)
            if dist < r:
                return True
        return False

    lo, hi = 0.0, 10 * d
    for _ in range(200):
        mid = (lo + hi) / 2
        if touches(mid):
            lo = mid
        else:
            hi = mid
    rj = hi
    return rj - (r - e)


class ChuckShimTests(unittest.TestCase):
    def test_zero_offset_needs_no_packing(self):
        self.assertAlmostEqual(klotz(50, 0, 10), 0)

    def test_matches_klotz_formula_text(self):
        # Packing = 1.5e - r + 0.5 sqrt(4r^2 - 3e^2 + 2ew sqrt3 - w^2), edge-contact case
        d, e, w = 50.0, 5.0, 6.0
        r = d / 2
        expected = 1.5 * e - r + 0.5 * math.sqrt(4 * r * r - 3 * e * e + 2 * e * w * math.sqrt(3) - w * w)
        self.assertAlmostEqual(klotz(d, e, w), expected, places=12)

    def test_zero_width_is_machinerys_handbook(self):
        self.assertAlmostEqual(machinerys_handbook(50, 5), 7.5 - 25 + math.sqrt(2425) / 2, places=9)

    def test_wide_jaws_give_exactly_one_and_a_half(self):
        self.assertAlmostEqual(klotz(50, 3, 10), 4.5)          # 10 > 3 sqrt3 = 5.196
        # Continuous at the changeover width
        self.assertAlmostEqual(klotz(50, 3, 3 * math.sqrt(3)), 4.5)

    def test_independent_geometry_check(self):
        for d, e, w in ((50, 3, 0), (50, 3, 2), (50, 3, 5), (50, 3, 8), (25.4, 6, 4), (40, 10, 12), (20, 4, 1)):
            with self.subTest(d=d, e=e, w=w):
                self.assertAlmostEqual(klotz(d, e, w), simulated_packing(d, e, w), places=6)

    def test_inverse(self):
        s = klotz(25.4, 1.2, 1.0)
        self.assertAlmostEqual(offset_for_shim(25.4, s, 1.0), 1.2, places=9)

    def test_result_fields(self):
        res = shim_for_offset(50, 5, 6)
        self.assertTrue(res.on_edges)
        self.assertLess(res.shim_point, res.shim_klotz)
        self.assertLess(res.shim_klotz, res.shim_rule)
        self.assertAlmostEqual(res.dti_reading, 10)

    def test_plain_jaw_radius(self):
        self.assertAlmostEqual(plain_jaw_radius(50, 3, 10), 25 + 1.5)

    def test_limits(self):
        with self.assertRaises(ValueError):
            shim_for_offset(10, 6, 0)
        with self.assertRaises(ValueError):
            shim_for_offset(0, 1, 0)


if __name__ == "__main__":
    unittest.main()
