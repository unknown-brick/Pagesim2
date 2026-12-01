"""The animated RAM view: reference strip on top, physical frames below.

Hit  -> green pulse ring on the slot.   Fault -> red flash, new chip flies in from the strip.
Eviction -> the old chip slides down, fades and is labelled 'evicted' in amber.
"""
from __future__ import annotations
import time
import tkinter as tk
from typing import Optional, Sequence

from core.models import Step
from .widgets import Scheduler, draw_chip, draw_pill, ease_out, lerp_color, round_rect


class Stage(tk.Canvas):
    def __init__(self, parent, theme, sched: Scheduler, bg=None, show_title=True):
        super().__init__(parent, highlightthickness=0, bd=0, bg=bg or theme["surface"], height=250)
        self.t, self.sched, self.show_title = theme, sched, show_title
        self.n_frames, self.refs = 3, []
        self.step: Optional[Step] = None
        self.prev_frames: Sequence[Optional[int]] = ()
        self.algo = "FIFO"
        self.p = 1.0
        self.animating = False
        self._key: Optional[int] = None
        self.bind("<Configure>", lambda e: self.render())
        self.bind("<Destroy>", lambda e: self.sched.cancel(self._key))

    # ---------------------------------------------------------- public API
    def set_run(self, n_frames: int, refs: Sequence[int], algo: str = "FIFO") -> None:
        self.sched.cancel(self._key)
        self.n_frames, self.refs, self.algo = n_frames, list(refs), algo
        self.step, self.prev_frames, self.p, self.animating = None, (), 1.0, False
        self.render()

    def show_step(self, step: Optional[Step], prev: Optional[Step], animate_ms: int = 0) -> None:
        """Show the state after `step`. animate_ms > 0 plays the transition."""
        self.sched.cancel(self._key)
        self.step = step
        self.prev_frames = prev.frames if prev else (None,) * self.n_frames
        if step is None or animate_ms <= 0:
            self.p, self.animating = 1.0, False
            self.render()
            return
        self.animating = True
        t0 = time.perf_counter()

        def tick():
            self.p = min(1.0, (time.perf_counter() - t0) * 1000.0 / animate_ms)
            self.render()
            if self.p < 1.0:
                self._key = self.sched.after(16, tick)
            else:
                self.animating = False
        tick()

    # ---------------------------------------------------------- geometry
    def _layout(self):
        w, h = max(self.winfo_width(), 300), max(self.winfo_height(), 200)
        n = self.n_frames
        slot = max(46, min(96, (w - 60) / n - 30, h * 0.30))
        gap = 30 if n <= 5 else 20
        total = n * slot + (n - 1) * gap
        x0 = (w - total) / 2
        cy = min(h * 0.50 + 8, 70 + slot / 2 + 40)
        return w, h, slot, gap, x0, cy

    def _strip_pos(self, i: int, w: int):
        n = max(1, len(self.refs))
        size = max(18, min(34, (w - 60) / n - 4))
        total = n * (size + 4) - 4
        x0 = (w - total) / 2
        return x0 + i * (size + 4) + size / 2, 30, size

    def slot_center(self, i: int):
        w, h, slot, gap, x0, cy = self._layout()
        return x0 + i * (slot + gap) + slot / 2, cy, slot

    # ---------------------------------------------------------- drawing
    def render(self) -> None:
        t = self.t
        self.delete("all")
        w, h, slot, gap, x0, cy = self._layout()
        st, p = self.step, self.p
        if self.show_title:
            self.create_text(18, h - 14, text="RAM · physical page frames", anchor="w",
                             fill=t["text_dim"], font=t.f_small(9))
        # ---- reference strip
        cur = st.index if st else -1
        for i, page in enumerate(self.refs):
            x, y, size = self._strip_pos(i, w)
            if i == cur:
                fill, fg = t["accent"], t["text_on_accent"]
                if st and st.hit and self.animating:      # strip chip pulses green on a hit
                    fill = lerp_color(t["hit"], t["accent"], p)
            elif i < cur:
                fill, fg = t["surface_alt"], t["text_dim"]
            else:
                fill, fg = t["surface"], t["text_dim"]
            round_rect(self, x - size / 2, y - size / 2, x + size / 2, y + size / 2, size * 0.28,
                       fill=fill, outline=t["border"] if i != cur else fill)
            self.create_text(x, y, text=str(page), fill=fg, font=t.f_mono(max(8, int(size * 0.4)), True))
        # ---- slots
        for i in range(self.n_frames):
            sx, _, _ = self.slot_center(i)
            outline, width = t["border"], 2
            is_slot = st is not None and st.slot == i
            if is_slot and self.animating and not st.hit:      # fault flash
                outline, width = lerp_color(t["fault"], t["border"], ease_out(p)), 3
            if is_slot and st is not None and not self.animating:
                outline = t["hit"] if st.hit else t["accent"]
            round_rect(self, sx - slot / 2, cy - slot / 2, sx + slot / 2, cy + slot / 2, 16,
                       fill=t["surface_alt"], outline=outline, width=width)
            if is_slot and self.animating and st.hit:          # pulse ring (expands + fades)
                grow = ease_out(p) * 16
                round_rect(self, sx - slot / 2 - grow, cy - slot / 2 - grow, sx + slot / 2 + grow,
                           cy + slot / 2 + grow, 16 + grow, fill="",
                           outline=lerp_color(t["hit"], t["surface"], p), width=3)
            self.create_text(sx, cy + slot / 2 + 16, text=f"Frame {i + 1}", fill=t["text"], font=t.f_bold(10))
            cap = self._caption(i)
            if cap:
                self.create_text(sx, cy + slot / 2 + 33, text=cap, fill=t["text_dim"], font=t.f_small(9))
        # ---- chips inside slots
        contents = st.frames if st else (None,) * self.n_frames
        for i in range(self.n_frames):
            sx, _, _ = self.slot_center(i)
            moving = st is not None and self.animating and not st.hit and st.slot == i
            if moving:
                # evicted chip slides down and fades out
                old = self.prev_frames[i] if i < len(self.prev_frames) else None
                if old is not None:
                    k = ease_out(p)
                    col = lerp_color(t["evict"], t["surface_alt"], k)
                    draw_chip(self, sx, cy + k * slot * 0.55, old, slot * 0.62, col,
                              lerp_color("#FFFFFF", t["surface_alt"], k), t)
                    self.create_text(sx + slot / 2 + 4, cy + 6 + k * slot * 0.55, text="evicted", anchor="w",
                                     fill=lerp_color(t["evict"], t["surface"], k), font=t.f_small(9))
                # new chip flies in from the reference strip
                x1, y1, _ = self._strip_pos(st.index, w)
                k = ease_out(p)
                draw_chip(self, x1 + (sx - x1) * k, y1 + (cy - y1) * k, st.page,
                          12 + (slot * 0.62 - 12) * k, t["accent"], t["text_on_accent"], t)
            elif contents[i] is not None:
                draw_chip(self, sx, cy, contents[i], slot * 0.62, t["accent"], t["text_on_accent"], t)
            else:
                self.create_text(sx, cy, text="—", fill=t["text_dim"], font=t.f_mono(16))
        # ---- result badge
        if st is not None:
            ok = st.hit
            label = ("✓ HIT" if ok else "✗ FAULT")
            draw_pill(self, w - 110, 62, w - 18, 90, label, t["hit_bg"] if ok else t["fault_bg"],
                      t["hit"] if ok else t["fault"], t, 11)

    def _caption(self, i: int) -> str:
        st = self.step
        if st is None or st.frames[i] is None:
            return ""
        if self.algo == "FIFO":
            return f"age {st.index - st.loaded_at[i]}"
        if self.algo == "LRU":
            return f"used #{st.last_used[i] + 1}"
        nxt = next((j for j in range(st.index + 1, len(self.refs)) if self.refs[j] == st.frames[i]), None)
        return "next: never" if nxt is None else f"next: #{nxt + 1}"
