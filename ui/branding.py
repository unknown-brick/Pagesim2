"""Team logo (assets/logo/logo_<width>.png, made by tools/prepare_logo.py)."""
from __future__ import annotations
import os
import tkinter as tk
from typing import Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(ROOT, "assets", "logo")
WIDTHS = (110, 140, 170, 200, 240, 300)


def load_logo(width: int) -> Optional[tk.PhotoImage]:
    """Return the logo size closest to `width` px wide, or None if the files are missing."""
    for w in sorted(WIDTHS, key=lambda v: abs(v - width)):
        path = os.path.join(FOLDER, f"logo_{w}.png")
        if os.path.isfile(path):
            try:
                return tk.PhotoImage(file=path)
            except tk.TclError:
                return None
    return None


def logo_bg(img: tk.PhotoImage) -> str:
    """Background colour of the logo picture (its top-left pixel), so cards blend in seamlessly."""
    r, g, b = img.get(0, 0)
    return "#%02x%02x%02x" % (r, g, b)
