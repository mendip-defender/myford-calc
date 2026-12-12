import unittest

from myford_tools.core.charts import CHARTS, IMPERIAL_LEADSCREW, METRIC_LEADSCREW


class ChartTests(unittest.TestCase):
    """Every row on both Myford plates must cut the pitch printed on it."""

    def test_every_row_cuts_its_stated_pitch(self):
        for chart in CHARTS:
            for row in chart.rows:
                cut = row.train.ratio * chart.leadscrew_pitch_in
                with self.subTest(chart=chart.leadscrew_label, row=row.label):
                    if row.kind == "feed":
                        # Feeds are printed to 4 decimal places.
                        self.assertLess(abs(cut - row.pitch_in), 0.00005)
                    else:
                        self.assertLess(abs(cut / row.pitch_in - 1), 0.0005)

    def test_8tpi_is_one_to_one(self):
        row = next(r for r in IMPERIAL_LEADSCREW.rows if r.label == "8 TPI")
        self.assertEqual((row.train.driver, row.train.leadscrew), (20, 20))

    def test_row_counts(self):
        self.assertEqual(sum(r.kind == "inch" for r in IMPERIAL_LEADSCREW.rows), 33)
        self.assertEqual(sum(r.kind == "feed" for r in IMPERIAL_LEADSCREW.rows), 5)
        self.assertEqual(sum(r.kind == "metric" for r in IMPERIAL_LEADSCREW.rows), 28)
        self.assertEqual(len(METRIC_LEADSCREW.rows), 48)


if __name__ == "__main__":
    unittest.main()
