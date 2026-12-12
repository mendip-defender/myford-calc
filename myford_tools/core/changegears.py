"""Change wheel trains for screwcutting from the leadscrew.

Positions follow the Myford chart plate:

    Driver      gear on the tumbler reverse stud (turns at spindle speed)
    1st stud    either an idler, or a compound pair: driven gear + driver gear
    2nd stud    either an idler, or a compound pair: driven gear + driver gear
    Leadscrew   gear on the end of the leadscrew

Idlers only fill the gap and set the direction; they do not change the pitch.
Pitch cut per spindle turn = (driver / leadscrew gear) x product(stud driver / stud driven)
x leadscrew pitch.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional

from .threads import MM_PER_INCH, ThreadSpec

# Standard ML7 / Super 7 change wheel set (lathes.co.uk/myford page 19):
# 2 x 20, 25, 30, 35, 38, 40, 45, 50, 55, 60, 65, 70, 75, plus two 21T for metric.
MYFORD_STANDARD_SET = [20, 20, 21, 21, 25, 30, 35, 38, 40, 45, 50, 55, 60, 65, 70, 75]
LEADSCREW_TPI = 8.0

# Clearance rule of thumb for a compound stud (20 DP gears).
_CLEARANCE_TEETH = 15


@dataclass(frozen=True)
class Stud:
    """One stud on the quadrant: an idler (``idler`` teeth, or 0 for 'any size that meshes'),
    or a compound pair (``driven`` meshes with the gear before, ``driver`` with the gear after)."""

    driven: Optional[int] = None
    driver: Optional[int] = None
    idler: Optional[int] = None

    @property
    def compound(self) -> bool:
        return self.driven is not None

    @property
    def ratio(self) -> float:
        return self.driver / self.driven if self.compound else 1.0

    def gears(self) -> list[int]:
        if self.compound:
            return [self.driven, self.driver]
        return [self.idler] if self.idler else []

    def text(self) -> str:
        if self.compound:
            return f"{self.driven} / {self.driver}"
        return f"idle {self.idler}" if self.idler else "idler"


ANY_IDLER = Stud(idler=0)


@dataclass(frozen=True)
class GearTrain:
    driver: int
    leadscrew: int
    stud1: Stud = ANY_IDLER
    stud2: Optional[Stud] = None

    @property
    def studs(self) -> list[Stud]:
        return [s for s in (self.stud1, self.stud2) if s is not None]

    @property
    def compound(self) -> bool:
        return any(s.compound for s in self.studs)

    @property
    def ratio(self) -> float:
        r = self.driver / self.leadscrew
        for s in self.studs:
            r *= s.ratio
        return r

    @property
    def may_foul(self) -> bool:
        """Rough check that compound gears clear the neighbouring studs."""
        chain = [self.driver]
        for s in self.studs:
            if s.compound:
                chain += [s.driven, s.driver]
        chain.append(self.leadscrew)
        if len(chain) < 4:
            return False
        a, b, c, d = chain[0], chain[1], chain[2], chain[-1]
        return (a + b < c + _CLEARANCE_TEETH) or (c + d < b + _CLEARANCE_TEETH)

    def gears(self) -> list[int]:
        out = [self.driver]
        for s in self.studs:
            out += s.gears()
        return out + [self.leadscrew]

    def describe(self) -> str:
        parts = [f"Driver {self.driver}"] + [f"stud {s.text()}" for s in self.studs] + [f"leadscrew {self.leadscrew}"]
        return " -> ".join(parts)


@dataclass
class TrainResult:
    train: GearTrain
    pitch_in: float      # pitch actually cut, inches
    target_pitch_in: float
    source: str = "Calculated"

    @property
    def error_pct(self) -> float:
        return (self.pitch_in / self.target_pitch_in - 1.0) * 100.0

    @property
    def tpi(self) -> float:
        return 1.0 / self.pitch_in

    @property
    def pitch_mm(self) -> float:
        return self.pitch_in * MM_PER_INCH

    def error_over(self, length_mm: float) -> float:
        """Accumulated lead error (mm) over a thread ``length_mm`` long."""
        return length_mm * (self.pitch_in / self.target_pitch_in - 1.0)


def pitch_in(train: GearTrain, leadscrew_pitch_in: float) -> float:
    return train.ratio * leadscrew_pitch_in


def _fits(gear_set: Counter, gears: list[int]) -> bool:
    need = Counter(gears)
    return all(gear_set[g] >= n for g, n in need.items())


def find_trains(target: ThreadSpec, gear_set: list[int] = MYFORD_STANDARD_SET,
                leadscrew_pitch_in: float = 1.0 / LEADSCREW_TPI,
                max_error_pct: float = 1.0, limit: int = 10,
                allow_compound: bool = True, hide_fouling: bool = False,
                fixed_driver: Optional[int] = None) -> list[TrainResult]:
    """Best simple or single-compound trains for ``target``, most accurate first."""
    if leadscrew_pitch_in <= 0:
        raise ValueError("Leadscrew pitch must be greater than zero")
    stock = Counter(gear_set)
    teeth = sorted(stock)
    target_in = target.pitch_in
    found: dict[GearTrain, TrainResult] = {}
    drivers = [fixed_driver] if fixed_driver else teeth
    if fixed_driver:
        stock[fixed_driver] += 1   # the fixed gear is not one of the change wheels

    def consider(train: GearTrain):
        if hide_fouling and train.may_foul:
            return
        p = pitch_in(train, leadscrew_pitch_in)
        if abs(p / target_in - 1.0) * 100.0 > max_error_pct + 1e-9:
            return
        found[train] = TrainResult(train, p, target_in)

    for a in drivers:
        for d in teeth:
            if _fits(stock, [a, d]):
                consider(GearTrain(a, d))
    if allow_compound:
        for a in drivers:
            for b in teeth:
                for c in teeth:
                    for d in teeth:
                        if _fits(stock, [a, b, c, d]):
                            consider(GearTrain(a, d, Stud(driven=b, driver=c), ANY_IDLER))

    def score(r: TrainResult):
        return (round(abs(r.error_pct), 4), r.train.may_foul, r.train.compound, sum(r.train.gears()))

    out: list[TrainResult] = []
    seen: list[float] = []
    for r in sorted(found.values(), key=score):
        if any(math.isclose(r.train.ratio, s, rel_tol=1e-9) for s in seen):
            continue
        seen.append(r.train.ratio)
        out.append(r)
        if len(out) >= limit:
            break
    return out
