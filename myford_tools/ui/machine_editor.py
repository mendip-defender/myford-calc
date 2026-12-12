"""Dialog for editing a machine profile (motor, pulley ratios or diameters, back gear)."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ..core.machine import Machine, Pulley
from ..core.motor import Motor


def _num(s: str, what: str, allow_blank: bool = False):
    s = s.strip()
    if not s and allow_blank:
        return None
    try:
        v = float(s)
    except ValueError:
        raise ValueError(f"{what}: '{s}' is not a number") from None
    return v


class MachineEditor(tk.Toplevel):
    """Edits a copy of ``machine``. ``self.result`` is the edited Machine, or None if cancelled."""

    def __init__(self, master, machine: Machine):
        super().__init__(master)
        self.title("Edit machine")
        self.transient(master)
        self.resizable(False, False)
        self.result: Machine | None = None
        src = machine.copy()
        if machine.builtin:
            src.name = f"{machine.name} (my copy)"

        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="Name").grid(row=0, column=0, sticky="w")
        self.name = tk.StringVar(value=src.name)
        ttk.Entry(body, textvariable=self.name, width=48).grid(row=0, column=1, columnspan=4, sticky="we", pady=2)

        mf = ttk.LabelFrame(body, text="Motor (from its rating plate)", padding=8)
        mf.grid(row=1, column=0, columnspan=5, sticky="we", pady=6)
        self.rpm = tk.StringVar(value=f"{src.motor.rated_rpm:g}")
        self.hz = tk.StringVar(value=f"{src.motor.rated_hz:g}")
        self.poles = tk.StringVar(value=str(src.motor.poles))
        for i, (lbl, var) in enumerate((("Rated rpm", self.rpm), ("Rated Hz", self.hz), ("Poles", self.poles))):
            ttk.Label(mf, text=lbl).grid(row=0, column=i * 2, sticky="w", padx=(0 if i == 0 else 12, 4))
            ttk.Entry(mf, textvariable=var, width=8).grid(row=0, column=i * 2 + 1)

        ttk.Label(body, text="Belt positions. Enter a ratio (output speed / input speed), or measure the "
                             "pulleys and enter both diameters, which then override the ratio.",
                  wraplength=520, style="Note.TLabel").grid(row=2, column=0, columnspan=5, sticky="w", pady=(4, 2))

        self.range_rows = self._step_table(body, 3, "Motor to countershaft (ranges)",
                                           "Motor pulley Ø", "Countershaft Ø", src.ranges)
        self.cone_rows = self._step_table(body, 4, "Countershaft to headstock (cone steps, slowest first)",
                                          "Countershaft Ø", "Headstock Ø", src.cone_steps)

        bf = ttk.Frame(body)
        bf.grid(row=5, column=0, columnspan=5, sticky="we", pady=6)
        ttk.Label(bf, text="Back gear reduction (e.g. 7.77 for 7.77:1, 0 for none)").pack(side="left")
        self.bg = tk.StringVar(value=f"{src.back_gear_ratio:g}")
        ttk.Entry(bf, textvariable=self.bg, width=8).pack(side="left", padx=6)

        self._src = src
        btns = ttk.Frame(body)
        btns.grid(row=6, column=0, columnspan=5, sticky="e", pady=(8, 0))
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side="right", padx=4)
        ttk.Button(btns, text="Save", command=self._save).pack(side="right")

        self.grab_set()
        self.wait_visibility()
        self.focus_set()

    def _step_table(self, parent, row, title, drv, dvn, steps: list[Pulley]):
        f = ttk.LabelFrame(parent, text=title, padding=8)
        f.grid(row=row, column=0, columnspan=5, sticky="we", pady=4)
        for c, h in enumerate(("Name", "Ratio", drv, dvn)):
            ttk.Label(f, text=h, style="Header.TLabel" if c == 0 else "TLabel").grid(row=0, column=c, padx=4, sticky="w")
        rows = []
        for i, p in enumerate(steps, start=1):
            vs = [tk.StringVar(value=p.name), tk.StringVar(value=f"{p.ratio:.5g}"),
                  tk.StringVar(value=f"{p.driver_dia:g}" if p.driver_dia else ""),
                  tk.StringVar(value=f"{p.driven_dia:g}" if p.driven_dia else "")]
            for c, v in enumerate(vs):
                ttk.Entry(f, textvariable=v, width=14 if c == 0 else 11).grid(row=i, column=c, padx=4, pady=1)
            rows.append(vs)
        return rows

    def _read_steps(self, rows, what):
        out = []
        for name, ratio, drv, dvn in rows:
            n = name.get().strip() or what
            p = Pulley(n, _num(ratio.get(), f"{n} ratio"),
                       _num(drv.get(), f"{n} driver diameter", True),
                       _num(dvn.get(), f"{n} driven diameter", True))
            if (p.driver_dia is None) != (p.driven_dia is None):
                raise ValueError(f"{n}: enter both diameters or neither")
            out.append(p)
        return out

    def _save(self):
        try:
            m = Machine(
                name=self.name.get().strip() or "My lathe",
                motor=Motor(_num(self.rpm.get(), "Rated rpm"), _num(self.hz.get(), "Rated Hz"),
                            int(_num(self.poles.get(), "Poles"))),
                ranges=self._read_steps(self.range_rows, "Range"),
                cone_steps=self._read_steps(self.cone_rows, "Step"),
                back_gear_ratio=_num(self.bg.get(), "Back gear"),
                not_recommended_back_gear=self._src.not_recommended_back_gear,
                notes=self._src.notes,
                sources=self._src.sources,
            )
            m.validate()
        except ValueError as e:
            messagebox.showerror("Check the values", str(e), parent=self)
            return
        self.result = m
        self.destroy()
