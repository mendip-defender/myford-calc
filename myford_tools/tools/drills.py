"""Tapping drill tables, and which centre drill to use before a given drill."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..core import drills as dr
from .base import Tool


def _table(parent, cols, height):
    f = ttk.Frame(parent)
    f.rowconfigure(0, weight=1)
    f.columnconfigure(0, weight=1)
    tree = ttk.Treeview(f, columns=[c[0] for c in cols], show="headings", selectmode="browse", height=height)
    for key, head, width in cols:
        tree.heading(key, text=head)
        tree.column(key, width=width, minwidth=width, anchor="center")
    tree.grid(row=0, column=0, sticky="nsew")
    sb = ttk.Scrollbar(f, orient="vertical", command=tree.yview)
    sb.grid(row=0, column=1, sticky="ns")
    tree.configure(yscrollcommand=sb.set)
    return f, tree


class DrillsTool(Tool):
    title = "Tapping & centre drills"
    description = "Drill sizes for tapping, and centre drill selection."

    def build(self, parent, ctx):
        f = ttk.Frame(parent, padding=10)
        f.columnconfigure(0, weight=3)
        f.columnconfigure(1, weight=2)
        f.rowconfigure(0, weight=1)

        # ---- tapping drills
        left = ttk.LabelFrame(f, text="Drill before tapping", padding=8)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(2, weight=1)
        top = ttk.Frame(left)
        top.grid(row=0, column=0, sticky="w")
        ttk.Label(top, text="Thread").pack(side="left", padx=(0, 6))
        self.series = tk.StringVar(value="Metric coarse")
        cb = ttk.Combobox(top, textvariable=self.series, values=list(dr.TAPPING), state="readonly", width=22)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: self._fill_threads())
        self.pick = ttk.Label(left, style="Big.TLabel")
        self.pick.grid(row=1, column=0, sticky="w", pady=(6, 0))
        tf, self.threads = _table(left, (
            ("size", "Thread", 115), ("drill", "Tapping drill", 120), ("inch", "Nearest inch drill", 150),
            ("easy", "Tough material", 120)), 14)
        tf.grid(row=2, column=0, sticky="nsew", pady=(6, 6))
        self.threads.bind("<<TreeviewSelect>>", lambda e: self._thread_picked())
        ttk.Label(left, style="Note.TLabel", wraplength=400, justify="left", text=(
            "The percentage is the depth of thread left in the hole. Use the tapping drill for mild steel, brass and aluminium. The tough material drill leaves a "
            "shallower thread (at least 60%), which is easier on the tap in stainless or silver steel. "
            "\u201cNearest inch drill\u201d is the closest number, letter or fraction drill.")).grid(row=3, column=0, sticky="w")

        # ---- centre drills
        right = ttk.LabelFrame(f, text="Centre drill to start the hole", padding=8)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(3, weight=1)
        r1 = ttk.Frame(right)
        r1.grid(row=0, column=0, sticky="w")
        ttk.Label(r1, text="Drill bit").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.bit = tk.StringVar()
        e = ttk.Entry(r1, textvariable=self.bit, width=10)
        e.grid(row=0, column=1)
        e.bind("<KeyRelease>", lambda ev: self._update_centre())
        self.unit = tk.StringVar(value="mm")
        for i, u in enumerate(("mm", "in")):
            ttk.Radiobutton(r1, text=u, value=u, variable=self.unit, command=self._update_centre).grid(
                row=0, column=2 + i, padx=(8, 0))
        ttk.Label(r1, text="Centre drills").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=(6, 0))
        self.std = tk.StringVar(value=next(iter(dr.CENTRE_DRILLS)))
        cb = ttk.Combobox(r1, textvariable=self.std, values=list(dr.CENTRE_DRILLS), state="readonly", width=26)
        cb.grid(row=1, column=1, columnspan=3, sticky="w", pady=(6, 0))
        cb.bind("<<ComboboxSelected>>", lambda ev: self._update_centre())
        ttk.Label(right, style="Note.TLabel", text="Also takes 1/4, 1-1/8, No. 21 or F.").grid(row=1, column=0, sticky="w")
        res = ttk.Frame(right)
        res.grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.best = ttk.Label(res, style="Big.TLabel")
        self.best.pack(anchor="w")
        self.how = ttk.Label(res, wraplength=300, justify="left")
        self.how.pack(anchor="w")
        cf, self.centres = _table(right, (
            ("name", "Centre drill", 90), ("pilot", "Pilot", 60), ("body", "Body", 60),
            ("range", "Best for, mm", 90), ("fit", "This drill", 75)), 11)
        cf.grid(row=3, column=0, sticky="nsew", pady=(6, 6))
        self.centres.tag_configure("best", background="#cfe8cf")
        self.centres.tag_configure("bad", foreground="#999999")
        ttk.Label(right, style="Note.TLabel", wraplength=300, justify="left", text=(
            "A rule of thumb, not a standard: the blunt web at the drill's tip (taken as 1/5 of its diameter) "
            "should drop into the pilot hole. If you drill a pilot hole first, enter the pilot drill's size. "
            "Pilots are fragile: run fast, feed gently, clear the chips.")).grid(row=4, column=0, sticky="w")

        for box in (left, right):
            box.bind("<Configure>", self._wrap)
        self._fill_threads()
        return f

    @staticmethod
    def _wrap(event):
        """Wrap the text in a panel to the panel's width."""
        todo = list(event.widget.winfo_children())
        while todo:
            w = todo.pop()
            todo += w.winfo_children()
            if isinstance(w, ttk.Label) and str(w.cget("wraplength")) not in ("", "0"):
                w.configure(wraplength=max(event.width - 30, 200))

    # ------------------------------------------------------------------------
    def _fill_threads(self):
        self.threads.delete(*self.threads.get_children())
        self.rows = dr.TAPPING[self.series.get()]
        for i, r in enumerate(self.rows):
            inch = f"{r.inch_drill[0]} ({r.inch_drill[1]:.2f} mm)" if r.inch_drill else "\u2013"
            self.threads.insert("", "end", iid=str(i), values=(
                r.size, f"{r.drill:g} mm ({r.percent(r.drill):.0f}%)", inch,
                f"{r.easy_drill:g} mm ({r.percent(r.easy_drill):.0f}%)"))
        self.threads.selection_set("0")
        self.threads.yview_moveto(0)

    def _thread_picked(self):
        sel = self.threads.selection()
        if not sel:
            return
        r = self.rows[int(sel[0])]
        self.pick.config(text=f"{r.size}: drill {r.drill:g} mm")
        self.unit.set("mm")
        self.bit.set(f"{r.drill:g}")
        self._update_centre()

    def _update_centre(self):
        std = self.std.get()
        self.centres.delete(*self.centres.get_children())
        try:
            d = dr.parse_drill(self.bit.get(), self.unit.get())
            err = ""
        except ValueError as ex:
            d, err = None, str(ex)
        best = dr.recommend_centre(std, d) if d else None
        for c in dr.CENTRE_DRILLS[std]:
            lo, hi = dr.drill_range(std, c)
            fit = c.fit(d) if d else ""
            tag = "best" if c is best else ("bad" if fit.startswith("Too") else "")
            self.centres.insert("", "end", tags=(tag,), values=(
                c.name, c.pilot_text, c.body_text, f"{lo:.1f} to {hi:.1f}", "Best" if c is best else fit))
        if d is None:
            self.best.config(text="")
            self.how.config(text=err)
        elif best:
            self.best.config(text=f"Use {best.name}")
            self.how.config(text=f"For a {d:.2f} mm drill. Feed in past the pilot until the cone is no more than "
                                 f"{best.max_cone(d):.1f} mm across, so the drill cuts it all away.")
        elif d < dr.CENTRE_DRILLS[std][0].min_drill:
            self.best.config(text="Too small for these")
            self.how.config(text=f"Even the smallest pilot is too close to {d:.2f} mm. Start the hole with a "
                                 "small spotting drill, or face the work flat and use a short stub drill.")
        else:
            self.best.config(text="Drill a pilot hole first")
            self.how.config(text=f"{d:.2f} mm is beyond these centre drills. Open the hole up in steps, and "
                                 "choose the centre drill for the first drill.")
