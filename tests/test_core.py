import json
import tempfile
import unittest
from pathlib import Path

from myford_tools.core import changegears as cg
from myford_tools.core.machine import nearest
from myford_tools.core.motor import Motor, METHOD_PROPORTIONAL, METHOD_SLIP, infer_poles
from myford_tools.core.profiles import (ML7_PUBLISHED_1425, SUPER7_PLATE_DIRECT, SUPER7_PLATE_GEARED, ProfileStore,
                                        ml7, super7)
from myford_tools.core.threads import METRIC, UNIFIED, custom_pitch, custom_tpi


class MotorTests(unittest.TestCase):
    def test_rated_speed_returned_at_rated_frequency(self):
        m = Motor(1425, 50, 4)
        self.assertAlmostEqual(m.speed_at(50, METHOD_SLIP), 1425)
        self.assertAlmostEqual(m.speed_at(50, METHOD_PROPORTIONAL), 1425)

    def test_60hz(self):
        m = Motor(1425, 50, 4)
        self.assertAlmostEqual(m.speed_at(60, METHOD_SLIP), 1725)       # 1800 - 75 slip
        self.assertAlmostEqual(m.speed_at(60, METHOD_PROPORTIONAL), 1710)

    def test_vfd_low_frequency(self):
        m = Motor(1425, 50, 4)
        self.assertAlmostEqual(m.speed_at(25, METHOD_SLIP), 675)
        self.assertAlmostEqual(m.speed_at(25, METHOD_PROPORTIONAL), 712.5)

    def test_bad_pole_count_rejected(self):
        with self.assertRaises(ValueError):
            Motor(1425, 50, 6).validate()   # 6-pole sync is 1000 rpm

    def test_infer_poles(self):
        self.assertEqual(infer_poles(1425, 50), 4)
        self.assertEqual(infer_poles(2850, 50), 2)
        self.assertEqual(infer_poles(1725, 60), 4)
        self.assertEqual(infer_poles(950, 50), 6)


class SpeedTests(unittest.TestCase):
    def assertMatchesPublished(self, calc, published, tol=0.02):
        self.assertEqual(len(calc), len(published))
        for c, p in zip(sorted(calc), sorted(published)):
            self.assertLess(abs(c / p - 1), tol, f"{c:.1f} vs published {p}")

    def test_super7_matches_speed_plate(self):
        res = super7().speeds(50)
        self.assertEqual(len(res), 16)
        self.assertMatchesPublished([r.rpm for r in res if not r.back_gear], SUPER7_PLATE_DIRECT, tol=0.015)
        # Geared figures on the plate are rounded to 5 rpm (25, 40), so allow more.
        self.assertMatchesPublished([r.rpm for r in res if r.back_gear and r.recommended],
                                    SUPER7_PLATE_GEARED, tol=0.05)

    def test_super7_not_recommended_are_fast_back_gear(self):
        bad = [r for r in super7().speeds(50) if not r.recommended]
        self.assertEqual(len(bad), 2)
        self.assertTrue(all(r.back_gear and r.cone_name == "Step 4" for r in bad))

    def test_ml7_matches_table(self):
        self.assertMatchesPublished([r.rpm for r in ml7().speeds(50)], ML7_PUBLISHED_1425)

    def test_frequency_scales_every_speed(self):
        base = super7().speeds(50)
        at60 = super7().speeds(60, METHOD_PROPORTIONAL)
        for a, b in zip(base, at60):
            self.assertAlmostEqual(b.rpm / a.rpm, 1.2)

    def test_diameters_override_ratio(self):
        m = super7()
        m.ranges[0].driver_dia, m.ranges[0].driven_dia = 2.0, 4.0
        self.assertAlmostEqual(m.ranges[0].effective_ratio(), 0.5)

    def test_nearest(self):
        best = nearest(super7().speeds(50), 600, count=1)[0]
        self.assertEqual((best.range_name, best.cone_name, best.back_gear), ("High", "Step 2", False))

    def test_round_trip_and_store(self):
        m = super7().copy("My lathe")
        m.motor.rated_rpm = 1440
        with tempfile.TemporaryDirectory() as d:
            store = ProfileStore(Path(d) / "machines.json")
            store.save_user([m])
            loaded = store.load_user()
            self.assertEqual(loaded[0].name, "My lathe")
            self.assertEqual(loaded[0].motor.rated_rpm, 1440)
            self.assertEqual(len(store.all_machines()), 3)
            json.loads((Path(d) / "machines.json").read_text())

    def test_corrupt_store_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "machines.json"
            p.write_text("{not json")
            self.assertEqual(ProfileStore(p).load_user(), [])


class ChangeGearTests(unittest.TestCase):
    def test_8tpi_is_one_to_one(self):
        res = cg.find_trains(custom_tpi(8))
        self.assertAlmostEqual(res[0].error_pct, 0)
        self.assertFalse(res[0].train.compound)
        self.assertEqual(res[0].train.driver, res[0].train.leadscrew)

    def test_every_unified_thread_exact(self):
        for t in UNIFIED:
            res = cg.find_trains(t, max_error_pct=0.001)
            self.assertTrue(res, f"no exact train for {t.label}")

    def test_every_metric_thread_within_one_percent(self):
        # The two 21T wheels give 21 x 21 / ... approximations within 0.02% for most pitches;
        # 0.45 mm (M2.5) is the worst at about 0.8%.
        worst = 0.0
        for t in METRIC:
            res = cg.find_trains(t, max_error_pct=1.0)
            self.assertTrue(res, f"no train for {t.label}")
            worst = max(worst, abs(res[0].error_pct))
        self.assertLess(worst, 1.0)

    def test_metric_m6_is_close(self):
        from myford_tools.core.threads import custom_pitch
        self.assertLess(abs(cg.find_trains(custom_pitch(1.0))[0].error_pct), 0.05)

    def test_pitch_arithmetic(self):
        res = cg.find_trains(custom_pitch(1.0))[0]
        t = res.train
        expected = t.ratio / 8 * 25.4
        self.assertAlmostEqual(res.pitch_mm, expected)

    def test_gear_stock_respected(self):
        for r in cg.find_trains(custom_tpi(40), gear_set=[20, 25, 40, 50, 60], limit=50):
            gears = r.train.gears()
            self.assertEqual(len(gears), len(set(gears)))


if __name__ == "__main__":
    unittest.main()
