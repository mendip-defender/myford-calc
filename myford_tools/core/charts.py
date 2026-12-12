"""Myford screwcutting chart plates, transcribed row by row.

Two plates are included:

* ``IMPERIAL_LEADSCREW``: the standard Myford ML7 / Super 7 "Inch pitches / Metric pitches"
  plate for an 8 TPI leadscrew. Columns: Driver, 1st stud (driven, driver or an idle wheel),
  2nd stud (driven, driver or an idle wheel), Leadscrew. The 8 TPI row is 20T driver to 20T
  leadscrew, which confirms the tumbler stud turns at spindle speed.
* ``METRIC_LEADSCREW``: the plate for metric-leadscrew machines (3 mm pitch). A fixed 25T
  driver feeds A1; A2 is on the same stud as A1 and drives B1; B2 is on the same stud as B1 and
  drives C on the leadscrew. A single number across A1/A2 or B1/B2 is one gear used as an idler.

Each row is checked against its stated pitch in tests/test_charts.py.
"""

from __future__ import annotations

from dataclasses import dataclass

from .changegears import GearTrain, Stud
from .threads import MM_PER_INCH


@dataclass(frozen=True)
class ChartRow:
    label: str          # as printed on the plate
    pitch_in: float     # pitch the plate says this row cuts, inches
    train: GearTrain
    kind: str           # "inch", "feed" or "metric"


@dataclass(frozen=True)
class Chart:
    name: str
    leadscrew_pitch_in: float
    leadscrew_label: str
    position_names: tuple[str, str, str, str]
    rows: tuple[ChartRow, ...]
    gears_needed_note: str = ""
    fixed_driver: int | None = None   # driver gear that cannot be changed on this machine


def _stud(v) -> Stud:
    """(driven, driver) tuple, or an int for an idle wheel."""
    if isinstance(v, tuple):
        return Stud(driven=v[0], driver=v[1])
    return Stud(idler=v)


def _row(kind, label, value, driver, s1, s2, ls):
    p = 1.0 / value if kind == "inch" else (value / MM_PER_INCH if kind == "metric" else value)
    return ChartRow(label, p, GearTrain(driver, ls, _stud(s1), _stud(s2) if s2 is not None else None), kind)


# ---- Plate 1: 8 TPI leadscrew --------------------------------------------------------------
# (TPI or None, feed per rev in inches, driver, 1st stud, 2nd stud, leadscrew)
_INCH = [
    (8, .1250, 20, 75, None, 20),
    (9, .1111, 40, 60, None, 45),
    (10, .1000, 40, 60, None, 50),
    (11, .0909, 40, 60, None, 55),
    (12, .0833, 40, 50, None, 60),
    (14, .0714, 20, 70, None, 35),
    (16, .0625, 20, 70, None, 40),
    (18, .0556, 20, 70, None, 45),
    (19, .0526, 40, (38, 20), 55, 50),
    (20, .0500, 20, 70, None, 50),
    (22, .0455, 20, 70, None, 55),
    (24, .0417, 20, 70, None, 60),
    (25, .0400, 40, (50, 30), 45, 75),
    (26, .0385, 20, 70, None, 65),
    (28, .0357, 30, (35, 20), 50, 60),
    (32, .0313, 30, (40, 20), 55, 60),
    (36, .0278, 30, (45, 20), 55, 60),
    (40, .0250, 30, (50, 20), 55, 60),
    (44, .0227, 20, (55, 30), 50, 60),
    (46, .0217, 20, (46, 30), 45, 75),
    (48, .0208, 20, (60, 35), 45, 70),
    (52, .0192, 20, (50, 25), 55, 65),
    (54, .0185, 20, (45, 20), 55, 60),
    (60, .0167, 20, (50, 25), 55, 75),
    (64, .0156, 35, (40, 20), (60, 30), 70),
    (72, .0139, 25, (50, 30), (45, 20), 60),
    (80, .0125, 25, (50, 35), (70, 30), 75),
    (88, .0114, 30, (40, 25), (55, 20), 75),
    (92, .0109, 20, (46, 30), (50, 20), 60),
    (96, .0104, 30, (40, 20), (60, 25), 75),
    (104, .0096, 20, (50, 30), (60, 25), 65),
    (None, .0087, 20, (55, 30), (60, 25), 65),
    (112, .0089, 25, (50, 30), (60, 20), 70),
    (120, .0083, 20, (50, 30), (60, 25), 75),
    (None, .0058, 20, (55, 25), (60, 20), 65),
    (None, .0043, 20, (60, 25), (65, 20), 75),
    (None, .0037, 20, (65, 25), (70, 20), 75),
    (None, .0018, 12, (65, 20), (70, 20), 75),
]

# (pitch mm, driver, 1st stud, 2nd stud, leadscrew)
_METRIC_ON_INCH = [
    (0.20, 21, (50, 30), (60, 21), 70),
    (0.25, 30, (40, 21), (60, 21), 70),
    (0.30, 21, (60, 45), (50, 21), 70),
    (0.35, 35, (40, 21), (50, 21), 70),
    (0.40, 21, (50, 21), 60, 70),
    (0.45, 45, (40, 21), (50, 21), 70),
    (0.50, 21, (50, 45), (40, 20), 60),
    (0.60, 21, (50, 45), (40, 30), 75),
    (0.70, 21, (50, 21), 60, 40),
    (0.75, 45, (40, 35), (50, 21), 70),
    (0.80, 21, (50, 45), 40, 75),
    (0.90, 45, (25, 21), (40, 21), 70),
    (1.00, 45, (40, 21), 50, 75),
    (1.10, 45, (50, 55), (40, 21), 75),
    (1.20, 45, (25, 30), (50, 21), 60),
    (1.25, 45, (40, 21), 50, 60),
    (1.30, 65, (25, 21), (40, 21), 70),
    (1.40, 45, (25, 35), (50, 21), 60),
    (1.50, 21, (50, 45), 35, 40),
    (1.60, 45, (25, 21), 55, 75),
    (1.75, 45, (20, 35), (50, 21), 60),
    (1.80, 30, (40, 45), (25, 21), 50),
    (2.00, 60, (40, 21), 55, 50),
    (2.25, 45, (40, 60), (40, 21), 50),
    (2.50, 45, (30, 21), 50, 40),
    (2.75, 55, (20, 30), (40, 21), 50),
    (3.00, 45, (25, 21), 60, 40),
    (3.50, 60, (20, 35), (40, 21), 50),
]


def _imperial_rows():
    rows = []
    for tpi, feed, drv, s1, s2, ls in _INCH:
        if tpi:
            rows.append(_row("inch", f"{tpi} TPI", tpi, drv, s1, s2, ls))
        else:
            rows.append(_row("feed", f"Feed {feed:.4f}\"/rev", feed, drv, s1, s2, ls))
    for mm, drv, s1, s2, ls in _METRIC_ON_INCH:
        rows.append(_row("metric", f"{mm:.2f} mm", mm, drv, s1, s2, ls))
    return tuple(rows)


IMPERIAL_LEADSCREW = Chart(
    name="Myford 8 TPI leadscrew (standard UK)",
    leadscrew_pitch_in=1 / 8,
    leadscrew_label="8 TPI",
    position_names=("Driver", "1st stud", "2nd stud", "Leadscrew"),
    rows=_imperial_rows(),
    gears_needed_note="Some rows need wheels outside the standard set: 46T (46 and 92 TPI) and 12T (finest feed).",
)


# ---- Plate 2: 3 mm metric leadscrew --------------------------------------------------------
# (value, A1, A2, B1, B2, C). A1 == A2 or B1 == B2 marks one gear spanning both columns.
_M_MM = [
    (0.10, 60, 21, 70, 20, 75), (0.15, 60, 30, 70, 21, 75), (0.20, 50, 35, 70, 20, 75),
    (0.25, 50, 35, 60, 20, 70), (0.30, 50, 35, 70, 30, 75), (0.35, 50, 35, 60, 30, 75),
    (0.40, 50, 40, 60, 30, 75), (0.45, 50, 45, 60, 30, 75), (0.50, 50, 20, 65, 65, 60),
    (0.60, 50, 30, 45, 45, 75), (0.70, 50, 35, 45, 45, 75), (0.75, 60, 30, 55, 55, 50),
    (0.80, 75, 40, 60, 60, 50), (0.90, 50, 45, 35, 35, 75), (1.00, 60, 40, 45, 45, 50),
    (1.25, 40, 40, 50, 50, 60), (1.50, 60, 30, 65, 65, 25), (1.75, 60, 35, 65, 65, 25),
    (2.00, 60, 40, 65, 65, 25), (2.25, 60, 45, 65, 65, 25), (2.50, 50, 50, 55, 55, 30),
    (2.75, 60, 55, 50, 50, 25), (3.00, 55, 55, 60, 60, 25), (3.50, 60, 70, 50, 50, 25),
]
_M_TPI = [
    (8, 40, 80, 30, 40, 63), (9, 45, 80, 30, 40, 63), (10, 50, 80, 30, 40, 63),
    (11, 55, 80, 30, 40, 63), (12, 45, 60, 30, 40, 63), (14, 45, 60, 35, 40, 63),
    (16, 30, 40, 55, 55, 63), (18, 45, 80, 30, 20, 63), (20, 50, 80, 30, 20, 63),
    (22, 55, 80, 30, 20, 63), (24, 45, 40, 50, 50, 63), (26, 65, 80, 30, 20, 63),
    (28, 70, 80, 30, 20, 63), (30, 75, 80, 30, 20, 63), (32, 60, 40, 50, 50, 63),
    (36, 45, 40, 60, 40, 63), (40, 50, 40, 60, 40, 63), (44, 55, 40, 60, 40, 63),
    (48, 45, 20, 60, 60, 63), (56, 60, 40, 70, 40, 63), (60, 75, 60, 45, 20, 63),
    (64, 60, 20, 60, 60, 63), (72, 45, 25, 75, 40, 63), (80, 50, 40, 60, 20, 63),
]


def _ab(x1, x2) -> Stud:
    return Stud(idler=x1) if x1 == x2 else Stud(driven=x1, driver=x2)


def _metric_rows():
    rows = []
    for mm, a1, a2, b1, b2, c in _M_MM:
        rows.append(ChartRow(f"{mm:.2f} mm", mm / MM_PER_INCH, GearTrain(25, c, _ab(a1, a2), _ab(b1, b2)), "metric"))
    for tpi, a1, a2, b1, b2, c in _M_TPI:
        rows.append(ChartRow(f"{tpi} TPI", 1 / tpi, GearTrain(25, c, _ab(a1, a2), _ab(b1, b2)), "inch"))
    return tuple(rows)


METRIC_LEADSCREW = Chart(
    name="Myford 3 mm metric leadscrew",
    leadscrew_pitch_in=3.0 / MM_PER_INCH,
    leadscrew_label="3 mm pitch",
    position_names=("Fixed 25T", "A1 / A2", "B1 / B2", "C (leadscrew)"),
    rows=_metric_rows(),
    gears_needed_note="Inch threads need the 63T and 80T wheels. The 25T driver is fixed.",
    fixed_driver=25,
)

CHARTS = [IMPERIAL_LEADSCREW, METRIC_LEADSCREW]
