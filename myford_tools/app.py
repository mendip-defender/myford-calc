"""Main window: one tab per tool, plus a shared machine profile list."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from . import APP_NAME, __version__
from .build_info import COMMIT
from .core.machine import Machine
from .core.profiles import ProfileStore, SOURCES
from .ui.update_dialog import UpdateDialog


class AppContext:
    """State shared between tools: the machine list and the selected machine."""

    def __init__(self, store: ProfileStore | None = None):
        self.store = store or ProfileStore()
        self.machines: list[Machine] = self.store.all_machines()
        self.current: Machine = self.machines[0]
        self._listeners: list[Callable[[], None]] = []

    def on_change(self, fn: Callable[[], None]) -> None:
        self._listeners.append(fn)

    def notify(self) -> None:
        for fn in list(self._listeners):
            fn()

    def select(self, name: str) -> None:
        for m in self.machines:
            if m.name == name:
                self.current = m
                break
        self.notify()

    def save_machine(self, machine: Machine, replacing: Machine | None = None) -> None:
        if replacing is not None and not replacing.builtin and replacing in self.machines:
            self.machines[self.machines.index(replacing)] = machine
        else:
            self.machines.append(machine)
        self.store.save_user(self.machines)
        self.current = machine
        self.notify()

    def delete_machine(self, machine: Machine) -> None:
        if machine.builtin:
            return
        self.machines.remove(machine)
        self.store.save_user(self.machines)
        self.current = self.machines[0]
        self.notify()


def _style(root: tk.Tk) -> None:
    style = ttk.Style(root)
    for theme in ("vista", "clam"):
        if theme in style.theme_names():
            style.theme_use(theme)
            break
    style.configure("Header.TLabel", font=("Segoe UI", 11, "bold"))
    style.configure("Big.TLabel", font=("Segoe UI", 18, "bold"))
    style.configure("Note.TLabel", foreground="#555555")
    style.configure("Warn.TLabel", foreground="#a33b00")
    style.configure("Treeview", rowheight=24)


def main() -> None:
    from .tools import TOOLS

    root = tk.Tk()
    root.title(f"{APP_NAME} {__version__}")
    root.geometry("1280x860")
    root.minsize(1000, 680)
    _style(root)

    ctx = AppContext()

    menubar = tk.Menu(root)
    helpmenu = tk.Menu(menubar, tearoff=False)
    helpmenu.add_command(label="Check for updates...", command=lambda: UpdateDialog(root))
    helpmenu.add_command(label="Data sources", command=lambda: messagebox.showinfo(
        "Data sources", "\n\n".join(SOURCES) + "\n\nSee README.md for how ratios were derived."))
    helpmenu.add_command(label="About", command=lambda: messagebox.showinfo(
        "About", f"{APP_NAME} {__version__}\nBuild: {COMMIT[:7] or 'from source'}\n\n"
        "Workshop calculators for Myford lathes.\n\n"
        "Always check a setting on the machine before cutting."))
    menubar.add_cascade(label="Help", menu=helpmenu)
    root.config(menu=menubar)

    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True, padx=6, pady=6)
    for tool_cls in TOOLS:
        tool = tool_cls()
        frame = tool.build(nb, ctx)
        nb.add(frame, text=f"  {tool.title}  ")

    root.mainloop()


if __name__ == "__main__":
    main()
