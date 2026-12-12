"""Built-in machine profiles and saving/loading the user's own.

How the built-in Super 7 figures were derived
---------------------------------------------
Myford do not publish pulley diameters. The belt ratios are fitted to the Myford spindle
speed plate fitted to the Super 7 (1425 rpm, 50 Hz motor):

    Ungeared  2150 1480 1020 700 615 425 290 200
    Geared       -    - 130  90  80  55  40  25   ("-" = not to be used)

* The plate pairs speeds about 1.47 apart (2150/1480, 1020/700, 615/425, 290/200): the same cone
  step on the High and Low motor belt ranges.
* In each range the four cone speeds pair up (290 x 2150 ~ 615 x 1020), so the countershaft and
  headstock cone pulleys are identical and reversed.
* A least-squares fit in log space gives countershaft speeds of 541 rpm (Low) and 796 rpm (High),
  cone ratios 0.369 and 0.780 (and their inverses) and a back gear of 7.72:1. Direct speeds come
  out within 1.3% of the plate; geared speeds within the plate's own rounding (25 and 40 rpm).

lathes.co.uk lists a slightly different set (27 ... 2105 rpm) for another Super 7 version; the
fit to the plate on Jack's machine is preferred.

The ML7 figures come from its published 1425 rpm table: open belt 200, 357, 640 rpm and back
gear 35, 62, 110 rpm (5.78:1).

If you measure your pulleys, enter driver and driven diameters in the machine editor and they
replace these ratios.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from .machine import Machine, Pulley
from .motor import Motor

SUPER7_PLATE_DIRECT = [2150, 1480, 1020, 700, 615, 425, 290, 200]
SUPER7_PLATE_GEARED = [130, 90, 80, 55, 40, 25]
SUPER7_PUBLISHED_1425 = [27, 39, 54, 77, 95, 135, 210, 300, 420, 600, 740, 1050, 1480, 2105]
ML7_PUBLISHED_1425 = [35, 62, 110, 200, 357, 640]

_S7_LOW_CS = 541.09 / 1425.0
_S7_HIGH_CS = 796.16 / 1425.0
_S7_C1 = 0.36890
_S7_C2 = 0.78047

SOURCES = [
    "Myford Super 7 / ML7 spindle speed plate (ungeared 2150 to 200, geared 130 to 25 rpm)",
    "https://www.lathes.co.uk/myford/ (Super 7: 0.75 hp 1425 rpm motor, 14 speeds 27 to 2105 rpm)",
    "https://archive.org/details/lathe-manuals (Myford High Speed Super Seven brochure: 25 to 2150 rpm, 14 speeds)",
    "https://www.lathes.co.uk/myford/ (ML7: back gear 35/62/110, open 200/357/640 rpm at 1425 rpm)",
]


def super7() -> Machine:
    return Machine(
        name="Myford Super 7 (UK, 1425 rpm @ 50 Hz)",
        motor=Motor(rated_rpm=1425, rated_hz=50, poles=4),
        ranges=[
            Pulley("Low", round(_S7_LOW_CS, 5)),
            Pulley("High", round(_S7_HIGH_CS, 5)),
        ],
        cone_steps=[
            Pulley("Step 1", round(_S7_C1, 5)),
            Pulley("Step 2", round(_S7_C2, 5)),
            Pulley("Step 3", round(1 / _S7_C2, 5)),
            Pulley("Step 4", round(1 / _S7_C1, 5)),
        ],
        back_gear_ratio=7.72,
        not_recommended_back_gear=[("Low", "Step 4"), ("High", "Step 4")],
        notes=(
            "Ratios fitted to the Myford Super 7 spindle speed plate (1425 rpm motor). "
            "Low/High = belt on the small/large step of the motor pulley. Cone step 1 = belt on the "
            "smallest countershaft step and largest headstock step (slowest). Myford advise against "
            "the two fastest back gear speeds."
        ),
        sources=SOURCES[:3],
        builtin=True,
    )


def ml7() -> Machine:
    cs = (200.0 * 640.0) ** 0.5
    return Machine(
        name="Myford ML7 (UK, 1425 rpm @ 50 Hz)",
        motor=Motor(rated_rpm=1425, rated_hz=50, poles=4),
        ranges=[Pulley("Single", round(cs / 1425.0, 5))],
        cone_steps=[
            Pulley("Step 1", round(200.0 / cs, 5)),
            Pulley("Step 2", 1.0),
            Pulley("Step 3", round(cs / 200.0, 5)),
        ],
        back_gear_ratio=5.78,
        notes="Ratios worked back from the published ML7 speed table for a 1425 rpm motor.",
        sources=SOURCES[3:],
        builtin=True,
    )


def builtin_machines() -> list[Machine]:
    return [super7(), ml7()]


# ---- user data --------------------------------------------------------------

def data_dir() -> Path:
    """Per-user settings folder: %APPDATA%\\MyfordLatheTools on Windows."""
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "MyfordLatheTools"


class ProfileStore:
    def __init__(self, path: Path | None = None):
        self.path = path or (data_dir() / "machines.json")

    def load_user(self) -> list[Machine]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        except (OSError, ValueError):
            return []
        out = []
        for d in raw.get("machines", []):
            try:
                out.append(Machine.from_dict(d))
            except (KeyError, TypeError, ValueError):
                continue
        return out

    def save_user(self, machines: list[Machine]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"version": 1, "machines": [m.to_dict() for m in machines if not m.builtin]}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def all_machines(self) -> list[Machine]:
        return builtin_machines() + self.load_user()
