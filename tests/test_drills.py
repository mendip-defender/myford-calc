import unittest

from myford_tools.core import drills as dr
from myford_tools.core.threadwires import SERIES


def row(series, size):
    return next(r for r in dr.TAPPING[series] if r.thread.size == size)


class TappingTests(unittest.TestCase):
    def test_every_thread_has_a_drill_and_no_strays(self):
        self.assertEqual(set(dr.TAPPING), set(SERIES))
        for s, rows in dr.TAPPING.items():
            self.assertEqual(len(rows), len(SERIES[s]))
            self.assertEqual(len(dr._TAPPING[s]), len(rows))

    def test_thread_depth_is_sensible(self):
        for s, rows in dr.TAPPING.items():
            for r in rows:
                with self.subTest(series=s, size=r.size):
                    self.assertTrue(68 <= r.percent(r.drill) <= 88, r.percent(r.drill))
                    self.assertGreaterEqual(r.easy_drill, r.drill)
                    self.assertGreaterEqual(r.percent(r.easy_drill), 59.9)
                    self.assertIn(r.drill, dr.METRIC_DRILLS)

    def test_drill_clears_the_basic_core(self):
        # The hole must be larger than the male thread's core.
        for s, rows in dr.TAPPING.items():
            for r in rows:
                t = r.thread
                core = (t.major - 2 * t.form.pd_depth * t.pitch) * (25.4 if t.unit == "in" else 1)
                self.assertGreater(r.drill, core)

    def test_known_values(self):
        self.assertAlmostEqual(row("Metric coarse", "M6").percent(5.0), 76.98, places=2)
        self.assertEqual(row("BA", "2BA").drill, 4.0)
        self.assertEqual(row("BSW", "1/4").inch_drill[0], "No. 7")
        self.assertEqual(row("UNC", "1/2").inch_drill[0], "27/64 in")


class DrillSizeTests(unittest.TestCase):
    def test_parse(self):
        for text, mm in (("6.8", 6.8), ("1/4", 6.35), ("1-1/8", 28.575), ("1 1/8", 28.575), ("#21", 4.0386),
                         ("No. 7", 5.1054), ("no7", 5.1054), ("f", 6.5278), ("1/4 in", 6.35), ('1/4"', 6.35),
                         ("0.25in", 6.35), ("6mm", 6.0)):
            self.assertAlmostEqual(dr.parse_drill(text), mm, msg=text)
        self.assertAlmostEqual(dr.parse_drill("0.25", "in"), 6.35)

    def test_parse_rejects(self):
        for text in ("", "0", "abc", "-3", "1/0", "#0", "#61", "nan", "inf"):
            with self.assertRaises(ValueError, msg=text):
                dr.parse_drill(text)

    def test_gauge_tables_run_in_order(self):
        self.assertEqual(len(dr._NUMBER), 60)
        self.assertEqual(list(dr._NUMBER), sorted(dr._NUMBER, reverse=True))
        self.assertEqual(list(dr._LETTER.values()), sorted(dr._LETTER.values()))


class CentreDrillTests(unittest.TestCase):
    def test_choice(self):
        bs, din = dr.CENTRE_DRILLS
        for d, name in ((2.5, "BS1"), (5.0, "BS1"), (6.8, "BS2"), (8.5, "BS3"), (12.0, "BS4"), (17.5, "BS5")):
            self.assertEqual(dr.recommend_centre(bs, d).name, name)
        self.assertEqual(dr.recommend_centre(din, 10).pilot, 2)
        self.assertIsNone(dr.recommend_centre(bs, 1.0))
        self.assertIsNone(dr.recommend_centre(bs, 60))

    def test_no_gaps_and_best_always_fits(self):
        for std, lst in dr.CENTRE_DRILLS.items():
            d = lst[0].min_drill
            while d <= lst[-1].max_drill:
                c = dr.recommend_centre(std, d)
                self.assertIsNotNone(c, (std, d))
                self.assertEqual(c.fit(d), "Yes")
                lo, hi = dr.drill_range(std, c)
                self.assertTrue(lo <= d <= hi)
                # The cone is wider than the web and pilot, and is drilled away.
                self.assertTrue(max(dr.WEB * d, c.pilot) < c.max_cone(d) < d)
                d += 0.05


if __name__ == "__main__":
    unittest.main()
