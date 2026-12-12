"""Standard thread series used by the screwcutting tool.

Unified (ASME B1.1) coarse and fine pitches, and ISO metric (ISO 261) coarse and
fine pitches, for the sizes a Myford 7-series is likely to cut.
"""

from __future__ import annotations

from dataclasses import dataclass

MM_PER_INCH = 25.4


@dataclass(frozen=True)
class ThreadSpec:
    series: str
    size: str
    tpi: float | None = None      # Unified / imperial
    pitch_mm: float | None = None  # metric

    @property
    def is_metric(self) -> bool:
        return self.pitch_mm is not None

    @property
    def pitch_in(self) -> float:
        return self.pitch_mm / MM_PER_INCH if self.is_metric else 1.0 / self.tpi

    @property
    def label(self) -> str:
        if self.is_metric:
            return f"{self.size} x {self.pitch_mm:g}"
        return f"{self.size}-{self.tpi:g} {self.series}"


_UNC = [("#4", 40), ("#6", 32), ("#8", 32), ("#10", 24), ("#12", 24), ("1/4", 20), ("5/16", 18),
        ("3/8", 16), ("7/16", 14), ("1/2", 13), ("9/16", 12), ("5/8", 11), ("3/4", 10), ("7/8", 9),
        ("1", 8), ("1-1/8", 7), ("1-1/4", 7), ("1-3/8", 6), ("1-1/2", 6)]
_UNF = [("#4", 48), ("#6", 40), ("#8", 36), ("#10", 32), ("#12", 28), ("1/4", 28), ("5/16", 24),
        ("3/8", 24), ("7/16", 20), ("1/2", 20), ("9/16", 18), ("5/8", 18), ("3/4", 16), ("7/8", 14),
        ("1", 12), ("1-1/8", 12), ("1-1/4", 12), ("1-3/8", 12), ("1-1/2", 12)]
_M_COARSE = [("M2", 0.4), ("M2.5", 0.45), ("M3", 0.5), ("M4", 0.7), ("M5", 0.8), ("M6", 1.0),
             ("M8", 1.25), ("M10", 1.5), ("M12", 1.75), ("M14", 2.0), ("M16", 2.0), ("M20", 2.5),
             ("M24", 3.0), ("M30", 3.5), ("M36", 4.0)]
_M_FINE = [("M8", 1.0), ("M10", 1.25), ("M10", 1.0), ("M12", 1.5), ("M12", 1.25), ("M14", 1.5),
           ("M16", 1.5), ("M18", 1.5), ("M20", 1.5), ("M22", 1.5), ("M24", 2.0), ("M27", 2.0),
           ("M30", 2.0)]

UNIFIED: list[ThreadSpec] = (
    [ThreadSpec("UNC", s, tpi=t) for s, t in _UNC] + [ThreadSpec("UNF", s, tpi=t) for s, t in _UNF]
)
METRIC: list[ThreadSpec] = (
    [ThreadSpec("Metric coarse", s, pitch_mm=p) for s, p in _M_COARSE]
    + [ThreadSpec("Metric fine", s, pitch_mm=p) for s, p in _M_FINE]
)


def custom_tpi(tpi: float) -> ThreadSpec:
    return ThreadSpec("Custom", "Custom", tpi=tpi)


def custom_pitch(mm: float) -> ThreadSpec:
    return ThreadSpec("Custom", "Custom", pitch_mm=mm)
