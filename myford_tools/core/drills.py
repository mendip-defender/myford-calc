"""Tapping drills for each thread series, and centre drills to suit a twist drill.

Tapping drills
--------------
The standard metric drill for each thread is transcribed from published charts:

* ISO metric, UNC, UNF: AIMS Industrial and Misumi tap drill charts, Dyson Centre (Cambridge) charts.
* BA, BSF: Dyson Centre charts. BSW, BSF: Engineers Edge (after BS 1157). BSP: GT Sparkplugs, Fractory.
* ME: chosen here for about 75 to 85% thread. The published figures for several 40 TPI sizes give
  over 90%, which is hard on a small tap.

Where charts differ slightly, the figure nearest 75 to 85% thread is used. Thread depth is

    % = 100 (major dia - drill) / (2 x basic thread depth)

with depth 0.6495P for 60 degree threads, 0.6403P for Whitworth and 0.6P for BA.

Centre drills
-------------
Sizes are BS 328 and DIN 333 / ISO 866 form A. No standard says which one to use before a given
twist drill, so this is a rule of thumb: a twist drill does not cut at the chisel edge across its
web, so its tip should drop into the centre drill's pilot hole. The web is taken as 0.2 x diameter,
which is on the thick side for jobber drills. The pilot must also be well under the drill size, so
that the finished hole is not oversize at the mouth.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

from .threadwires import SERIES, WireThread

MM = 25.4

# Standard tapping drill in mm, keyed like threadwires.SERIES; same order as the threads there.
_TAPPING: dict[str, dict[str, float]] = {
    "Metric coarse": {
        "M2 x 0.4": 1.6, "M2.5 x 0.45": 2.05, "M3 x 0.5": 2.5, "M4 x 0.7": 3.3, "M5 x 0.8": 4.2,
        "M6 x 1": 5.0, "M8 x 1.25": 6.8, "M10 x 1.5": 8.5, "M12 x 1.75": 10.2, "M14 x 2": 12.0,
        "M16 x 2": 14.0, "M20 x 2.5": 17.5, "M24 x 3": 21.0, "M30 x 3.5": 26.5, "M36 x 4": 32.0},
    "Metric fine": {
        "M8 x 1": 7.0, "M10 x 1.25": 8.8, "M10 x 1": 9.0, "M12 x 1.5": 10.5, "M12 x 1.25": 10.8,
        "M14 x 1.5": 12.5, "M16 x 1.5": 14.5, "M18 x 1.5": 16.5, "M20 x 1.5": 18.5, "M22 x 1.5": 20.5,
        "M24 x 2": 22.0, "M27 x 2": 25.0, "M30 x 2": 28.0},
    "UNC": {
        "#4": 2.25, "#6": 2.75, "#8": 3.4, "#10": 3.8, "#12": 4.5, "1/4": 5.1, "5/16": 6.6, "3/8": 8.0,
        "7/16": 9.4, "1/2": 10.8, "9/16": 12.2, "5/8": 13.5, "3/4": 16.5, "7/8": 19.5, "1": 22.25,
        "1-1/8": 25.0, "1-1/4": 28.0, "1-3/8": 30.75, "1-1/2": 34.0},
    "UNF": {
        "#4": 2.35, "#6": 2.9, "#8": 3.5, "#10": 4.1, "#12": 4.6, "1/4": 5.5, "5/16": 6.9, "3/8": 8.5,
        "7/16": 9.9, "1/2": 11.5, "9/16": 12.9, "5/8": 14.5, "3/4": 17.5, "7/8": 20.5, "1": 23.25,
        "1-1/8": 26.5, "1-1/4": 29.5, "1-3/8": 32.75, "1-1/2": 36.0},
    "BA": {
        "0BA": 5.1, "1BA": 4.5, "2BA": 4.0, "3BA": 3.4, "4BA": 3.0, "5BA": 2.65, "6BA": 2.3, "7BA": 2.05,
        "8BA": 1.8, "9BA": 1.55, "10BA": 1.4},
    "BSW": {
        "1/8": 2.55, "3/16": 3.7, "1/4": 5.1, "5/16": 6.5, "3/8": 7.9, "7/16": 9.3, "1/2": 10.5,
        "9/16": 12.1, "5/8": 13.5, "3/4": 16.25, "7/8": 19.25, "1": 22.0},
    "BSF": {
        "3/16": 4.0, "7/32": 4.6, "1/4": 5.3, "9/32": 6.1, "5/16": 6.8, "3/8": 8.3, "7/16": 9.7,
        "1/2": 11.1, "9/16": 12.7, "5/8": 14.0, "3/4": 16.75, "7/8": 19.75, "1": 22.75},
    "ME 32 TPI": {
        "1/8": 2.35, "5/32": 3.2, "3/16": 4.0, "7/32": 4.8, "1/4": 5.5, "9/32": 6.3, "5/16": 7.1,
        "3/8": 8.7, "7/16": 10.3, "1/2": 11.9},
    "ME 40 TPI": {
        "1/8": 2.55, "5/32": 3.3, "3/16": 4.1, "7/32": 4.9, "1/4": 5.7, "9/32": 6.5, "5/16": 7.3,
        "3/8": 8.9},
    "BSP (G)": {
        "1/8": 8.8, "1/4": 11.8, "3/8": 15.25, "1/2": 19.0, "5/8": 21.0, "3/4": 24.5, "1": 30.75},
}

# ---- drill sizes ---------------------------------------------------------------------------
_NUMBER = (  # No. 1 to No. 60, inches
    .2280, .2210, .2130, .2090, .2055, .2040, .2010, .1990, .1960, .1935, .1910, .1890, .1850, .1820, .1800,
    .1770, .1730, .1695, .1660, .1610, .1590, .1570, .1540, .1520, .1495, .1470, .1440, .1405, .1360, .1285,
    .1200, .1160, .1130, .1110, .1100, .1065, .1040, .1015, .0995, .0980, .0960, .0935, .0890, .0860, .0820,
    .0810, .0785, .0760, .0730, .0700, .0670, .0635, .0595, .0550, .0520, .0465, .0430, .0420, .0410, .0400)
_LETTER = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    .234, .238, .242, .246, .250, .257, .261, .266, .272, .277, .281, .290, .295, .302, .316, .323, .332,
    .339, .348, .358, .368, .377, .386, .397, .404, .413)))


def _frac_label(sixty_fourths: int) -> str:
    whole, rest = divmod(sixty_fourths, 64)
    f = Fraction(rest, 64)
    if not rest:
        return f"{whole} in"
    return (f"{whole}-" if whole else "") + f"{f.numerator}/{f.denominator} in"


# Fractions first, so they win a tie (1/4 in rather than letter E).
INCH_DRILLS: list[tuple[str, float]] = (
    [(_frac_label(n), n / 64 * MM) for n in range(2, 97)]
    + [(f"No. {i}", d * MM) for i, d in enumerate(_NUMBER, 1)]
    + [(f"Letter {k}", d * MM) for k, d in _LETTER.items()])


def _metric_drills() -> list[float]:
    out = [round(1 + 0.05 * i, 2) for i in range(40)]           # 1.00 to 2.95
    out += [round(3 + 0.1 * i, 1) for i in range(100)]          # 3.0 to 12.9
    out += [13 + 0.25 * i for i in range(101)]                  # 13 to 38
    return out


METRIC_DRILLS = _metric_drills()


def parse_drill(text: str, unit: str = "mm") -> float:
    """Drill diameter in mm from '6.8', '1/4', '1-1/8', 'No. 21', '#21' or 'F'.

    ``unit`` only applies to plain numbers; fractions, numbers and letters are inch drills.
    """
    s = text.strip().lower().replace('"', "").replace("letter", "").strip()
    if s.endswith("mm"):
        s, unit = s[:-2].strip(), "mm"
    elif s.endswith("in"):
        s, unit = s[:-2].strip(), "in"
    m = re.fullmatch(r"(?:#|no\.?)\s*(\d+)", s)
    if m:
        n = int(m.group(1))
        if not 1 <= n <= len(_NUMBER):
            raise ValueError("Number drills run from No. 1 to No. 60.")
        return _NUMBER[n - 1] * MM
    if s.upper() in _LETTER:
        return _LETTER[s.upper()] * MM
    m = re.fullmatch(r"(?:(\d+)[\s-]+)?(\d+)/(\d+)", s)
    if m:
        if int(m.group(3)) == 0:
            raise ValueError("Check the drill size.")
        d = (int(m.group(1) or 0) + int(m.group(2)) / int(m.group(3))) * MM
    elif re.fullmatch(r"\d*\.?\d+|\d+\.", s):
        d = float(s) * (MM if unit == "in" else 1)
    else:
        raise ValueError("Enter a size such as 6.8, 1/4, No. 21 or F.")
    if d <= 0:
        raise ValueError("The drill size must be more than zero.")
    return d


# ---- tapping drills ------------------------------------------------------------------------
@dataclass(frozen=True)
class TappingRow:
    thread: WireThread
    drill: float                        # standard tapping drill, mm
    inch_drill: tuple[str, float] | None  # nearest number / letter / fraction drill, mm
    easy_drill: float                   # larger drill for tough material, mm

    @property
    def size(self) -> str:
        t = self.thread
        return f"{t.size} x {t.pitch:g}" if t.unit == "mm" else f"{t.size} x {1 / t.pitch:g} TPI"

    def percent(self, drill_mm: float) -> float:
        return thread_percent(self.thread, drill_mm)


def thread_percent(t: WireThread, drill_mm: float) -> float:
    k = MM if t.unit == "in" else 1.0
    return 100 * (t.major * k - drill_mm) / (2 * t.form.pd_depth * t.pitch * k)


def _row(series: str, t: WireThread) -> TappingRow:
    key = f"{t.size} x {t.pitch:g}" if series.startswith("Metric") else t.size
    drill = _TAPPING[series][key]
    usable = [d for d in INCH_DRILLS if 60 <= thread_percent(t, d[1]) <= 88]
    inch = min(usable, key=lambda d: abs(d[1] - drill), default=None)
    # Largest metric drill that still leaves 60% thread.
    easy = max([d for d in METRIC_DRILLS if d > drill and thread_percent(t, d) >= 60], default=drill)
    return TappingRow(t, drill, inch, easy)


TAPPING: dict[str, list[TappingRow]] = {s: [_row(s, t) for t in SERIES[s]] for s in _TAPPING}


# ---- centre drills -------------------------------------------------------------------------
WEB = 0.2            # web (chisel edge) of a twist drill / its diameter, on the safe side
MAX_PILOT = 0.8      # pilot no bigger than this fraction of the twist drill
BODY_USE = 0.95      # how much of the body diameter the cone can be opened to
MIN_CONE = 0.3       # cone mouth needed to steady the drill when its web is wider than the pilot


@dataclass(frozen=True)
class CentreDrill:
    name: str
    pilot: float   # mm
    body: float    # mm
    pilot_text: str
    body_text: str

    @property
    def max_drill(self) -> float:
        """Largest twist drill whose web still fits in the pilot hole."""
        return self.pilot / WEB

    @property
    def min_drill(self) -> float:
        return self.pilot / MAX_PILOT

    def max_cone(self, drill: float) -> float:
        """Widest cone to cut, so that the drill removes it all."""
        return min(0.9 * drill, BODY_USE * self.body)

    def fit(self, drill: float) -> str:
        if drill < self.min_drill:
            return "Too big"
        if drill <= self.max_drill:
            return "Yes"
        return "Usable" if BODY_USE * self.body >= MIN_CONE * drill else "Too small"


def _bs(name: str, pilot: str, body: str) -> CentreDrill:
    return CentreDrill(name, float(Fraction(pilot)) * MM, float(Fraction(body)) * MM, f"{pilot} in", f"{body} in")


def _din(pilot: float, body: float) -> CentreDrill:
    return CentreDrill(f"{pilot:g} x {body:g}", pilot, body, f"{pilot:g} mm", f"{body:g} mm")


CENTRE_DRILLS: dict[str, list[CentreDrill]] = {
    "British Standard (BS 328)": [
        _bs("BS1", "3/64", "1/8"), _bs("BS2", "1/16", "3/16"), _bs("BS3", "3/32", "1/4"),
        _bs("BS4", "1/8", "5/16"), _bs("BS5", "3/16", "7/16"), _bs("BS5A", "7/32", "1/2"),
        _bs("BS6", "1/4", "5/8"), _bs("BS7", "5/16", "3/4")],
    "Metric (DIN 333 A)": [
        _din(1, 3.15), _din(1.25, 3.15), _din(1.6, 4), _din(2, 5), _din(2.5, 6.3), _din(3.15, 8),
        _din(4, 10), _din(5, 12.5), _din(6.3, 16), _din(8, 20), _din(10, 25)],
}


def recommend_centre(standard: str, drill: float) -> CentreDrill | None:
    """Smallest centre drill whose pilot hole takes the drill's web, or None if out of range."""
    for c in CENTRE_DRILLS[standard]:
        if c.min_drill <= drill <= c.max_drill:
            return c
    return None


def drill_range(standard: str, c: CentreDrill) -> tuple[float, float]:
    """Twist drills (mm) for which ``c`` is the recommended size."""
    lst = CENTRE_DRILLS[standard]
    i = lst.index(c)
    return (c.min_drill if i == 0 else lst[i - 1].max_drill), c.max_drill
