"""Lathe drive-train model and spindle speed calculation.

A Myford drive is modelled as three stages in series:

    motor --(range belt)--> countershaft --(cone belt)--> headstock pulley
                                                          --(back gear)--> spindle

* ``ranges``: the motor-to-countershaft belt positions. The Super 7 has a
  two-step motor pulley giving a Low and a High range; the ML7 has one.
* ``cone_steps``: the countershaft-to-headstock belt positions (step 1 is the
  slowest).
* ``back_gear_ratio``: the reduction when back gear is engaged (e.g. 7.78
  means the spindle turns 7.78 times slower than the headstock pulley).

Every belt stage is a :class:`Pulley`. Its speed ratio (output / input) can be
given directly, or worked out from the driver and driven pulley diameters,
so a user can measure their own pulleys and type the sizes in.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .motor import Motor, METHOD_SLIP


@dataclass
class Pulley:
    """One belt position. ``ratio`` = output speed / input speed."""

    name: str
    ratio: float = 1.0
    driver_dia: Optional[float] = None
    driven_dia: Optional[float] = None

    def effective_ratio(self) -> float:
        if self.driver_dia and self.driven_dia:
            return self.driver_dia / self.driven_dia
        return self.ratio

    def uses_diameters(self) -> bool:
        return bool(self.driver_dia and self.driven_dia)

    def to_dict(self) -> dict:
        d = {"name": self.name, "ratio": self.ratio}
        if self.uses_diameters():
            d["driver_dia"] = self.driver_dia
            d["driven_dia"] = self.driven_dia
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Pulley":
        return cls(
            name=str(d["name"]),
            ratio=float(d.get("ratio", 1.0)),
            driver_dia=float(d["driver_dia"]) if d.get("driver_dia") else None,
            driven_dia=float(d["driven_dia"]) if d.get("driven_dia") else None,
        )


@dataclass
class SpeedResult:
    range_name: str
    cone_name: str
    back_gear: bool
    rpm: float
    recommended: bool = True

    @property
    def setting(self) -> str:
        bg = "Back gear" if self.back_gear else "Direct"
        return f"{self.range_name} / {self.cone_name} / {bg}"


@dataclass
class Machine:
    name: str
    motor: Motor
    ranges: list[Pulley]
    cone_steps: list[Pulley]
    back_gear_ratio: float
    # Combinations the maker advises against, as (range name, cone name) in back gear.
    not_recommended_back_gear: list[tuple[str, str]] = field(default_factory=list)
    notes: str = ""
    sources: list[str] = field(default_factory=list)
    builtin: bool = False

    def validate(self) -> None:
        self.motor.validate()
        if not self.ranges:
            raise ValueError("At least one motor belt range is needed")
        if not self.cone_steps:
            raise ValueError("At least one cone pulley step is needed")
        for p in self.ranges + self.cone_steps:
            if p.effective_ratio() <= 0:
                raise ValueError(f"Ratio for '{p.name}' must be greater than zero")
        if self.back_gear_ratio < 0:
            raise ValueError("Back gear ratio cannot be negative (use 0 for none)")

    @property
    def has_back_gear(self) -> bool:
        return self.back_gear_ratio > 0

    def speeds(self, hz: Optional[float] = None, method: str = METHOD_SLIP) -> list[SpeedResult]:
        """All spindle speeds, slowest first. ``hz`` defaults to the motor's rated frequency."""
        self.validate()
        motor_rpm = self.motor.speed_at(hz if hz else self.motor.rated_hz, method)
        bad = {tuple(x) for x in self.not_recommended_back_gear}
        out: list[SpeedResult] = []
        for r in self.ranges:
            cs_rpm = motor_rpm * r.effective_ratio()
            for c in self.cone_steps:
                pulley_rpm = cs_rpm * c.effective_ratio()
                out.append(SpeedResult(r.name, c.name, False, pulley_rpm))
                if self.has_back_gear:
                    out.append(SpeedResult(
                        r.name, c.name, True, pulley_rpm / self.back_gear_ratio,
                        recommended=(r.name, c.name) not in bad,
                    ))
        out.sort(key=lambda s: s.rpm)
        return out

    # ---- persistence -------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "motor": self.motor.to_dict(),
            "ranges": [p.to_dict() for p in self.ranges],
            "cone_steps": [p.to_dict() for p in self.cone_steps],
            "back_gear_ratio": self.back_gear_ratio,
            "not_recommended_back_gear": [list(x) for x in self.not_recommended_back_gear],
            "notes": self.notes,
            "sources": list(self.sources),
        }

    @classmethod
    def from_dict(cls, d: dict, builtin: bool = False) -> "Machine":
        return cls(
            name=str(d["name"]),
            motor=Motor.from_dict(d["motor"]),
            ranges=[Pulley.from_dict(p) for p in d["ranges"]],
            cone_steps=[Pulley.from_dict(p) for p in d["cone_steps"]],
            back_gear_ratio=float(d.get("back_gear_ratio", 0.0)),
            not_recommended_back_gear=[tuple(x) for x in d.get("not_recommended_back_gear", [])],
            notes=str(d.get("notes", "")),
            sources=list(d.get("sources", [])),
            builtin=builtin,
        )

    def copy(self, name: Optional[str] = None) -> "Machine":
        m = Machine.from_dict(self.to_dict())
        if name:
            m.name = name
        return m


def nearest(results: list[SpeedResult], target_rpm: float, include_not_recommended: bool = False,
            count: int = 3) -> list[SpeedResult]:
    """The ``count`` settings closest to ``target_rpm`` (by ratio, so 10% off is 10% off at any speed)."""
    import math
    pool = [r for r in results if r.rpm > 0 and (r.recommended or include_not_recommended)]
    if target_rpm <= 0:
        return []
    return sorted(pool, key=lambda r: abs(math.log(r.rpm / target_rpm)))[:count]
