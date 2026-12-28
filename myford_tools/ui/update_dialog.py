"""Help > Check for updates."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
import webbrowser
from tkinter import ttk

from .. import APP_NAME
from ..build_info import COMMIT
from ..core import updates

MAX_CHANGES = 10


class UpdateDialog(tk.Toplevel):
    def __init__(self, parent: tk.Misc):
        super().__init__(parent)
        self.title("Check for updates")
        self.transient(parent)
        self.resizable(False, False)
        self.geometry(f"+{parent.winfo_rootx() + 120}+{parent.winfo_rooty() + 100}")

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)
        self.heading = ttk.Label(body, text="Checking GitHub...", style="Header.TLabel")
        self.heading.pack(anchor="w")
        self.detail = ttk.Label(body, wraplength=460, justify="left")
        self.detail.pack(anchor="w", pady=(8, 14))
        buttons = ttk.Frame(body)
        buttons.pack(fill="x")
        self.close_btn = ttk.Button(buttons, text="Close", command=self.destroy)
        self.close_btn.pack(side="right")
        self.download_btn = ttk.Button(buttons, text="Download", command=self._download)
        self.bind("<Escape>", lambda _e: self.destroy())
        self.close_btn.focus_set()
        self.grab_set()

        # The request runs in a thread so the window stays live; Tk is only touched from here.
        self._results: queue.Queue = queue.Queue()
        threading.Thread(target=self._work, daemon=True).start()
        self.after(100, self._poll)

    def _work(self) -> None:
        try:
            self._results.put(updates.check(COMMIT))
        except updates.UpdateError as e:
            self._results.put(e)
        except Exception as e:  # an unexpected reply must not leave the window on "Checking"
            self._results.put(updates.UpdateError(f"Unexpected problem: {e!r}"))

    def _poll(self) -> None:
        try:
            result = self._results.get_nowait()
        except queue.Empty:
            self.after(100, self._poll)
            return
        self._show(result)

    def _show(self, result) -> None:
        if isinstance(result, updates.UpdateError):
            self._set("Could not check for updates", str(result))
        elif result.status == updates.UP_TO_DATE:
            self._set("You have the newest version", f"The newest build is dated {result.built}.")
        elif result.status == updates.UPDATE:
            text = f"A newer build, dated {result.built}, is on GitHub."
            if result.changes:
                text += "\n\nWhat's new:\n" + "\n".join(
                    f"•  {c}" for c in result.changes[:MAX_CHANGES])
                if len(result.changes) > MAX_CHANGES:
                    text += f"\n   and {len(result.changes) - MAX_CHANGES} more"
            text += (f"\n\nDownload opens in your web browser. Close {APP_NAME}, then replace your "
                     "old .exe with the new one. Your saved machines and settings are kept.")
            self._set("An update is available", text, download=True)
        else:
            self._set("Cannot tell if this copy is the newest",
                      "This copy was not made by the main GitHub build. "
                      f"The newest build on GitHub is dated {result.built}.", download=True)

    def _set(self, heading: str, detail: str, download: bool = False) -> None:
        self.heading.config(text=heading)
        self.detail.config(text=detail)
        if download:
            self.download_btn.pack(side="right", padx=(0, 8))
            self.download_btn.focus_set()

    def _download(self) -> None:
        webbrowser.open(updates.DOWNLOAD_URL)
        self.destroy()
