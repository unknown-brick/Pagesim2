"""Design tokens. Every colour in the app comes from here - never hard-code colours in widgets."""
from __future__ import annotations
import json
import os
import tkinter.font as tkfont

# Palette sampled from the group mockup (royal blue, deep blue, light grey, white).
PALETTES = {
    "light": dict(
        bg="#F3F5FD", surface="#FFFFFF", surface_alt="#EAEEFB", border="#D6DCF0",
        text="#0F172A", text_dim="#5B6B86", text_on_accent="#FFFFFF",
        sidebar="#5271FF", sidebar_deep="#004AAD", sidebar_hover="#6A85FF", sidebar_text="#FFFFFF",
        label="#C9D1DB", accent="#5271FF", accent_hover="#6A85FF", accent_press="#3F5BE0",
        accent_soft="#E3E9FF",
        hit="#16A34A", hit_bg="#DCFCE7", fault="#DC2626", fault_bg="#FEE2E2",
        evict="#D97706", shadow="#DDE2F2", row_alt="#F7F9FF",
        c_fifo="#5271FF", c_lru="#0D9488", c_optimal="#7C3AED",
    ),
    "dark": dict(
        bg="#0A1022", surface="#121A33", surface_alt="#1A2447", border="#2A3560",
        text="#E8EEFF", text_dim="#93A3CC", text_on_accent="#FFFFFF",
        sidebar="#1B2F8C", sidebar_deep="#0B1745", sidebar_hover="#2A44B5", sidebar_text="#FFFFFF",
        label="#2A3560", accent="#6F8BFF", accent_hover="#8AA0FF", accent_press="#5872E6",
        accent_soft="#1F2C5E",
        hit="#34D399", hit_bg="#12372C", fault="#F87171", fault_bg="#431A1F",
        evict="#FBBF24", shadow="#070B18", row_alt="#151F3D",
        c_fifo="#6F8BFF", c_lru="#2DD4BF", c_optimal="#A78BFA",
    ),
}

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             "settings.json")
DEFAULT_SETTINGS = {"theme": "light", "speed": 1.0, "reduce_anim": False}


def load_settings() -> dict:
    """Read settings.json (theme, speed, reduce_anim). Bad or missing file -> defaults."""
    data = dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
        if saved.get("theme") in PALETTES:
            data["theme"] = saved["theme"]
        if saved.get("speed") in (0.5, 1.0, 2.0, 4.0):
            data["speed"] = saved["speed"]
        data["reduce_anim"] = bool(saved.get("reduce_anim", False))
    except (OSError, ValueError, AttributeError):
        pass
    return data


def save_settings(data: dict) -> None:
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass


class Theme:
    """Holds the active palette and font names. One instance, owned by App."""

    def __init__(self, name: str = "light"):
        self.name = name if name in PALETTES else "light"
        self._fonts_ready = False
        self.ui = "Helvetica"
        self.mono = "Courier"

    def __getitem__(self, token: str) -> str:
        return PALETTES[self.name][token]

    def toggle(self) -> str:
        self.name = "dark" if self.name == "light" else "light"
        return self.name

    def init_fonts(self) -> None:
        """Pick the first installed font from each preference list (call after Tk() exists)."""
        if self._fonts_ready:
            return
        have = set(tkfont.families())
        for fam in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Inter", "DejaVu Sans", "Helvetica"):
            if fam in have:
                self.ui = fam
                break
        for fam in ("Consolas", "SF Mono", "Menlo", "DejaVu Sans Mono", "Courier New", "Courier"):
            if fam in have:
                self.mono = fam
                break
        self._fonts_ready = True

    # Fonts as Tk tuples: (family, size, weight)
    def f_title(self, size=22): return (self.ui, size, "bold")
    def f_section(self, size=13): return (self.ui, size, "bold")
    def f_body(self, size=11): return (self.ui, size)
    def f_bold(self, size=11): return (self.ui, size, "bold")
    def f_small(self, size=9): return (self.ui, size)
    def f_mono(self, size=12, bold=False): return (self.mono, size, "bold" if bold else "normal")
