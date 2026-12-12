"""Packing (shim) thickness to offset work in a self-centring 3-jaw chuck.

A packing piece of thickness S under one jaw moves the work's centre a distance e away from that
jaw, so the spindle axis, and the hole you bore, ends up e from the work's centre towards the
packed jaw.

Main formula: Marvin Klotz, which allows for the width w of the jaw contact face:

    S = 1.5 e - r + 0.5 sqrt(4 r^2 - 3 e^2 + 2 e w sqrt(3) - w^2)

where r is the work radius. Derivation: with the chuck axis at the origin, the packed jaw on +x and
the work centre at (-e, 0), the work's centre sits e sqrt(3)/2 to one side of each plain jaw's
centreline. When that is more than half the jaw width (w < e sqrt(3)), the work bears on the edge
of each plain jaw's face. The edge is at radius r_j and w/2 off the centreline, so
(r_j - e/2)^2 + (w/2 - e sqrt(3)/2)^2 = r^2. The packed jaw face sits at r - e, so S = r_j - r + e,
which expands to the formula above.

When w >= e sqrt(3), the work bears on the flat of all three jaws, and the packing is exactly
1.5 e (Klotz's formula gives the same value at w = e sqrt(3)).

With w = 0 the formula becomes Machinery's Handbook's point-contact formula
S = 1.5 e - D/2 + sqrt(D^2 - 3 e^2)/2.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

SQRT3 = math.sqrt(3.0)


def _check(diameter: float, offset: float, jaw_width: float) -> None:
    if diameter <= 0:
        raise ValueError("Work diameter must be greater than zero")
    if offset < 0:
        raise ValueError("Offset cannot be negative")
    if jaw_width < 0:
        raise ValueError("Jaw width cannot be negative")


def klotz(diameter: float, offset: float, jaw_width: float) -> float:
    """Packing by Marvin Klotz's formula, limited to 1.5 e where the work bears on the jaw flats."""
    _check(diameter, offset, jaw_width)
    r, e, w = diameter / 2, offset, jaw_width
    if w >= e * SQRT3:
        return 1.5 * e
    inner = 4 * r * r - 3 * e * e + 2 * e * w * SQRT3 - w * w
    if inner < 0:
        raise ValueError("Offset too large for this diameter")
    return 1.5 * e - r + 0.5 * math.sqrt(inner)


def machinerys_handbook(diameter: float, offset: float) -> float:
    return klotz(diameter, offset, 0.0)


def bears_on_edges(offset: float, jaw_width: float) -> bool:
    return jaw_width < offset * SQRT3


@dataclass
class ShimResult:
    diameter: float
    offset: float
    jaw_width: float
    shim_klotz: float
    shim_point: float     # Machinery's Handbook, w = 0
    shim_rule: float      # 1.5 x offset

    @property
    def on_edges(self) -> bool:
        return bears_on_edges(self.offset, self.jaw_width)

    @property
    def dti_reading(self) -> float:
        """Total indicator reading on the work's outside diameter over one turn."""
        return 2.0 * self.offset


def max_offset(diameter: float) -> float:
    """Point-contact limit; in practice stay far below it."""
    return diameter / SQRT3


def shim_for_offset(diameter: float, offset: float, jaw_width: float = 0.0) -> ShimResult:
    _check(diameter, offset, jaw_width)
    if offset >= diameter / 2:
        raise ValueError(f"Offset must be less than the work radius ({diameter / 2:g})")
    k = klotz(diameter, offset, jaw_width)
    try:
        p = machinerys_handbook(diameter, offset)
    except ValueError:
        p = float("nan")
    return ShimResult(diameter, offset, jaw_width, k, p, 1.5 * offset)


def offset_for_shim(diameter: float, shim: float, jaw_width: float = 0.0) -> float:
    """Offset produced by a packing piece (inverse of Klotz's formula), by bisection."""
    if diameter <= 0 or shim < 0:
        raise ValueError("Diameter must be above zero and packing not negative")
    lo, hi = 0.0, diameter / 2 * (1 - 1e-9)

    def f(e):
        try:
            return klotz(diameter, e, jaw_width)
        except ValueError:
            return float("inf")

    if f(hi) < shim:
        raise ValueError("That packing is too thick for this diameter")
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) < shim:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def plain_jaw_radius(diameter: float, offset: float, jaw_width: float) -> float:
    """Radius of the plain jaws' faces from the chuck axis."""
    r, e, w = diameter / 2, offset, jaw_width
    if w >= e * SQRT3:
        return r + e / 2
    return e / 2 + math.sqrt(r * r - (w / 2 - e * SQRT3 / 2) ** 2)


def contact_points(diameter: float, offset: float, jaw_width: float = 0.0):
    """Chuck axis at (0, 0), packed jaw on +x. Returns the work centre, the radius of the plain
    jaws' faces and the radius of the packing's face."""
    return (-offset, 0.0), plain_jaw_radius(diameter, offset, jaw_width), diameter / 2 - offset
