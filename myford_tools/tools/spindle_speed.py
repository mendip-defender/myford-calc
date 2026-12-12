"""Spindle speed calculator: every belt / back gear combination, corrected for supply frequency."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..core.belts import belt_instructions
from ..core.machine import nearest
from ..core.motor import METHODS, METHOD_SLIP
from ..ui.belt_diagram import BeltDiagram
from ..ui.machine_editor import MachineEditor
from .base import Tool

# Typical high speed steel (HSS) cutting speeds in m/min for a light lathe like a Myford.
# Starting points only: reduce for heavy cuts, interrupted cuts or chatter. Double for carbide.
CUTTING_SPEEDS = {
    "Mild steel (HSS)": 30,
    "Free-cutting steel EN1A (HSS)": 35,
    "Carbon / alloy steel (HSS)": 20,
    "Stainless steel (HSS)": 12,
    "Cast iron (HSS)": 20,
    "Brass (HSS)": 60,
    "Bronze (HSS)": 35,
    "Aluminium (HSS)": 90,
    "Plastics / acetal (HSS)": 60,
}

FILTERS = {"both": "Show both", "direct": "Direct only", "back": "Back gear only"}


class SpindleSpeedTool(Tool):
    title = "Spindle speeds"
    description = "All belt and back gear speeds, corrected for supply frequency."

    def build(self, parent, ctx):
        self.ctx = ctx
        self.results = []
        f = ttk.Frame(parent, padding=10)
        self.frame = f
        f.columnconfigure(1, weight=1)
        f.rowconfigure(0, weight=1)

        # ---- left: controls --------------------------------------------------
        left = ttk.Frame(f)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 10))

        mf = ttk.LabelFrame(left, text="Machine", padding=8)
        mf.pack(fill="x")
        self.machine_var = tk.StringVar()
        self.machine_cb = ttk.Combobox(mf, textvariable=self.machine_var, state="readonly", width=36)
        self.machine_cb.pack(fill="x")
        self.machine_cb.bind("<<ComboboxSelected>>", lambda e: ctx.select(self.machine_var.get()))
        bf = ttk.Frame(mf)
        bf.pack(fill="x", pady=(6, 0))
        ttk.Button(bf, text="Edit / copy…", command=self._edit).pack(side="left")
        self.del_btn = ttk.Button(bf, text="Delete", command=self._delete)
        self.del_btn.pack(side="left", padx=4)
        ttk.Button(bf, text="Export CSV…", command=self._export).pack(side="left")
        self.motor_lbl = ttk.Label(mf, style="Note.TLabel", wraplength=280)
        self.motor_lbl.pack(fill="x", pady=(6, 0))

        sf = ttk.LabelFrame(left, text="Motor supply frequency", padding=8)
        sf.pack(fill="x", pady=8)
        row = ttk.Frame(sf)
        row.pack(fill="x")
        self.hz_var = tk.StringVar(value="50")
        sp = ttk.Spinbox(row, from_=5, to=120, increment=1, textvariable=self.hz_var, width=7,
                         command=self.refresh)
        sp.pack(side="left")
        sp.bind("<KeyRelease>", lambda e: self.refresh())
        ttk.Label(row, text="Hz").pack(side="left", padx=4)
        pr = ttk.Frame(sf)
        pr.pack(fill="x", pady=(6, 0))
        for label, hz in (("50 Hz UK mains", 50), ("60 Hz", 60)):
            ttk.Button(pr, text=label, command=lambda v=hz: (self.hz_var.set(str(v)), self.refresh())).pack(side="left", padx=(0, 4))
        ttk.Label(sf, text="Any other value: an inverter (VFD) driven motor.", style="Note.TLabel").pack(anchor="w", pady=(4, 0))
        self.method_var = tk.StringVar(value=METHOD_SLIP)
        for key, label in METHODS.items():
            ttk.Radiobutton(sf, text=label, value=key, variable=self.method_var, command=self.refresh).pack(anchor="w")
        self.motor_rpm_lbl = ttk.Label(sf, style="Header.TLabel")
        self.motor_rpm_lbl.pack(anchor="w", pady=(6, 0))

        gf = ttk.LabelFrame(left, text="Back gear (low gear)", padding=8)
        gf.pack(fill="x")
        self.filter_var = tk.StringVar(value="both")
        for key, label in FILTERS.items():
            ttk.Radiobutton(gf, text=label, value=key, variable=self.filter_var, command=self.refresh).pack(anchor="w")
        self.show_bad = tk.BooleanVar(value=False)
        ttk.Checkbutton(gf, text="Include speeds Myford advise against", variable=self.show_bad,
                        command=self.refresh).pack(anchor="w", pady=(4, 0))

        ff = ttk.LabelFrame(left, text="Find a speed", padding=8)
        ff.pack(fill="x", pady=8)
        ttk.Label(ff, text="Material").grid(row=0, column=0, sticky="w")
        self.mat_var = tk.StringVar(value="Mild steel (HSS)")
        mcb = ttk.Combobox(ff, textvariable=self.mat_var, values=list(CUTTING_SPEEDS), state="readonly", width=26)
        mcb.grid(row=0, column=1, columnspan=2, sticky="we", pady=2)
        mcb.bind("<<ComboboxSelected>>", lambda e: self.vc_var.set(str(CUTTING_SPEEDS[self.mat_var.get()])))
        ttk.Label(ff, text="Cutting speed").grid(row=1, column=0, sticky="w")
        self.vc_var = tk.StringVar(value="30")
        ttk.Entry(ff, textvariable=self.vc_var, width=8).grid(row=1, column=1, sticky="w")
        ttk.Label(ff, text="m/min").grid(row=1, column=2, sticky="w")
        ttk.Label(ff, text="Work diameter").grid(row=2, column=0, sticky="w")
        self.dia_var = tk.StringVar(value="25")
        ttk.Entry(ff, textvariable=self.dia_var, width=8).grid(row=2, column=1, sticky="w")
        self.unit_var = tk.StringVar(value="mm")
        ttk.Combobox(ff, textvariable=self.unit_var, values=["mm", "in"], state="readonly", width=4).grid(row=2, column=2, sticky="w")
        ttk.Label(ff, text="or target rpm").grid(row=3, column=0, sticky="w")
        self.target_var = tk.StringVar()
        ttk.Entry(ff, textvariable=self.target_var, width=8).grid(row=3, column=1, sticky="w")
        ttk.Button(ff, text="Find", command=self._find).grid(row=4, column=0, columnspan=3, sticky="we", pady=(6, 0))
        self.find_lbl = ttk.Label(ff, wraplength=280)
        self.find_lbl.grid(row=5, column=0, columnspan=3, sticky="w", pady=(4, 0))


        # ---- right: table + diagram -----------------------------------------
        right = ttk.Frame(f)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(0, weight=3)
        right.rowconfigure(1, weight=4)
        right.columnconfigure(0, weight=1)

        cols = ("rpm", "gear", "range", "cone", "rated", "note")
        heads = ("Spindle rpm", "Back gear", "Motor belt", "Headstock belt", "rpm at rated Hz", "Note")
        widths = (100, 90, 100, 110, 120, 220)
        tf = ttk.Frame(right)
        tf.grid(row=0, column=0, sticky="nsew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", selectmode="browse")
        for c, h, w in zip(cols, heads, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center" if c != "note" else "w", stretch=(c == "note"))
        self.tree.tag_configure("back", background="#fdecea")
        self.tree.tag_configure("bad", foreground="#999999")
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._show_selected())

        bottom = ttk.Frame(right)
        bottom.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        bottom.columnconfigure(0, weight=5)
        bottom.columnconfigure(1, weight=3)
        bottom.rowconfigure(0, weight=1)
        self.diagram = BeltDiagram(bottom, height=300)
        self.diagram.grid(row=0, column=0, sticky="nsew")
        inf = ttk.Frame(bottom, padding=(10, 0, 0, 0))
        inf.grid(row=0, column=1, sticky="nsew")
        self.big_lbl = ttk.Label(inf, style="Big.TLabel")
        self.big_lbl.pack(anchor="w")
        self.steps_lbl = ttk.Label(inf, wraplength=320, justify="left")
        self.steps_lbl.pack(anchor="w", pady=(6, 0))
        self.notes_lbl = ttk.Label(inf, wraplength=320, justify="left", style="Note.TLabel")
        self.notes_lbl.pack(anchor="w", pady=(10, 0))

        ctx.on_change(self._machine_changed)
        self._machine_changed()
        return f

    # ------------------------------------------------------------------------
    def _machine_changed(self):
        names = [m.name for m in self.ctx.machines]
        self.machine_cb["values"] = names
        self.machine_var.set(self.ctx.current.name)
        m = self.ctx.current
        self.del_btn.state(["disabled"] if m.builtin else ["!disabled"])
        self.motor_lbl.config(text=f"Motor: {m.motor.rated_rpm:g} rpm at {m.motor.rated_hz:g} Hz, "
                                   f"{m.motor.poles}-pole (slip {m.motor.slip_rpm:g} rpm)")
        self.notes_lbl.config(text=m.notes)
        self.refresh()

    def _hz(self):
        try:
            hz = float(self.hz_var.get())
            return hz if hz > 0 else None
        except ValueError:
            return None

    def refresh(self):
        m = self.ctx.current
        hz = self._hz()
        if hz is None:
            self.motor_rpm_lbl.config(text="Enter a frequency above 0 Hz", style="Warn.TLabel")
            return
        try:
            res = m.speeds(hz, self.method_var.get())
            rated = {(r.range_name, r.cone_name, r.back_gear): r.rpm for r in m.speeds(None, self.method_var.get())}
        except ValueError as e:
            self.motor_rpm_lbl.config(text=str(e), style="Warn.TLabel")
            return
        self.motor_rpm_lbl.config(text=f"Motor speed: {m.motor.speed_at(hz, self.method_var.get()):.0f} rpm",
                                  style="Header.TLabel")
        flt = self.filter_var.get()
        res = [r for r in res if (flt == "both" or (flt == "back") == r.back_gear)
               and (r.recommended or self.show_bad.get())]
        self.results = res
        prev = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(res):
            tags = (["back"] if r.back_gear else []) + ([] if r.recommended else ["bad"])
            note = "" if r.recommended else "Not recommended by Myford"
            self.tree.insert("", "end", iid=str(i), tags=tags, values=(
                f"{r.rpm:.0f}", "IN" if r.back_gear else "out", r.range_name, r.cone_name,
                f"{rated[(r.range_name, r.cone_name, r.back_gear)]:.0f}", note))
        if prev and prev[0] in self.tree.get_children():
            self.tree.selection_set(prev[0])
        elif res:
            self.tree.selection_set("0")
        self._show_selected()

    def _show_selected(self):
        sel = self.tree.selection()
        m = self.ctx.current
        if not sel or not self.results:
            self.diagram.show(m, None)
            self.big_lbl.config(text="")
            self.steps_lbl.config(text="")
            return
        r = self.results[int(sel[0])]
        self.diagram.show(m, r)
        self.big_lbl.config(text=f"{r.rpm:.0f} rpm")
        self.steps_lbl.config(text="\n\n".join(f"{i}. {s}" for i, s in enumerate(belt_instructions(m, r), 1)))

    def _find(self):
        try:
            if self.target_var.get().strip():
                target = float(self.target_var.get())
                why = f"Target {target:.0f} rpm"
            else:
                vc = float(self.vc_var.get())
                d = float(self.dia_var.get())
                d_mm = d * 25.4 if self.unit_var.get() == "in" else d
                target = 1000.0 * vc / (math.pi * d_mm)
                why = f"{vc:g} m/min on {d:g} {self.unit_var.get()} = {target:.0f} rpm"
            if target <= 0:
                raise ValueError
        except ValueError:
            self.find_lbl.config(text="Enter numbers above zero.", style="Warn.TLabel")
            return
        best = nearest(self.results, target, include_not_recommended=self.show_bad.get(), count=1)
        if not best:
            self.find_lbl.config(text="No speeds shown. Change the back gear filter.", style="Warn.TLabel")
            return
        b = best[0]
        lower = [r for r in self.results if r.rpm <= target * 1.0001 and (r.recommended or self.show_bad.get())]
        msg = f"{why}. Nearest: {b.rpm:.0f} rpm."
        if lower and lower[-1] is not b:
            msg += f" Next slower: {lower[-1].rpm:.0f} rpm."
        self.find_lbl.config(text=msg, style="TLabel")
        idx = str(self.results.index(b))
        self.tree.selection_set(idx)
        self.tree.see(idx)

    def _edit(self):
        dlg = MachineEditor(self.frame, self.ctx.current)
        self.frame.wait_window(dlg)
        if dlg.result is not None:
            names = {m.name for m in self.ctx.machines if m is not self.ctx.current or self.ctx.current.builtin}
            if dlg.result.name in names:
                messagebox.showerror("Name in use", "Choose a different name for this machine.")
                return
            self.ctx.save_machine(dlg.result, replacing=self.ctx.current)

    def _delete(self):
        m = self.ctx.current
        if not m.builtin and messagebox.askyesno("Delete machine", f"Delete '{m.name}'?"):
            self.ctx.delete_machine(m)

    def _export(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")],
                                            initialfile="spindle_speeds.csv")
        if not path:
            return
        import csv
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["Spindle rpm", "Back gear", "Motor belt", "Headstock belt", "Recommended",
                        "Supply Hz", self.ctx.current.name])
            for r in self.results:
                w.writerow([f"{r.rpm:.0f}", "IN" if r.back_gear else "out", r.range_name, r.cone_name,
                            "yes" if r.recommended else "no", self.hz_var.get()])
