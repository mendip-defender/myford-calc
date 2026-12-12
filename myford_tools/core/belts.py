"""Where the belts go for a given speed: pulley sizes for drawing, and plain-English steps."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .machine import Machine, Pulley, SpeedResult


@dataclass
class StepPair:
    name: str
    driver_dia: float   # lower shaft (motor or countershaft)
    driven_dia: float   # upper shaft (countershaft or headstock)
    measured: bool      # True when the user entered real diameters


def step_pairs(steps: list[Pulley], nominal: float = 1.0) -> list[StepPair]:
    """Driver/driven diameters for each belt position.

    Uses measured diameters when given; otherwise draws a matched pair of pulleys
    whose diameters multiply to ``nominal`` squared (true for Myford's reversed
    identical cone pulleys) so the picture has the right proportions.
    """
    out = []
    for p in steps:
        if p.uses_diameters():
            out.append(StepPair(p.name, p.driver_dia, p.driven_dia, True))
        else:
            r = math.sqrt(p.effective_ratio())
            out.append(StepPair(p.name, nominal * r, nominal / r, False))
    return out


_ORD = {1: "largest", 2: "2nd largest", 3: "3rd largest", 4: "4th largest", 5: "5th largest"}


def _rank_words(values: list[float], index: int) -> str:
    n = len(values)
    if n == 1:
        return "the only"
    order = sorted(range(n), key=lambda i: -values[i])
    pos = order.index(index) + 1
    if pos == n:
        return "smallest"
    if pos == 1:
        return "largest"
    if pos == n - 1:
        return "2nd smallest"
    return _ORD.get(pos, f"{pos}th largest")


def belt_instructions(machine: Machine, result: SpeedResult) -> list[str]:
    """Numbered, plain-English setup steps for one speed."""
    ranges = step_pairs(machine.ranges)
    cones = step_pairs(machine.cone_steps)
    ri = [p.name for p in machine.ranges].index(result.range_name)
    ci = [p.name for p in machine.cone_steps].index(result.cone_name)

    lines = []
    if len(ranges) > 1:
        motor_word = _rank_words([p.driver_dia for p in ranges], ri)
        cs_word = _rank_words([p.driven_dia for p in ranges], ri)
        lines.append(f"Motor belt ({result.range_name} range): {motor_word} step of the motor pulley "
                     f"to the {cs_word} step of the countershaft pulley.")
    else:
        lines.append("Motor belt: single position, no change needed.")
    cs_word = _rank_words([p.driver_dia for p in cones], ci)
    hs_word = _rank_words([p.driven_dia for p in cones], ci)
    lines.append(f"Headstock belt ({result.cone_name}): {cs_word} step of the countershaft cone "
                 f"to the {hs_word} step of the headstock cone.")
    if result.back_gear:
        lines.append("Back gear IN: release the bull wheel locking pin so the cone pulley turns freely "
                     "on the spindle, then engage the back gear lever.")
    else:
        lines.append("Back gear OUT: disengage the back gear lever, then lock the cone pulley "
                     "to the bull wheel with the locking pin.")
    if not result.recommended:
        lines.append("Myford advise against this back gear speed. Use a direct drive speed instead.")
    return lines
