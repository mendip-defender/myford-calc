"""The interface every tool in the suite implements.

To add a tool:
  1. Create a module in this package with a ``Tool`` subclass.
  2. Implement ``build(parent, ctx)`` returning a ttk.Frame.
  3. Add the class to ``TOOLS`` in ``myford_tools/tools/__init__.py``.
It then appears as a new tab in the main window.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    import tkinter as tk
    from ..app import AppContext


class Tool:
    title: str = "Tool"
    description: str = ""

    def build(self, parent: "tk.Misc", ctx: "AppContext"):
        raise NotImplementedError
