"""Three-wire measurement of external threads (no rake or compression correction).

For a symmetrical thread of pitch P and half flank angle a, measured over three wires of
diameter W:

    M = E + W (1 + 1/sin a) - (P/2) cot a          (E = pitch diameter)

The best wire touches the flanks exactly on the pitch line:  W_best = P / (2 cos a).

Usable wire range: the wire must stand proud of the thread crest, so the anvils touch the wires,
and must touch the straight part of the flank, not the crest or root rounding:

    W_min:  W (1 / (2 sin a) + 1/2) = H - c_top
    W_max:  W cos^2 a / (2 sin a)   = H - c_flank

where H = (P/2) cot a is the sharp-V height, c_top is how far the actual crest sits below the
sharp V, and c_flank how far below it the straight flank ends. For 60 degree threads this gives
the familiar 0.505P to 1.010P.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

MM_PER_INCH = 25.4


@dataclass(frozen=True)
class ThreadForm:
    name: str
    angle_deg: float          # included flank angle
    pd_depth: float           # (major dia - basic pitch dia) / P
    c_top: float              # crest level below sharp V, as a fraction of P
    c_flank: float            # end of straight flank below sharp V (crest and root), fraction of P

    @property
    def half(self) -> float:
        return math.radians(self.angle_deg / 2)

    def H(self, p: float) -> float:
        return p / 2 / math.tan(self.half)


_H60 = 0.5 / math.tan(math.radians(30))
# Whitworth: crest/root radius 0.137329P, rounding depth H/6.
_HW = 0.5 / math.tan(math.radians(27.5))
_W_FLANK = 0.137329 * math.cos(math.radians(27.5)) ** 2 / math.sin(math.radians(27.5))
# BA: radius 0.18083P (2P/11), thread depth 0.6P.
_HBA = 0.5 / math.tan(math.radians(23.75))
_BA_FLANK = 0.180829 * math.cos(math.radians(23.75)) ** 2 / math.sin(math.radians(23.75))

FORM_60 = ThreadForm("60° (ISO metric / Unified)", 60.0, 0.649519, _H60 / 8, _H60 / 8)
FORM_WHIT = ThreadForm("55° Whitworth (BSW, BSF, ME, BSP)", 55.0, 0.640327, _HW / 6, _W_FLANK)
FORM_BA = ThreadForm("47.5° BA", 47.5, 0.6, (_HBA - 0.6) / 2, _BA_FLANK)
FORMS = [FORM_60, FORM_WHIT, FORM_BA]


@dataclass(frozen=True)
class WireThread:
    series: str
    size: str
    major: float      # in the thread's own unit
    pitch: float      # in the thread's own unit
    unit: str         # "mm" or "in"
    form: ThreadForm

    @property
    def label(self) -> str:
        if self.unit == "in":
            return f"{self.size} {self.series} ({1 / self.pitch:g} TPI)"
        return f"{self.size} x {self.pitch:g} {self.series}"

    @property
    def basic_pd(self) -> float:
        return self.major - self.form.pd_depth * self.pitch


def best_wire(form: ThreadForm, p: float) -> float:
    return p / (2 * math.cos(form.half))


def wire_limits(form: ThreadForm, p: float) -> tuple[float, float]:
    a = form.half
    H = form.H(p)
    w_min = (H - form.c_top * p) / (1 / (2 * math.sin(a)) + 0.5)
    w_max = (H - form.c_flank * p) / (math.cos(a) ** 2 / (2 * math.sin(a)))
    return w_min, w_max


def over_wires(form: ThreadForm, p: float, pd: float, w: float) -> float:
    a = form.half
    return pd + w * (1 + 1 / math.sin(a)) - p / 2 / math.tan(a)


def pd_from_reading(form: ThreadForm, p: float, m: float, w: float) -> float:
    a = form.half
    return m - w * (1 + 1 / math.sin(a)) + p / 2 / math.tan(a)


@dataclass
class WireChoice:
    wire: float          # thread units
    usable: bool
    contact_offset: float  # how far the contact sits from the pitch line (+ towards crest), thread units

    @property
    def note(self) -> str:
        return "" if self.usable else "Outside usable range"


def assess_wires(form: ThreadForm, p: float, wires: list[float]) -> list[WireChoice]:
    """Each wire you own, best first (closest to the best wire size)."""
    lo, hi = wire_limits(form, p)
    wb = best_wire(form, p)
    a = form.half
    out = []
    for w in wires:
        # Contact height above the sharp-V root is W cos^2 a / (2 sin a); pitch line is at H/2.
        offset = (w - wb) * math.cos(a) ** 2 / (2 * math.sin(a))
        out.append(WireChoice(w, lo <= w <= hi, offset))
    out.sort(key=lambda c: (not c.usable, abs(c.wire - wb)))
    return out


# ---- thread tables -------------------------------------------------------------------------
_BA = [("0BA", 6.0, 1.0), ("1BA", 5.3, 0.9), ("2BA", 4.7, 0.81), ("3BA", 4.1, 0.73), ("4BA", 3.6, 0.66),
       ("5BA", 3.2, 0.59), ("6BA", 2.8, 0.53), ("7BA", 2.5, 0.48), ("8BA", 2.2, 0.43), ("9BA", 1.9, 0.39),
       ("10BA", 1.7, 0.35)]
_BSW = [("1/8", 40), ("3/16", 24), ("1/4", 20), ("5/16", 18), ("3/8", 16), ("7/16", 14), ("1/2", 12),
        ("9/16", 12), ("5/8", 11), ("3/4", 10), ("7/8", 9), ("1", 8)]
_BSF = [("3/16", 32), ("7/32", 28), ("1/4", 26), ("9/32", 26), ("5/16", 22), ("3/8", 20), ("7/16", 18),
        ("1/2", 16), ("9/16", 16), ("5/8", 14), ("3/4", 12), ("7/8", 11), ("1", 10)]
_ME32 = ["1/8", "5/32", "3/16", "7/32", "1/4", "9/32", "5/16", "3/8", "7/16", "1/2"]
_ME40 = ["1/8", "5/32", "3/16", "7/32", "1/4", "9/32", "5/16", "3/8"]
# BSP (parallel, G): size, major diameter in, TPI
_BSP = [("1/8", 0.383, 28), ("1/4", 0.518, 19), ("3/8", 0.656, 19), ("1/2", 0.825, 14), ("5/8", 0.902, 14),
        ("3/4", 1.041, 14), ("1", 1.309, 11)]


def _frac(s: str) -> float:
    if "/" in s:
        n, d = s.split("/")
        return float(n) / float(d)
    return float(s)


def build_series() -> dict[str, list[WireThread]]:
    from .threads import METRIC, UNIFIED
    series: dict[str, list[WireThread]] = {}
    for name in ("Metric coarse", "Metric fine"):
        series[name] = [WireThread(name, t.size, float(t.size[1:]), t.pitch_mm, "mm", FORM_60)
                        for t in METRIC if t.series == name]
    for name in ("UNC", "UNF"):
        lst = []
        for t in UNIFIED:
            if t.series != name:
                continue
            if t.size.startswith("#"):
                major = 0.060 + 0.013 * int(t.size[1:])
            else:
                parts = t.size.split("-")
                major = sum(_frac(x) for x in parts)
            lst.append(WireThread(name, t.size, major, 1 / t.tpi, "in", FORM_60))
        series[name] = lst
    series["BA"] = [WireThread("BA", n, d, p, "mm", FORM_BA) for n, d, p in _BA]
    series["BSW"] = [WireThread("BSW", s, _frac(s), 1 / n, "in", FORM_WHIT) for s, n in _BSW]
    series["BSF"] = [WireThread("BSF", s, _frac(s), 1 / n, "in", FORM_WHIT) for s, n in _BSF]
    series["ME 32 TPI"] = [WireThread("ME", s, _frac(s), 1 / 32, "in", FORM_WHIT) for s in _ME32]
    series["ME 40 TPI"] = [WireThread("ME", s, _frac(s), 1 / 40, "in", FORM_WHIT) for s in _ME40]
    series["BSP (G)"] = [WireThread("BSP", s, d, 1 / n, "in", FORM_WHIT) for s, d, n in _BSP]
    return series


SERIES = build_series()
