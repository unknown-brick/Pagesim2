"""Reusable canvas-drawn widgets: rounded buttons, cards, segmented control, tooltip, scheduler."""
from __future__ import annotations
import tkinter as tk
from typing import Callable, Dict, List, Optional


# ---------------------------------------------------------------- helpers
def lerp_color(c1: str, c2: str, t: float) -> str:
    """Blend two '#RRGGBB' colours. t=0 -> c1, t=1 -> c2."""
    t = max(0.0, min(1.0, t))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def ease_out(t: float) -> float:
    """Ease-out cubic."""
    return 1 - (1 - max(0.0, min(1.0, t))) ** 3


def round_rect(canvas: tk.Canvas, x1, y1, x2, y2, r=12, **kw) -> int:
    """Rounded rectangle on a canvas (smoothed polygon)."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


class Scheduler:
    """One place that owns every pending after() call so they can all be cancelled at once."""

    def __init__(self, widget: tk.Misc):
        self.w = widget
        self.ids: Dict[int, str] = {}
        self._n = 0

    def after(self, ms: int, fn: Callable[[], None]) -> int:
        self._n += 1
        key = self._n

        def run():
            self.ids.pop(key, None)
            fn()
        try:
            self.ids[key] = self.w.after(max(0, int(ms)), run)
        except tk.TclError:
            pass
        return key

    def cancel(self, key: Optional[int]) -> None:
        if key is not None and key in self.ids:
            try:
                self.w.after_cancel(self.ids.pop(key))
            except tk.TclError:
                pass

    def cancel_all(self) -> None:
        for key in list(self.ids):
            self.cancel(key)


class Tooltip:
    """Small dark tooltip shown 400 ms after the pointer rests on a widget."""

    def __init__(self, widget: tk.Misc, text: str, theme):
        self.w, self.text, self.t = widget, text, theme
        self.tip: Optional[tk.Toplevel] = None
        self.job = None
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<ButtonPress>", self._leave, add="+")
        widget.bind("<Destroy>", self._leave, add="+")

    def _enter(self, _e=None):
        self._leave()
        self.job = self.w.after(400, self._show)

    def _show(self):
        try:
            x, y = self.w.winfo_rootx() + 12, self.w.winfo_rooty() + self.w.winfo_height() + 6
            self.tip = tk.Toplevel(self.w)
            self.tip.wm_overrideredirect(True)
            self.tip.wm_geometry(f"+{x}+{y}")
            tk.Label(self.tip, text=self.text, bg="#111827", fg="#F9FAFB", padx=8, pady=4,
                     font=self.t.f_small(9)).pack()
        except tk.TclError:
            self.tip = None

    def _leave(self, _e=None):
        if self.job:
            try:
                self.w.after_cancel(self.job)
            except tk.TclError:
                pass
            self.job = None
        if self.tip is not None:
            try:
                self.tip.destroy()
            except tk.TclError:
                pass
            self.tip = None


# ---------------------------------------------------------------- button
class RButton(tk.Canvas):
    """Rounded button with hover/press colour transitions (~120 ms) and a focus ring.

    style: 'primary' (accent fill), 'ghost' (outline), 'sidebar' (transparent on blue),
           'white' (white fill, accent text), 'icon' (round, soft fill)
    """

    def __init__(self, parent, theme, text="", command=None, style="primary", width=140,
                 height=40, icon="", radius=12, bg=None, tooltip="", font=None, anchor="center"):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bd=0,
                         bg=bg or theme["bg"], cursor="hand2", takefocus=1)
        self.t, self.command, self.style, self.radius = theme, command, style, radius
        self.text, self.icon, self.anchor = text, icon, anchor
        self.bw, self.bh = width, height
        self.enabled, self.active, self.focused = True, False, False
        self._font = font or theme.f_bold(11)
        self._hover = 0.0          # 0..1 animation progress
        self._pressed = False
        self._job = None
        self.bind("<Enter>", lambda e: self._animate(1.0))
        self.bind("<Leave>", lambda e: (setattr(self, "_pressed", False), self._animate(0.0)))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<FocusIn>", lambda e: self._set_focus(True))
        self.bind("<FocusOut>", lambda e: self._set_focus(False))
        self.bind("<Return>", lambda e: self._fire())
        self.bind("<Destroy>", lambda e: self._stop())
        if tooltip:
            Tooltip(self, tooltip, theme)
        self._draw()

    # colours per style -> (rest, hover, press, text)
    def _palette(self):
        t = self.t
        if self.style == "primary":
            return t["accent"], t["accent_hover"], t["accent_press"], t["text_on_accent"], None
        if self.style == "white":
            return "#FFFFFF", "#EEF2FF", "#DCE3FF", t["sidebar"] if t.name == "light" else t["sidebar_deep"], None
        if self.style == "sidebar":
            rest = t["sidebar_hover"] if self.active else t["sidebar"]
            return rest, t["sidebar_hover"], t["sidebar_deep"], t["sidebar_text"], None
        if self.style == "icon":
            return t["surface_alt"], t["accent_soft"], t["border"], t["text"], None
        return t["surface"], t["accent_soft"], t["border"], t["text"], t["border"]   # ghost

    def _draw(self):
        self.delete("all")
        rest, hov, prs, fg, outline = self._palette()
        fill = lerp_color(rest, hov, self._hover)
        if self._pressed:
            fill = prs
        if not self.enabled:
            fill, fg = self.t["surface_alt"], self.t["text_dim"]
            outline = None
        w, h = self.bw, self.bh
        round_rect(self, 1, 1, w - 1, h - 1, self.radius, fill=fill,
                   outline=outline or fill, width=1)
        if self.focused:
            round_rect(self, 2, 2, w - 2, h - 2, self.radius, fill="", outline=self.t["accent"] if self.style != "sidebar" else "#FFFFFF", width=2)
        if self.style == "sidebar" and self.active:
            self.create_rectangle(0, h * 0.22, 4, h * 0.78, fill="#FFFFFF", outline="")
        label = (self.icon + "  " if self.icon else "") + self.text
        if self.anchor == "w":
            self.create_text(18, h / 2, text=label, fill=fg, font=self._font, anchor="w")
        else:
            self.create_text(w / 2, h / 2, text=label, fill=fg, font=self._font)

    def _animate(self, target: float):
        if self._job:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                return
        def step():
            self._job = None
            d = target - self._hover
            if abs(d) < 0.05:
                self._hover = target
            else:
                self._hover += d * 0.5
                try:
                    self._job = self.after(30, step)
                except tk.TclError:
                    return
            self._draw()
        step()

    def _stop(self):
        if self._job:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None

    def _press(self, _e):
        if self.enabled:
            self._pressed = True
            self._draw()

    def _release(self, e):
        was = self._pressed
        self._pressed = False
        self._draw()
        if was and self.enabled and 0 <= e.x <= self.bw and 0 <= e.y <= self.bh:
            self._fire()

    def _fire(self):
        if self.enabled and self.command:
            self.command()

    def _set_focus(self, v):
        self.focused = v
        self._draw()

    def resize(self, width, height, font=None):
        """Change the button size (used by the responsive welcome page)."""
        self.bw, self.bh = int(width), int(height)
        self.configure(width=self.bw, height=self.bh)
        if font:
            self._font = font
        self._draw()

    def configure_button(self, text=None, enabled=None, active=None, icon=None):
        if text is not None:
            self.text = text
        if icon is not None:
            self.icon = icon
        if enabled is not None:
            self.enabled = enabled
            self.configure(cursor="hand2" if enabled else "arrow")
        if active is not None:
            self.active = active
        self._draw()


# ---------------------------------------------------------------- card
class Card(tk.Canvas):
    """Rounded card with a 1px border and a faux shadow. Put children inside `.body`."""

    def __init__(self, parent, theme, pad=16, radius=16, fill=None, bg=None):
        super().__init__(parent, highlightthickness=0, bd=0, bg=bg or theme["bg"])
        self.t, self.pad, self.radius = theme, pad, radius
        self.fill = fill or theme["surface"]
        self.body = tk.Frame(self, bg=self.fill)
        self._win = self.create_window(pad, pad, window=self.body, anchor="nw")
        self.bind("<Configure>", self._redraw)

    def _redraw(self, e=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 10 or h < 10:
            return
        self.delete("bg")
        round_rect(self, 2, 4, w - 1, h - 1, self.radius, fill=self.t["shadow"], outline="", tags="bg")
        round_rect(self, 0, 0, w - 3, h - 4, self.radius, fill=self.fill, outline=self.t["border"], tags="bg")
        self.tag_lower("bg")
        self.coords(self._win, self.pad, self.pad)
        self.itemconfigure(self._win, width=max(1, w - 3 - 2 * self.pad), height=max(1, h - 4 - 2 * self.pad))


# ---------------------------------------------------------------- segmented control
class Segmented(tk.Canvas):
    """Pill-style segmented control. options: list of labels. Disabled options are dimmed."""

    def __init__(self, parent, theme, options: List[str], value: str, command=None,
                 seg_w=96, height=38, bg=None, disabled=(), font=None):
        n = len(options)
        super().__init__(parent, width=seg_w * n + 8, height=height, highlightthickness=0,
                         bd=0, bg=bg or theme["bg"], cursor="hand2")
        self.t, self.options, self.value, self.command = theme, list(options), value, command
        self.seg_w, self.h, self.disabled = seg_w, height, set(disabled)
        self._font = font or theme.f_bold(10)
        self.bind("<Button-1>", self._click)
        self.draw()

    def set(self, value: str):
        self.value = value
        self.draw()

    def draw(self):
        self.delete("all")
        w = self.seg_w * len(self.options) + 8
        round_rect(self, 0, 0, w, self.h, self.h / 2, fill=self.t["surface_alt"], outline=self.t["border"])
        for i, opt in enumerate(self.options):
            x1 = 4 + i * self.seg_w
            sel = opt == self.value
            if sel:
                round_rect(self, x1, 4, x1 + self.seg_w, self.h - 4, (self.h - 8) / 2,
                           fill=self.t["accent"], outline="")
            color = (self.t["text_on_accent"] if sel else
                     self.t["text_dim"] if opt in self.disabled else self.t["text"])
            self.create_text(x1 + self.seg_w / 2, self.h / 2, text=opt, fill=color, font=self._font)

    def _click(self, e):
        i = int((e.x - 4) // self.seg_w)
        if 0 <= i < len(self.options) and self.options[i] not in self.disabled:
            self.value = self.options[i]
            self.draw()
            if self.command:
                self.command(self.value)


# ---------------------------------------------------------------- misc drawing
def draw_chip(canvas, cx, cy, text, size, fill, fg, theme, tags=(), radius=None, font_size=None):
    """Draw a rounded page chip centred at (cx, cy)."""
    h = size / 2
    round_rect(canvas, cx - h, cy - h, cx + h, cy + h, radius or size * 0.28, fill=fill, outline="", tags=tags)
    canvas.create_text(cx, cy, text=str(text), fill=fg, tags=tags,
                       font=theme.f_mono(font_size or max(9, int(size * 0.38)), True))


def draw_pill(canvas, x1, y1, x2, y2, text, fill, fg, theme, size=10, tags=()):
    round_rect(canvas, x1, y1, x2, y2, (y2 - y1) / 2, fill=fill, outline="", tags=tags)
    canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=text, fill=fg, font=theme.f_bold(size), tags=tags)


class Scrubber(tk.Canvas):
    """Draggable progress bar. value = number of steps revealed (0..total)."""

    def __init__(self, parent, theme, on_seek, bg=None, track=None, height=30):
        super().__init__(parent, height=height, highlightthickness=0, bd=0, bg=bg or theme["bg"], cursor="hand2")
        self.t, self.on_seek, self.track = theme, on_seek, track
        self.total, self.value = 1, 0
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self._seek)
        self.bind("<B1-Motion>", self._seek)

    def set(self, value, total):
        self.value, self.total = value, max(1, total)
        self.draw()

    def draw(self):
        self.delete("all")
        w, h = max(self.winfo_width(), 60), self.winfo_height()
        x0, x1, cy = 12, w - 12, h / 2
        round_rect(self, x0, cy - 5, x1, cy + 5, 5, fill=self.track or self.t["surface_alt"], outline="")
        fx = x0 + (x1 - x0) * self.value / self.total
        if self.value > 0:
            round_rect(self, x0, cy - 5, max(x0 + 10, fx), cy + 5, 5, fill=self.t["accent"], outline="")
        self.create_oval(fx - 9, cy - 9, fx + 9, cy + 9, fill="#FFFFFF", outline=self.t["accent"], width=3)

    def _seek(self, e):
        w = max(self.winfo_width(), 60)
        frac = (e.x - 12) / max(1, w - 24)
        self.on_seek(int(round(max(0.0, min(1.0, frac)) * self.total)))
