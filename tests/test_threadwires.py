import math
import unittest

from myford_tools.core import threadwires as tw


def find(series, size):
    return next(t for t in tw.SERIES[series] if t.size == size)


class ThreadWireTests(unittest.TestCase):
    def test_best_wire_constants(self):
        self.assertAlmostEqual(tw.best_wire(tw.FORM_60, 1), 0.57735, places=5)
        self.assertAlmostEqual(tw.best_wire(tw.FORM_WHIT, 1), 0.56369, places=5)
        self.assertAlmostEqual(tw.best_wire(tw.FORM_BA, 1), 0.54626, places=5)

    def test_60_degree_limits(self):
        lo, hi = tw.wire_limits(tw.FORM_60, 1)
        self.assertAlmostEqual(lo, 0.505, places=3)
        self.assertAlmostEqual(hi, 1.010, places=3)

    def test_best_wire_always_usable(self):
        for f in tw.FORMS:
            lo, hi = tw.wire_limits(f, 1)
            self.assertLess(lo, tw.best_wire(f, 1))
            self.assertGreater(hi, tw.best_wire(f, 1))

    def test_m8_over_wires(self):
        t = find("Metric coarse", "M8")
        w = tw.best_wire(t.form, t.pitch)
        self.assertAlmostEqual(t.basic_pd, 7.188, places=3)
        self.assertAlmostEqual(tw.over_wires(t.form, t.pitch, t.basic_pd, w), 8.2706, places=3)

    def test_standard_constants(self):
        # Textbook forms: Whitworth M = E + 3.1657W - 0.9605P, BA M = E + 3.4829W - 1.1363P
        for form, kw, kp in ((tw.FORM_WHIT, 3.1657, 0.9605), (tw.FORM_BA, 3.4829, 1.1363), (tw.FORM_60, 3.0, 0.8660)):
            m = tw.over_wires(form, 1.0, 0.0, 1.0)
            self.assertAlmostEqual(m, kw - kp, places=3)

    def test_reading_round_trip(self):
        t = find("BSW", "1/4")
        w = 0.0290
        m = tw.over_wires(t.form, t.pitch, t.basic_pd - 0.001, w)
        self.assertAlmostEqual(tw.pd_from_reading(t.form, t.pitch, m, w), t.basic_pd - 0.001)

    def test_assess_orders_best_first(self):
        res = tw.assess_wires(tw.FORM_60, 1.0, [0.4, 1.2, 0.6, 0.55])
        self.assertEqual(res[0].wire, 0.6)
        self.assertFalse(next(r for r in res if r.wire == 0.4).usable)
        self.assertFalse(next(r for r in res if r.wire == 1.2).usable)

    def test_tables(self):
        self.assertAlmostEqual(find("UNC", "#10").major, 0.19)
        self.assertAlmostEqual(find("BA", "2BA").basic_pd, 4.7 - 0.486)
        self.assertEqual(len(tw.SERIES["BSF"]), 13)


if __name__ == "__main__":
    unittest.main()
