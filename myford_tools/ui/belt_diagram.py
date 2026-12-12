"""Schematic of the Myford drive showing which pulley steps the belts are on."""

from __future__ import annotations

import tkinter as tk

from ..core.belts import step_pairs
from ..core.machine import Machine, SpeedResult

ACTIVE = "#e07b00"
ACTIVE_BELT = "#f4b860"
IDLE = "#b8bec6"
IDLE_EDGE = "#7d858f"
SHAFT = "#333333"
TEXT = "#222222"


class BeltDiagram(tk.Canvas):
    def __init__(self, master, **kw):
        kw.setdefault("background", "white")
        kw.setdefault("highlightthickness", 0)
        super().__init__(master, **kw)
        self.machine: Machine | None = None
        self.result: SpeedResult | None = None
        self.bind("<Configure>", lambda e: self.redraw())

    def show(self, machine: Machine, result: SpeedResult | None) -> None:
        self.machine, self.result = machine, result
        self.redraw()

    # ------------------------------------------------------------------------
    def redraw(self) -> None:
        self.delete("all")
        m = self.machine
        if m is None:
            return
        w = max(self.winfo_width(), 500)
        h = max(self.winfo_height(), 300)

        cones = step_pairs(m.cone_steps)
        ranges = step_pairs(m.ranges)
        measured = all(p.measured for p in cones + ranges)

        y_spindle, y_cs, y_motor = h * 0.22, h * 0.56, h * 0.84
        max_dia = max([p.driven_dia for p in cones] + [p.driver_dia for p in cones]
                      + [p.driver_dia for p in ranges] + [p.driven_dia for p in ranges])
        # Scale so the biggest pulley fits in the gap between shafts.
        scale = (y_cs - y_spindle) * 0.80 / max_dia
        step_w = min(46, (w - 160) / (len(cones) + len(ranges) + 2.5) - 4)
        x0 = 100

        act_r = act_c = None
        if self.result is not None:
            act_r = [p.name for p in m.ranges].index(self.result.range_name)
            act_c = [p.name for p in m.cone_steps].index(self.result.cone_name)

        # Shafts
        cone_x = [x0 + i * (step_w + 4) for i in range(len(cones))]
        cone_end = cone_x[-1] + step_w if cone_x else x0
        rng_x0 = cone_end + 60
        rng_x = [rng_x0 + i * (step_w + 4) for i in range(len(ranges))]
        rng_end = rng_x[-1] + step_w if rng_x else rng_x0
        self.create_line(x0 - 30, y_spindle, cone_end + 40, y_spindle, width=4, fill=SHAFT)
        self.create_line(x0 - 30, y_cs, rng_end + 30, y_cs, width=4, fill=SHAFT)
        self.create_line(rng_x0 - 30, y_motor, rng_end + 30, y_motor, width=4, fill=SHAFT)
        self.create_text(x0 - 34, y_spindle, text="Spindle", anchor="e", fill=TEXT)
        self.create_text(x0 - 34, y_cs, text="Counter-\nshaft", anchor="e", fill=TEXT, justify="right")
        self.create_text(rng_x0 - 34, y_motor, text="Motor", anchor="e", fill=TEXT)

        # Headstock belt (cone pulleys)
        for i, p in enumerate(cones):
            x = cone_x[i]
            on = i == act_c
            if on:
                self._belt(x, step_w, y_spindle, p.driven_dia * scale, y_cs, p.driver_dia * scale)
            self._step(x, step_w, y_spindle, p.driven_dia * scale, on)
            self._step(x, step_w, y_cs, p.driver_dia * scale, on)
            self.create_text(x + step_w / 2, y_cs + max_dia * scale / 2 + 12, text=str(i + 1),
                             fill=ACTIVE if on else TEXT, font=("Segoe UI", 9, "bold" if on else "normal"))
        self.create_text((x0 + cone_end) / 2, y_spindle - max_dia * scale / 2 - 14,
                         text="Headstock cone pulley", fill=TEXT)

        # Motor belt (range pulleys)
        for i, p in enumerate(ranges):
            x = rng_x[i]
            on = i == act_r
            if on:
                self._belt(x, step_w, y_cs, p.driven_dia * scale * 0.6, y_motor, p.driver_dia * scale * 0.6)
            self._step(x, step_w, y_cs, p.driven_dia * scale * 0.6, on)
            self._step(x, step_w, y_motor, p.driver_dia * scale * 0.6, on)
            self.create_text(x + step_w / 2, y_motor + max_dia * scale * 0.3 + 12, text=m.ranges[i].name,
                             fill=ACTIVE if on else TEXT, font=("Segoe UI", 9, "bold" if on else "normal"))

        # Back gear badge
        if self.result is not None:
            bg = self.result.back_gear
            txt = "BACK GEAR IN" if bg else "Back gear OUT"
            col = "#b3261e" if bg else "#2e7d32"
            bx, by = rng_x0 - 20, y_spindle
            self.create_rectangle(bx, by - 18, w - 8, by + 18, outline=col, width=2)
            self.create_text((bx + w - 8) / 2, by, text=txt, fill=col, font=("Segoe UI", 10, "bold"))
        if not measured:
            self.create_text(w - 8, 6, anchor="ne", fill="#777777", font=("Segoe UI", 8),
                             text="Proportions from speed ratios, not measured sizes")

    def _step(self, x, wdt, y, dia, active):
        self.create_rectangle(x, y - dia / 2, x + wdt, y + dia / 2,
                              fill=ACTIVE if active else IDLE, outline=IDLE_EDGE)

    def _belt(self, x, wdt, y_top, dia_top, y_bot, dia_bot):
        inset = wdt * 0.18
        self.create_polygon(
            x + inset, y_top + dia_top / 2, x + wdt - inset, y_top + dia_top / 2,
            x + wdt - inset, y_bot - dia_bot / 2, x + inset, y_bot - dia_bot / 2,
            fill=ACTIVE_BELT, outline=ACTIVE)
