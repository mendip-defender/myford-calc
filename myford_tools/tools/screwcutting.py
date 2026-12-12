"""Screwcutting with change wheels: Myford chart settings for Unified and Metric threads,
plus calculated trains for anything not on the chart."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk

from ..core import changegears as cg
from ..core.charts import CHARTS, Chart, ChartRow
from ..core.threads import METRIC, UNIFIED, ThreadSpec, custom_pitch, custom_tpi
from .base import Tool

CHART_ALL = "Whole Myford chart"
SERIES = ["UNC", "UNF", "Metric coarse", "Metric fine", CHART_ALL, "Custom TPI", "Custom pitch (mm)"]
IDLER_DRAW_TEETH = 40


class GearDiagram(tk.Canvas):
    """Change wheels drawn meshing and roughly to scale (20 DP: diameter is proportional to teeth)."""

    def __init__(self, master, **kw):
        kw.setdefault("background", "white")
        kw.setdefault("highlightthickness", 0)
        super().__init__(master, **kw)
        self.train: cg.GearTrain | None = None
        self.names = ("Driver", "1st stud", "2nd stud", "Leadscrew")
        self.bind("<Configure>", lambda e: self.redraw())

    def show(self, train, names=None):
        self.train = train
        if names:
            self.names = names
        self.redraw()

    def redraw(self):
        self.delete("all")
        t = self.train
        w = max(self.winfo_width(), 400)
        h = max(self.winfo_height(), 260)
        if t is None:
            self.create_text(w / 2, h / 2, text="Pick a row in the list", fill="#777777")
            return

        # Each position: (name, gear meshing with previous, gear meshing with next, label, colour, idler?)
        pos = [(self.names[0], t.driver, t.driver, f"{t.driver}T", "#cfe3f7", False)]
        studs = [t.stud1, t.stud2]
        for i, s in enumerate(studs):
            if s is None:
                continue
            name = self.names[1 + i]
            if s.compound:
                pos.append((name, s.driven, s.driver, f"{s.driven}T driven (back) + {s.driver}T driver (front)",
                            "#f4c57e", False))
            else:
                n = s.idler or IDLER_DRAW_TEETH
                pos.append((name, n, n, f"idle {s.idler}T" if s.idler else "idler, any size that meshes",
                            "#eeeeee", True))
        pos.append((self.names[3], t.leadscrew, t.leadscrew, f"{t.leadscrew}T", "#d5f0d0", False))

        angles = [math.radians(a) for a in (15, 70, 20, 65)]
        # Unscaled layout first, then fit to the canvas.
        pts = [(0.0, 0.0)]
        for i in range(1, len(pos)):
            d = pos[i - 1][2] + pos[i][1]
            a = angles[(i - 1) % len(angles)]
            pts.append((pts[-1][0] + d * math.cos(a), pts[-1][1] + d * math.sin(a)))
        rad = [max(p[1], p[2]) for p in pos]
        minx = min(x - r for (x, _), r in zip(pts, rad))
        maxx = max(x + r for (x, _), r in zip(pts, rad))
        miny = min(y - r for (_, y), r in zip(pts, rad))
        maxy = max(y + r for (_, y), r in zip(pts, rad))
        area_w = w * 0.48
        scale = min((area_w - 20) / (maxx - minx), (h - 20) / (maxy - miny))
        ox, oy = 10 - minx * scale, 10 - miny * scale
        lx = area_w + 10
        ly = 20
        outlines = []

        for n, ((x, y), (name, g_in, g_out, label, colour, idler)) in enumerate(zip(pts, pos), 1):
            cx, cy = ox + x * scale, oy + y * scale
            for teeth, fill in ((g_in, colour), (g_out, colour)) if g_in != g_out else ((g_in, colour),):
                r = teeth * scale
                self.create_oval(cx - r, cy - r, cx + r, cy + r, fill="" if idler else fill,
                                 outline="#999999" if idler else "#444444", width=2,
                                 dash=(4, 3) if idler else None)
                outlines.append((cx, cy, r, idler))
            outlines.append((cx, cy, None, n))
            self.create_oval(lx, ly - 10, lx + 20, ly + 10, fill="white", outline="#444444")
            self.create_text(lx + 10, ly, text=str(n), font=("Segoe UI", 9, "bold"))
            self.create_text(lx + 28, ly - 8, anchor="nw", width=w - lx - 36,
                             text=f"{name}\n{label}", font=("Segoe UI", 10))
            ly += 66
        # Second pass: outlines and numbers on top, so gears hidden behind bigger ones still show.
        for cx, cy, r, extra in outlines:
            if r is None:
                self.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, fill="white", outline="#444444")
                self.create_text(cx, cy, text=str(extra), font=("Segoe UI", 9, "bold"))
            else:
                self.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#444444", width=1,
                                 dash=(4, 3) if extra else (6, 2))


class ScrewcuttingTool(Tool):
    title = "Screwcutting"
    description = "Change wheel settings for Unified and Metric threads."

    def build(self, parent, ctx):
        self.ctx = ctx
        self.rows: list[tuple[str, cg.GearTrain, float, float | None, str]] = []
        f = ttk.Frame(parent, padding=10)
        f.columnconfigure(1, weight=1)
        f.rowconfigure(0, weight=1)

        left = ttk.Frame(f)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 10))

        lf = ttk.LabelFrame(left, text="Leadscrew", padding=8)
        lf.pack(fill="x")
        self.chart_var = tk.StringVar(value=CHARTS[0].name)
        ccb = ttk.Combobox(lf, textvariable=self.chart_var, values=[c.name for c in CHARTS], state="readonly", width=34)
        ccb.pack(fill="x")
        ccb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        self.chart_note = ttk.Label(lf, style="Note.TLabel", wraplength=270)
        self.chart_note.pack(anchor="w", pady=(4, 0))

        tf = ttk.LabelFrame(left, text="Thread", padding=8)
        tf.pack(fill="x", pady=8)
        self.series_var = tk.StringVar(value="UNC")
        cb = ttk.Combobox(tf, textvariable=self.series_var, values=SERIES, state="readonly", width=24)
        cb.pack(fill="x")
        cb.bind("<<ComboboxSelected>>", lambda e: self._series_changed())
        self.size_var = tk.StringVar()
        self.size_cb = ttk.Combobox(tf, textvariable=self.size_var, state="readonly", width=24)
        self.size_cb.pack(fill="x", pady=(6, 0))
        self.size_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        self.custom_var = tk.StringVar(value="8")
        self.custom_entry = ttk.Entry(tf, textvariable=self.custom_var, width=10)
        self.custom_entry.bind("<KeyRelease>", lambda e: self.refresh())
        self.target_lbl = ttk.Label(tf, style="Header.TLabel", wraplength=270)
        self.target_lbl.pack(anchor="w", pady=(6, 0))

        sf = ttk.LabelFrame(left, text="Calculated trains (not on the chart)", padding=8)
        sf.pack(fill="x")
        self.calc_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(sf, text="Also show calculated trains", variable=self.calc_var,
                        command=self.refresh).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(sf, text="Change wheels you have (list a size twice if you have two)",
                  wraplength=260, style="Note.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.set_var = tk.StringVar(value=", ".join(str(g) for g in cg.MYFORD_STANDARD_SET))
        ttk.Entry(sf, textvariable=self.set_var, width=36).grid(row=2, column=0, columnspan=2, sticky="we")
        ttk.Label(sf, text="Max pitch error %").grid(row=3, column=0, sticky="w", pady=(6, 0))
        self.err_var = tk.StringVar(value="0.5")
        ttk.Entry(sf, textvariable=self.err_var, width=8).grid(row=3, column=1, sticky="w", pady=(6, 0))
        self.foul_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(sf, text="Hide trains that may foul", variable=self.foul_var,
                        command=self.refresh).grid(row=4, column=0, columnspan=2, sticky="w")
        ttk.Button(sf, text="Recalculate", command=self.refresh).grid(row=5, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.err_lbl = ttk.Label(left, style="Warn.TLabel", wraplength=280)
        self.err_lbl.pack(anchor="w", pady=(6, 0))

        right = ttk.Frame(f)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=2)
        right.rowconfigure(1, weight=3)

        self.cols = ("src", "thread", "drv", "s1", "s2", "ls", "cut", "err", "err25")
        widths = (95, 110, 95, 80, 80, 95, 110, 70, 110)
        tv = ttk.Frame(right)
        tv.grid(row=0, column=0, sticky="nsew")
        tv.rowconfigure(0, weight=1)
        tv.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(tv, columns=self.cols, show="headings", selectmode="browse")
        for c, w in zip(self.cols, widths):
            self.tree.column(c, width=w, anchor="center", stretch=(c == "thread"))
        self.tree.tag_configure("chart", background="#eef6ee")
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(tv, orient="vertical", command=self.tree.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._show_selected())

        bottom = ttk.Frame(right)
        bottom.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        bottom.columnconfigure(0, weight=3)
        bottom.columnconfigure(1, weight=2)
        bottom.rowconfigure(0, weight=1)
        self.diagram = GearDiagram(bottom, height=280)
        self.diagram.grid(row=0, column=0, sticky="nsew")
        self.steps_lbl = ttk.Label(bottom, wraplength=360, justify="left", padding=(10, 0, 0, 0))
        self.steps_lbl.grid(row=0, column=1, sticky="nw")

        self._series_changed()
        return f

    # ------------------------------------------------------------------------
    @property
    def chart(self) -> Chart:
        return next(c for c in CHARTS if c.name == self.chart_var.get())

    def _series_changed(self):
        s = self.series_var.get()
        self.custom_entry.pack_forget()
        self.size_cb.pack_forget()
        if s.startswith("Custom"):
            self.custom_entry.pack(fill="x", pady=(6, 0), before=self.target_lbl)
            self.custom_var.set("8" if s == "Custom TPI" else "1.0")
        elif s != CHART_ALL:
            self.size_cb.pack(fill="x", pady=(6, 0), before=self.target_lbl)
            specs = self._specs()
            self.size_cb["values"] = [t.label for t in specs]
            self.size_var.set(specs[0].label)
        self.refresh()

    def _specs(self):
        return [t for t in UNIFIED + METRIC if t.series == self.series_var.get()]

    def _target(self) -> ThreadSpec | None:
        s = self.series_var.get()
        if s == CHART_ALL:
            return None
        if s.startswith("Custom"):
            v = float(self.custom_var.get())
            if v <= 0:
                raise ValueError("Enter a value above zero")
            return custom_tpi(v) if s == "Custom TPI" else custom_pitch(v)
        for t in self._specs():
            if t.label == self.size_var.get():
                return t
        raise ValueError("Pick a thread size")

    def refresh(self):
        chart = self.chart
        self.chart_note.config(text=chart.gears_needed_note)
        heads = ("Source", "Thread",) + chart.position_names + ("Pitch cut", "Error %", "Error / 25 mm")
        for c, h in zip(self.cols, heads):
            self.tree.heading(c, text=h)
        self.err_lbl.config(text="")
        self.tree.delete(*self.tree.get_children())
        self.rows = []
        try:
            target = self._target()
        except ValueError:
            self.err_lbl.config(text="Check the number entered.")
            target = None
            if self.series_var.get() != CHART_ALL:
                self._show_selected()
                return

        if target is None:
            self.target_lbl.config(text=f"All {len(chart.rows)} rows of the plate")
            for r in chart.rows:
                self._add("Myford chart", r.label, r.train, r.pitch_in, None, {"metric": "mm", "feed": "feed"}.get(r.kind, "tpi"))
        else:
            metric = "mm" if target.is_metric else "tpi"
            self.target_lbl.config(text=(f"{target.label}: {target.pitch_mm:g} mm pitch" if target.is_metric
                                         else f"{target.label}: {target.tpi:g} TPI"))
            matches = [r for r in chart.rows if r.kind != "feed" and abs(r.pitch_in / target.pitch_in - 1) < 0.002]
            for r in matches:
                self._add("Myford chart", r.label, r.train, r.pitch_in, target.pitch_in, metric)
            if self.calc_var.get() or not matches:
                try:
                    gears = [int(x) for x in self.set_var.get().replace(";", ",").split(",") if x.strip()]
                    found = cg.find_trains(target, gears, leadscrew_pitch_in=chart.leadscrew_pitch_in,
                                           max_error_pct=float(self.err_var.get()), limit=8,
                                           hide_fouling=self.foul_var.get(),
                                           fixed_driver=chart.fixed_driver)
                except ValueError:
                    self.err_lbl.config(text="Check the change wheel list and error limit.")
                    found = []
                for res in found:
                    if any(math.isclose(res.train.ratio, r.train.ratio, rel_tol=1e-9) for r in matches):
                        continue
                    self._add("Calculated", target.label, res.train, target.pitch_in, target.pitch_in, metric)
            if not matches:
                self.err_lbl.config(text="Not on the Myford chart. Rows shown are calculated: check the "
                                         "gears mesh and clear before cutting.")
            if not self.rows:
                self.err_lbl.config(text="No train found. Raise the error limit or add change wheels.")
        if self.rows:
            self.tree.selection_set("0")
        self._show_selected()

    def _add(self, source, label, train: cg.GearTrain, stated_pitch_in, target_pitch_in, unit):
        cut_in = train.ratio * self.chart.leadscrew_pitch_in
        cut = {"mm": f"{cut_in * 25.4:.4f} mm", "feed": f"{cut_in:.4f}\"/rev"}.get(unit, f"{1 / cut_in:.3f} TPI")
        if target_pitch_in:
            err = (cut_in / target_pitch_in - 1) * 100
            err_s, err25 = f"{err:+.3f}", f"{25 * err / 100:+.3f} mm"
        else:
            err_s = err25 = ""
        i = len(self.rows)
        self.rows.append((source, train, cut_in, target_pitch_in, label))
        s2 = train.stud2.text() if train.stud2 else "-"
        self.tree.insert("", "end", iid=str(i), tags=("chart",) if source == "Myford chart" else (),
                         values=(source, label, train.driver, train.stud1.text(), s2, train.leadscrew,
                                 cut, err_s, err25))

    def _show_selected(self):
        sel = self.tree.selection()
        if not sel or not self.rows:
            self.diagram.show(None)
            self.steps_lbl.config(text="")
            return
        source, t, cut_in, target_in, label = self.rows[int(sel[0])]
        names = self.chart.position_names
        self.diagram.show(t, names)
        steps = [f"{names[0]}: {t.driver}T."]
        for name, s in zip(names[1:3], (t.stud1, t.stud2)):
            if s is None:
                continue
            if s.compound:
                steps.append(f"{name}: {s.driven}T at the back (driven, meshing with the gear before) and "
                             f"{s.driver}T at the front (driver, meshing with the gear after), keyed together.")
            elif s.idler:
                steps.append(f"{name}: {s.idler}T idle wheel.")
            else:
                steps.append(f"{name}: idle wheel, any size that meshes. It does not change the pitch.")
        steps.append(f"{names[3]}: {t.leadscrew}T.")
        steps.append("Swing the quadrant to mesh, leaving a paper's thickness of backlash, and lock it.")
        steps.append("Set the tumbler reverse for the hand of thread (carriage towards the headstock for "
                     "right-hand).")
        inch_ls = self.chart.leadscrew_label.endswith("TPI")
        metric_thread = label.endswith("mm") or " x " in label
        if metric_thread == inch_ls:
            steps.append("Metric thread on an inch leadscrew (or the reverse): keep the clasp nut closed for "
                         "the whole thread. Withdraw the tool and reverse the motor to return.")
        if source == "Calculated":
            steps.append("Calculated, not from the Myford chart: check the gears clear each other and take a "
                         "scratch pass to check the pitch.")
        self.steps_lbl.config(text="\n\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)))
