"""Induction motor speed versus supply frequency.

A Myford is normally driven by a 4-pole single or three phase induction motor.
Its nameplate gives a rated speed at a rated frequency, e.g. 1425 rpm at 50 Hz
(UK) or roughly 1725 rpm at 60 Hz (North America).

Two correction methods are offered:

* ``slip``: the motor runs at synchronous speed (120 x f / poles) less a slip.
  The slip in rpm is taken from the nameplate and held constant. This is how
  an induction motor on a VFD in V/f mode behaves under a steady load, and
  it is the more accurate of the two (1425 rpm @ 50 Hz -> 1725 rpm @ 60 Hz).
* ``proportional``: speed is scaled in proportion to frequency
  (1425 rpm @ 50 Hz -> 1710 rpm @ 60 Hz). Simple, and what many VFD displays
  show.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict

METHOD_SLIP = "slip"
METHOD_PROPORTIONAL = "proportional"
METHODS = {
    METHOD_SLIP: "Slip-compensated (recommended)",
    METHOD_PROPORTIONAL: "Proportional to frequency",
}


def synchronous_rpm(hz: float, poles: int) -> float:
    return 120.0 * hz / poles


def infer_poles(rated_rpm: float, rated_hz: float) -> int:
    """Smallest even pole count whose synchronous speed is above the rated speed."""
    if rated_rpm <= 0 or rated_hz <= 0:
        raise ValueError("Rated speed and frequency must be positive")
    poles = 2
    while synchronous_rpm(rated_hz, poles) > rated_rpm * 1.15 and poles < 24:
        poles += 2
    # Step back if we went past it (rated speed must be below synchronous).
    while poles > 2 and synchronous_rpm(rated_hz, poles) <= rated_rpm:
        poles -= 2
    return poles


@dataclass
class Motor:
    rated_rpm: float = 1425.0
    rated_hz: float = 50.0
    poles: int = 4

    def validate(self) -> None:
        if self.rated_rpm <= 0:
            raise ValueError("Motor rated speed must be greater than zero")
        if self.rated_hz <= 0:
            raise ValueError("Motor rated frequency must be greater than zero")
        if self.poles < 2 or self.poles % 2:
            raise ValueError("Pole count must be an even number, 2 or more")
        if self.rated_rpm >= synchronous_rpm(self.rated_hz, self.poles):
            raise ValueError(
                f"A {self.poles}-pole motor at {self.rated_hz:g} Hz cannot exceed "
                f"{synchronous_rpm(self.rated_hz, self.poles):g} rpm. "
                "Check the pole count or rated speed."
            )

    @property
    def slip_rpm(self) -> float:
        return synchronous_rpm(self.rated_hz, self.poles) - self.rated_rpm

    def speed_at(self, hz: float, method: str = METHOD_SLIP) -> float:
        """Motor shaft speed (rpm) when supplied at ``hz``."""
        if hz <= 0:
            raise ValueError("Supply frequency must be greater than zero")
        if method == METHOD_PROPORTIONAL:
            return self.rated_rpm * hz / self.rated_hz
        if method == METHOD_SLIP:
            return max(synchronous_rpm(hz, self.poles) - self.slip_rpm, 0.0)
        raise ValueError(f"Unknown correction method: {method}")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Motor":
        return cls(
            rated_rpm=float(d["rated_rpm"]),
            rated_hz=float(d["rated_hz"]),
            poles=int(d.get("poles", 4)),
        )
