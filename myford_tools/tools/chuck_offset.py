"""3-jaw chuck offset: packing thickness under one jaw to bore a hole off-centre (Marvin Klotz's formula)."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk

from ..core.chuck import SQRT3, contact_points, offset_for_shim, shim_for_offset
from ..core.settings import Settings
from .base import Tool


class ChuckDiagram(tk.Canvas):
    def __init__(self, master, **kw):
        kw.setdefault("background", "white")
        kw.setdefault("highlightthickness", 0)
        super().__init__(master, **kw)
        self.data = None
        self.bind("<Configure>", lambda e: self.redraw())

    def show(self, diameter, offset, bore, unit, jaw_width):
        self.data = (diameter, offset, bore, unit, jaw_width)
        self.redraw()

    def redraw(self):
        self.delete("all")
        if not self.data:
            return
        d, e, bore, unit, jw = self.data
        w = max(self.winfo_width(), 300)
        h = max(self.winfo_height(), 300)
        (wx, wy), r_plain, r_shim = contact_points(d, e, jw)
        shim = r_plain - r_shim
        jaw_len = d * 0.45
        extent = r_plain + jaw_len
        s = min(w, h) * 0.45 / extent
        cx, cy = w / 2, h / 2

        def P(x, y):  # chuck coordinates (shimmed jaw at the top) -> canvas
            return cx + y * s, cy - x * s

        # Work
        ox, oy = P(wx, wy)
        R = d / 2 * s
        self.create_oval(ox - R, oy - R, ox + R, oy + R, fill="#dde6ee", outline="#445566", width=2)
        self.create_line(ox - 6, oy, ox + 6, oy, fill="#445566")
        self.create_line(ox, oy - 6, ox, oy + 6, fill="#445566")

        # Jaws (top jaw shimmed). Draw each as a block outside its contact radius.
        jaw_w = max(jw, d * 0.04) * s
        for ang, rad, shimmed in ((0, r_plain, True), (120, r_plain, False), (240, r_plain, False)):
            a = math.radians(ang)
            ux, uy = math.cos(a), math.sin(a)
            vx, vy = -uy, ux
            hw = jaw_w / 2 / s
            pts = []
            for k, (rr, side) in enumerate(((rad, -hw), (rad, hw), (rad + jaw_len, hw), (rad + jaw_len, -hw))):
                pts += P(rr * ux + side * vx, rr * uy + side * vy)
            self.create_polygon(pts, fill="#9aa3ad", outline="#555555")
            if shimmed and shim > 0:
                sp = []
                for rr, side in ((r_shim, -hw), (r_shim, hw), (rad, hw), (rad, -hw)):
                    sp += P(rr * ux + side * vx, rr * uy + side * vy)
                self.create_polygon(sp, fill="#e07b00", outline="#a35500")
                tx, ty = P((rad + jaw_len + d * 0.06), 0)
                self.create_text(tx, ty, text="Packing under this jaw", fill="#a35500", font=("Segoe UI", 10, "bold"))

        # Spindle axis = where the bore is cut
        ax, ay = P(0, 0)
        if bore and bore > 0:
            br = bore / 2 * s
            self.create_oval(ax - br, ay - br, ax + br, ay + br, outline="#b3261e", width=2, dash=(5, 3))
        self.create_line(ax - 10, ay, ax + 10, ay, fill="#b3261e", width=2)
        self.create_line(ax, ay - 10, ax, ay + 10, fill="#b3261e", width=2)
        self.create_text(ax + 12, ay - 12, anchor="sw", text="Spindle axis (bore here)", fill="#b3261e")
        self.create_text(ox + 12, oy + 12, anchor="nw", text="Work centre", fill="#445566")
        self.create_text(8, h - 8, anchor="sw", fill="#777777", font=("Segoe UI", 8),
                         text="Drawn to scale. Packed jaw at the top.")


class ChuckOffsetTool(Tool):
    title = "3-jaw offset"
    description = "Shim thickness to bore an off-centre hole in a 3-jaw chuck."

    def build(self, parent, ctx):
        f = ttk.Frame(parent, padding=10)
        f.columnconfigure(1, weight=1)
        f.rowconfigure(0, weight=1)

        left = ttk.Frame(f)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 10))

        inf = ttk.LabelFrame(left, text="Work", padding=8)
        inf.pack(fill="x")
        self.settings = Settings()
        self.unit = tk.StringVar(value=self.settings.get("chuck_unit", "mm"))
        ur = ttk.Frame(inf)
        ur.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        for u in ("mm", "in"):
            ttk.Radiobutton(ur, text=u, value=u, variable=self.unit, command=self.refresh).pack(side="left", padx=(0, 10))
        self.dia = tk.StringVar(value="50")
        self.off = tk.StringVar(value="3")
        self.shim_in = tk.StringVar(value="")
        self.bore = tk.StringVar(value="12")
        self.mode = tk.StringVar(value="offset")
        rows = (("Diameter where the jaws grip", self.dia),)
        r = 1
        for lbl, var in rows:
            ttk.Label(inf, text=lbl).grid(row=r, column=0, sticky="w")
            e = ttk.Entry(inf, textvariable=var, width=10)
            e.grid(row=r, column=1, sticky="w", pady=2)
            e.bind("<KeyRelease>", lambda ev: self.refresh())
            r += 1
        ttk.Label(inf, text="Bore diameter (for the drawing)").grid(row=r, column=0, sticky="w")
        e = ttk.Entry(inf, textvariable=self.bore, width=10)
        e.grid(row=r, column=1, sticky="w", pady=2)
        e.bind("<KeyRelease>", lambda ev: self.refresh())
        r += 1
        ttk.Label(inf, text="Jaw contact face width").grid(row=r, column=0, sticky="w")
        self.jaw = tk.StringVar(value=str(self.settings.get("chuck_jaw_width", "")))
        e = ttk.Entry(inf, textvariable=self.jaw, width=10)
        e.grid(row=r, column=1, sticky="w", pady=2)
        e.bind("<KeyRelease>", lambda ev: self.refresh())
        ttk.Label(inf, text="Measure across the face of a jaw where it grips the work. Remembered for "
                            "next time. Leave blank or 0 for point contact.", style="Note.TLabel",
                  wraplength=320).grid(row=r + 1, column=0, columnspan=2, sticky="w")

        mf = ttk.LabelFrame(left, text="Work out", padding=8)
        mf.pack(fill="x", pady=8)
        ttk.Radiobutton(mf, text="Packing for a wanted offset", value="offset", variable=self.mode,
                        command=self.refresh).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(mf, text="Offset of the hole from the work centre").grid(row=1, column=0, sticky="w", padx=(18, 4))
        e = ttk.Entry(mf, textvariable=self.off, width=10)
        e.grid(row=1, column=1, sticky="w", pady=2)
        e.bind("<KeyRelease>", lambda ev: self.refresh())
        ttk.Radiobutton(mf, text="Offset from packing I have", value="shim", variable=self.mode,
                        command=self.refresh).grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Label(mf, text="Packing thickness").grid(row=3, column=0, sticky="w", padx=(18, 4))
        e = ttk.Entry(mf, textvariable=self.shim_in, width=10)
        e.grid(row=3, column=1, sticky="w", pady=2)
        e.bind("<KeyRelease>", lambda ev: self.refresh())

        out = ttk.LabelFrame(left, text="Result", padding=8)
        out.pack(fill="x")
        self.big = ttk.Label(out, style="Big.TLabel")
        self.big.pack(anchor="w")
        self.detail = ttk.Label(out, wraplength=330, justify="left")
        self.detail.pack(anchor="w", pady=(4, 0))
        self.warn = ttk.Label(out, wraplength=330, justify="left", style="Warn.TLabel")
        self.warn.pack(anchor="w", pady=(4, 0))

        right = ttk.Frame(f)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        self.diagram = ChuckDiagram(right)
        self.diagram.grid(row=0, column=0, sticky="nsew")
        self.steps = ttk.Label(right, wraplength=700, justify="left", padding=(0, 8, 0, 0), text=(
            "1. Put the packing under the jaw on the side you want the hole to move towards. The work moves "
            "away from that jaw by the offset.\n"
            "2. Grip on a round, true diameter, and use packing the full length of the jaw contact.\n"
            "3. Check with a dial indicator on the outside diameter: one turn should read twice the offset.\n"
            "4. Take light cuts: the work is held less securely than when centred."))
        self.steps.grid(row=1, column=0, sticky="w")

        self.refresh()
        return f

    def refresh(self):
        u = self.unit.get()
        dp = 3 if u == "mm" else 4
        self.warn.config(text="")
        try:
            d = float(self.dia.get())
            bore = float(self.bore.get()) if self.bore.get().strip() else 0.0
            jw = float(self.jaw.get()) if self.jaw.get().strip() else 0.0
            if jw < 0:
                raise ValueError("Jaw width cannot be negative")
            self.settings.set("chuck_jaw_width", self.jaw.get().strip())
            self.settings.set("chuck_unit", u)
            if self.mode.get() == "offset":
                e = float(self.off.get())
                res = shim_for_offset(d, e, jw)
            else:
                s = float(self.shim_in.get())
                e = offset_for_shim(d, s, jw)
                res = shim_for_offset(d, e, jw)
        except ValueError as ex:
            msg = str(ex)
            if "could not convert" in msg or "convert string" in msg:
                msg = "Enter numbers."
            self.big.config(text="")
            self.detail.config(text="")
            self.warn.config(text=msg)
            self.diagram.data = None
            self.diagram.redraw()
            return

        if res.on_edges:
            how = (f"The work bears on the edges of the two plain jaws (jaw width {jw:g} is less than "
                   f"offset x 1.732 = {e * SQRT3:.{dp}f}).")
        else:
            how = (f"The work bears on the flat of all three jaws (jaw width {jw:g} is at least offset x "
                   f"1.732 = {e * SQRT3:.{dp}f}), so Klotz's formula gives exactly 1.5 x offset.")
        point = "" if res.shim_point != res.shim_point else f"{res.shim_point:.{dp}f} {u}"
        compare = (f"Klotz (jaw width {jw:g} {u}): {res.shim_klotz:.{dp}f} {u}\n"
                   f"Machinery's Handbook (point contact): {point}\n"
                   f"Rule of thumb 1.5 x offset: {res.shim_rule:.{dp}f} {u}\n"
                   f"Dial indicator on the outside diameter: {res.dti_reading:.{dp}f} {u} total per turn\n\n{how}")
        if self.mode.get() == "offset":
            self.big.config(text=f"Packing {res.shim_klotz:.{dp}f} {u}")
            self.detail.config(text=compare)
        else:
            self.big.config(text=f"Offset {e:.{dp}f} {u}")
            self.detail.config(text=f"{res.shim_klotz:.{dp}f} {u} packing moves the work {e:.{dp}f} {u}.\n\n" + compare)
        if e > d / 6:
            self.warn.config(text="Large offset for this diameter: the jaws grip near their edges. "
                                  "A 4-jaw independent chuck or faceplate is safer.")
        if bore and bore / 2 + e > d / 2:
            self.warn.config(text="The bore would break out through the side of the work.")
        self.diagram.show(d, e, bore, u, jw)
