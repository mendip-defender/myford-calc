"""Three-wire thread measurement: best wire, which of your wires to use, and how far out you are."""

from __future__ import annotations

import math
import re
import tkinter as tk
from tkinter import ttk

from ..core import threadwires as tw
from .base import Tool

CUSTOM = "Custom"
DEFAULT_WIRES_MM = "0.17, 0.22, 0.25, 0.29, 0.335, 0.39, 0.455, 0.53, 0.62, 0.725, 0.895, 1.1, 1.35, 1.65"


def _numbers(text: str) -> list[float]:
    return [float(x) for x in re.split(r"[,\s;]+", text.strip()) if x]


class WireDiagram(tk.Canvas):
    """One thread groove with the wire sitting in it, to scale."""

    def __init__(self, master, **kw):
        kw.setdefault("background", "white")
        kw.setdefault("highlightthickness", 0)
        super().__init__(master, **kw)
        self.data = None
        self.bind("<Configure>", lambda e: self.redraw())

    def show(self, form, p, w):
        self.data = (form, p, w)
        self.redraw()

    def redraw(self):
        self.delete("all")
        if not self.data:
            return
        form, p, w = self.data
        W, Hc = max(self.winfo_width(), 200), max(self.winfo_height(), 160)
        a = form.half
        H = form.H(p)
        top = max(H, w / (2 * math.sin(a)) + w / 2) * 1.1
        s = min((W - 20) / (2 * p), (Hc - 30) / top)
        cx, base = W / 2, Hc - 15
        Y = lambda h: base - h * s  # height above sharp-V root

        # Two flanks of the groove plus the neighbouring crests (sharp V shown thin, crest level bold).
        pts = []
        for k in (-1, 0, 1):
            x0 = cx + k * p * s
            pts += [x0 - p / 2 * s, Y(H), x0, Y(0)]
        pts += [cx + 1.5 * p * s, Y(H)]
        self.create_line(*pts, fill="#bbbbbb", dash=(3, 3))
        crest = Y(H - form.c_top * p)
        self.create_polygon(cx - p * s, crest, cx - p / 2 * s + form.c_top * p * math.tan(a) * s, crest,
                            cx, Y(0), cx + p / 2 * s - form.c_top * p * math.tan(a) * s, crest,
                            cx + p * s, crest, cx + p * s, base + 10, cx - p * s, base + 10,
                            fill="#dde6ee", outline="#445566")
        # Pitch line
        self.create_line(cx - p * s, Y(H / 2), cx + p * s, Y(H / 2), fill="#2e7d32", dash=(6, 3))
        self.create_text(cx + p * s - 4, Y(H / 2) - 4, anchor="se", text="pitch line", fill="#2e7d32")
        # Wire
        hc = w / (2 * math.sin(a))
        r = w / 2 * s
        self.create_oval(cx - r, Y(hc) - r, cx + r, Y(hc) + r, outline="#b3261e", width=2)
        # Contact points
        hcont = w * math.cos(a) ** 2 / (2 * math.sin(a))
        dx = hcont * math.tan(a)
        for sgn in (-1, 1):
            x, y = cx + sgn * dx * s, Y(hcont)
            self.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#b3261e", outline="")


class ThreadWiresTool(Tool):
    title = "Thread wires"
    description = "Three-wire thread measurement."

    def build(self, parent, ctx):
        f = ttk.Frame(parent, padding=10)
        f.columnconfigure(1, weight=1)
        f.rowconfigure(0, weight=1)
        self.choices: list[tw.WireChoice] = []

        left = ttk.Frame(f)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 10))

        tf = ttk.LabelFrame(left, text="Thread", padding=8)
        tf.pack(fill="x")
        self.series = tk.StringVar(value="Metric coarse")
        scb = ttk.Combobox(tf, textvariable=self.series, values=list(tw.SERIES) + [CUSTOM], state="readonly", width=30)
        scb.grid(row=0, column=0, columnspan=3, sticky="we")
        scb.bind("<<ComboboxSelected>>", lambda e: self._series_changed())
        self.size = tk.StringVar()
        self.size_cb = ttk.Combobox(tf, textvariable=self.size, state="readonly", width=30)
        self.size_cb.grid(row=1, column=0, columnspan=3, sticky="we", pady=(6, 0))
        self.size_cb.bind("<<ComboboxSelected>>", lambda e: self._thread_changed())

        self.custom = ttk.Frame(tf)
        self.custom.grid(row=2, column=0, columnspan=3, sticky="we", pady=(6, 0))
        self.form = tk.StringVar(value=tw.FORMS[0].name)
        ttk.Combobox(self.custom, textvariable=self.form, values=[x.name for x in tw.FORMS], state="readonly",
                     width=30).grid(row=0, column=0, columnspan=3, sticky="we")
        self.c_unit = tk.StringVar(value="mm")
        self.c_major = tk.StringVar(value="10")
        self.c_pitch = tk.StringVar(value="1.5")
        ttk.Label(self.custom, text="Units").grid(row=1, column=0, sticky="w")
        ttk.Combobox(self.custom, textvariable=self.c_unit, values=["mm", "in"], state="readonly", width=5).grid(row=1, column=1, sticky="w")
        ttk.Label(self.custom, text="Major diameter").grid(row=2, column=0, sticky="w")
        ttk.Entry(self.custom, textvariable=self.c_major, width=10).grid(row=2, column=1, sticky="w")
        ttk.Label(self.custom, text="Pitch (mm) or TPI").grid(row=3, column=0, sticky="w")
        ttk.Entry(self.custom, textvariable=self.c_pitch, width=10).grid(row=3, column=1, sticky="w")
        ttk.Button(self.custom, text="Use", command=self._thread_changed).grid(row=3, column=2, padx=4)

        self.thread_lbl = ttk.Label(tf, style="Header.TLabel", wraplength=300, justify="left")
        self.thread_lbl.grid(row=3, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Label(tf, text="Target pitch diameter").grid(row=4, column=0, sticky="w", pady=(6, 0))
        self.target = tk.StringVar()
        te = ttk.Entry(tf, textvariable=self.target, width=10)
        te.grid(row=4, column=1, sticky="w", pady=(6, 0))
        te.bind("<KeyRelease>", lambda e: self._update())
        self.target_unit = ttk.Label(tf)
        self.target_unit.grid(row=4, column=2, sticky="w", pady=(6, 0))
        ttk.Label(tf, text="Filled in with the basic size. Type your own (e.g. the middle of the tolerance) "
                           "if you want.", style="Note.TLabel", wraplength=300).grid(row=5, column=0, columnspan=3, sticky="w")

        wf = ttk.LabelFrame(left, text="Wires you have", padding=8)
        wf.pack(fill="x", pady=8)
        self.w_unit = tk.StringVar(value="mm")
        ur = ttk.Frame(wf)
        ur.pack(fill="x")
        for u in ("mm", "in"):
            ttk.Radiobutton(ur, text=u, value=u, variable=self.w_unit, command=self._update).pack(side="left", padx=(0, 10))
        self.wires = tk.Text(wf, width=36, height=4, wrap="word")
        self.wires.insert("1.0", DEFAULT_WIRES_MM)
        self.wires.pack(fill="x", pady=(4, 0))
        self.wires.bind("<KeyRelease>", lambda e: self._update())
        ttk.Label(wf, text="Sizes separated by commas or spaces.", style="Note.TLabel").pack(anchor="w")

        rf = ttk.LabelFrame(left, text="Your readings over the wires", padding=8)
        rf.pack(fill="x")
        self.readings = tk.Text(rf, width=36, height=3, wrap="word")
        self.readings.pack(fill="x")
        self.readings.bind("<KeyRelease>", lambda e: self._update())
        ttk.Label(rf, text="One or more readings, in the thread's units. No rake or compression correction "
                           "is applied.", style="Note.TLabel", wraplength=300).pack(anchor="w")
        self.err = ttk.Label(left, style="Warn.TLabel", wraplength=300)
        self.err.pack(anchor="w", pady=(6, 0))

        right = ttk.Frame(f)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        self.best_lbl = ttk.Label(right, style="Big.TLabel")
        self.best_lbl.grid(row=0, column=0, sticky="w")
        cols = ("wire", "other", "use", "contact", "m")
        heads = ("Wire", "Wire (other unit)", "Usable", "Contact vs pitch line", "Expected over wires")
        tvf = ttk.Frame(right)
        tvf.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        tvf.rowconfigure(0, weight=1)
        tvf.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(tvf, columns=cols, show="headings", selectmode="browse", height=8)
        for c, h, w in zip(cols, heads, (110, 130, 80, 170, 170)):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center")
        self.tree.tag_configure("bad", foreground="#999999")
        self.tree.tag_configure("best", background="#eef6ee")
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(tvf, orient="vertical", command=self.tree.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._update_readings())

        bottom = ttk.Frame(right)
        bottom.grid(row=2, column=0, sticky="nsew", pady=(8, 0))
        bottom.columnconfigure(1, weight=1)
        self.diagram = WireDiagram(bottom, width=300, height=220)
        self.diagram.grid(row=0, column=0, sticky="nw")
        self.result = ttk.Label(bottom, justify="left", wraplength=480, padding=(12, 0, 0, 0))
        self.result.grid(row=0, column=1, sticky="nw")

        self._series_changed()
        return f

    # ------------------------------------------------------------------------
    def _series_changed(self):
        s = self.series.get()
        if s == CUSTOM:
            self.size_cb.grid_remove()
            self.custom.grid()
        else:
            self.custom.grid_remove()
            self.size_cb.grid()
            self.size_cb["values"] = [t.label for t in tw.SERIES[s]]
            self.size.set(tw.SERIES[s][0].label)
        self._thread_changed()

    def _thread(self) -> tw.WireThread:
        s = self.series.get()
        if s != CUSTOM:
            return next(t for t in tw.SERIES[s] if t.label == self.size.get())
        form = next(x for x in tw.FORMS if x.name == self.form.get())
        unit = self.c_unit.get()
        major = float(self.c_major.get())
        pv = float(self.c_pitch.get())
        if major <= 0 or pv <= 0:
            raise ValueError
        pitch = 1 / pv if unit == "in" else pv
        return tw.WireThread("custom", "Custom", major, pitch, unit, form)

    def _thread_changed(self):
        try:
            t = self._thread()
        except (ValueError, StopIteration):
            self.err.config(text="Check the custom thread values.")
            return
        dp = 3 if t.unit == "mm" else 4
        self.target.set(f"{t.basic_pd:.{dp}f}")
        self._update()

    def _update(self):
        self.err.config(text="")
        self.tree.delete(*self.tree.get_children())
        self.choices = []
        try:
            t = self._thread()
        except (ValueError, StopIteration):
            self.err.config(text="Check the custom thread values.")
            return
        self.t = t
        u = t.unit
        dp = 3 if u == "mm" else 4
        f, p = t.form, t.pitch
        self.target_unit.config(text=u)
        pitch_txt = f"{p:g} mm pitch" if u == "mm" else f"{1 / p:g} TPI"
        self.thread_lbl.config(text=f"{f.name}, {pitch_txt}\nBasic pitch diameter {t.basic_pd:.{dp}f} {u}")
        wb = tw.best_wire(f, p)
        lo, hi = tw.wire_limits(f, p)
        other = "in" if u == "mm" else "mm"
        conv = (1 / 25.4) if u == "mm" else 25.4
        odp = 4 if other == "in" else 3
        self.best_lbl.config(text=f"Best wire {wb:.{dp}f} {u}  ({wb * conv:.{odp}f} {other})   "
                                  f"usable {lo:.{dp}f} to {hi:.{dp}f} {u}")
        try:
            target = float(self.target.get())
        except ValueError:
            target = None
            self.err.config(text="Enter a target pitch diameter.")
        try:
            wires = _numbers(self.wires.get("1.0", "end"))
        except ValueError:
            self.err.config(text="Check the wire sizes: numbers only.")
            wires = []
        to_thread = 1.0 if self.w_unit.get() == u else (25.4 if self.w_unit.get() == "in" else 1 / 25.4)
        self.choices = tw.assess_wires(f, p, [w * to_thread for w in wires if w > 0])
        for i, c in enumerate(self.choices):
            m = f"{tw.over_wires(f, p, target, c.wire):.{dp}f} {u}" if target else ""
            tags = []
            if not c.usable:
                tags.append("bad")
            elif i == 0:
                tags.append("best")
            off = c.contact_offset
            where = "on it" if abs(off) < 1e-9 else (f"{abs(off):.{dp}f} {'above' if off > 0 else 'below'}")
            self.tree.insert("", "end", iid=str(i), tags=tags, values=(
                f"{c.wire:.{dp}f} {u}", f"{c.wire * conv:.{odp}f} {other}", "yes" if c.usable else "no", where, m))
        if self.choices:
            self.tree.selection_set("0")
        elif wires == []:
            self.err.config(text="Enter the wire sizes you have.")
        self._update_readings()

    def _update_readings(self):
        t = getattr(self, "t", None)
        sel = self.tree.selection()
        if t is None or not sel or not self.choices:
            self.result.config(text="")
            self.diagram.data = None
            self.diagram.redraw()
            return
        c = self.choices[int(sel[0])]
        f, p, u = t.form, t.pitch, t.unit
        dp = 3 if u == "mm" else 4
        self.diagram.show(f, p, c.wire)
        lines = [f"Using the {c.wire:.{dp}f} {u} wire."]
        if not c.usable:
            lines.append("This wire is outside the usable range: the reading will not be reliable.")
        try:
            target = float(self.target.get())
            lines.append(f"At the target pitch diameter {target:.{dp}f} {u}, the reading over the wires "
                         f"should be {tw.over_wires(f, p, target, c.wire):.{dp}f} {u}.")
        except ValueError:
            target = None
        try:
            readings = _numbers(self.readings.get("1.0", "end"))
        except ValueError:
            lines.append("Readings: numbers only.")
            readings = []
        if readings and target is not None:
            lines.append("")
            pds = []
            for r in readings:
                pd = tw.pd_from_reading(f, p, r, c.wire)
                pds.append(pd)
                lines.append(f"Reading {r:.{dp}f}: pitch diameter {pd:.{dp}f}, {pd - target:+.{dp}f} {u} from target")
            mean = sum(pds) / len(pds)
            diff = mean - target
            if len(pds) > 1:
                lines.append(f"Average pitch diameter {mean:.{dp}f} {u}, {diff:+.{dp}f} {u} from target "
                             f"(spread {max(pds) - min(pds):.{dp}f}).")
            if diff > 0:
                infeed = diff / 2
                comp = infeed / math.cos(f.half)
                lines.append(f"\nOversize by {diff:.{dp}f} {u} on the pitch diameter. Take about "
                             f"{infeed:.{dp}f} {u} more radial depth (cross slide), or "
                             f"{comp:.{dp}f} {u} on the top slide set at {f.angle_deg / 2:g}°.")
            elif diff < 0:
                lines.append(f"\nUndersize by {-diff:.{dp}f} {u} on the pitch diameter.")
            else:
                lines.append("\nOn size.")
        self.result.config(text="\n".join(lines))
