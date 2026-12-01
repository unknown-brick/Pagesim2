"""Trace table in the instructor's practice-sheet format:
Reference | Frame 1 .. Frame N | HIT/FAULT   (one row per reference, '-' for empty frames)."""
from __future__ import annotations
import tkinter as tk
from typing import Callable, List, Optional

from core.models import Step
from .widgets import round_rect

ROW_H = 40
HEAD_H = 74


class TraceView(tk.Frame):
    def __init__(self, parent, theme, on_jump: Optional[Callable[[int], None]] = None, bg=None):
        super().__init__(parent, bg=bg or theme["surface"])
        self.t, self.on_jump = theme, on_jump
        self.bgc = bg or theme["surface"]
        self.head = tk.Canvas(self, height=HEAD_H, highlightthickness=0, bd=0, bg=self.bgc)
        self.body = tk.Canvas(self, highlightthickness=0, bd=0, bg=self.bgc)
        self.head.pack(fill="x")
        self.body.pack(fill="both", expand=True)
        self.refs: List[int] = []
        self.steps: List[Step] = []
        self.n_frames = 3
        self.pos = 0
        self.head.bind("<Configure>", lambda e: self.redraw())
        self.body.bind("<Configure>", lambda e: self.redraw())
        self.body.bind("<Button-1>", self._click)
        for w in (self.body, self.head):
            w.bind("<MouseWheel>", self._wheel)
            w.bind("<Button-4>", lambda e: self.body.yview_scroll(-2, "units"))
            w.bind("<Button-5>", lambda e: self.body.yview_scroll(2, "units"))

    def set_run(self, refs, n_frames, steps):
        self.refs, self.n_frames, self.steps, self.pos = list(refs), n_frames, list(steps), 0
        self.body.yview_moveto(0)
        self.redraw()

    def set_pos(self, pos: int):
        self.pos = pos
        self.redraw()
        self._ensure_visible()

    # ---------------------------------------------------------- geometry
    def _cols(self):
        W = max(self.body.winfo_width(), 420)
        rw, resw = 110, 140
        fw = max(54, min(190, (W - rw - resw - 12) / self.n_frames))
        xs = [6, 6 + rw]
        for _ in range(self.n_frames):
            xs.append(xs[-1] + fw)
        xs.append(xs[-1] + resw)
        return W, rw, fw, resw, xs

    def _ensure_visible(self):
        if self.pos <= 0:
            return
        h = max(self.body.winfo_height(), 1)
        total = (len(self.refs) + 1) * ROW_H + 8
        y1, y2 = (self.pos - 1) * ROW_H, self.pos * ROW_H
        top = self.body.canvasy(0)
        if y1 < top:
            self.body.yview_moveto(y1 / total)
        elif y2 > top + h:
            self.body.yview_moveto(max(0, (y2 - h + ROW_H)) / total)

    def _wheel(self, e):
        self.body.yview_scroll(-1 if e.delta > 0 else 1, "units")

    def _click(self, e):
        i = int(self.body.canvasy(e.y) // ROW_H)
        if 0 <= i < len(self.refs) and self.on_jump:
            self.on_jump(i + 1)

    # ---------------------------------------------------------- drawing
    def redraw(self):
        t = self.t
        W, rw, fw, resw, xs = self._cols()
        # ----- fixed header
        hd = self.head
        hd.delete("all")
        fx1, fx2 = xs[1], xs[1 + self.n_frames]
        round_rect(hd, fx1 + 2, 4, fx2 - 2, 30, 10, fill=t["label"], outline="")
        hd.create_text((fx1 + fx2) / 2, 17, text="FRAME NUMBER", fill=t["text"], font=t.f_bold(10))
        round_rect(hd, 4, 36, xs[-1] - 4, 36 + 34, 12, fill=t["sidebar"], outline="")
        hd.create_text(xs[0] + rw / 2, 53, text="Reference", fill="#FFFFFF", font=t.f_bold(10))
        for i in range(self.n_frames):
            hd.create_text(xs[1 + i] + fw / 2, 53, text=f"Frame {i + 1}", fill="#FFFFFF", font=t.f_bold(10))
        hd.create_text(xs[1 + self.n_frames] + resw / 2, 53, text="HIT / FAULT", fill="#FFFFFF", font=t.f_bold(10))
        # ----- body
        b = self.body
        b.delete("all")
        n = len(self.refs)
        extra = 1 if self.pos >= n and n else 0
        b.configure(scrollregion=(0, 0, W, (n + extra) * ROW_H + 8))
        for i, page in enumerate(self.refs):
            y = i * ROW_H
            revealed = i < self.pos
            current = (i == self.pos - 1)
            if current:
                round_rect(b, 4, y + 2, xs[-1] - 4, y + ROW_H - 2, 10, fill=t["accent_soft"], outline=t["accent"], width=2)
            elif i % 2 == 0:
                round_rect(b, 4, y + 2, xs[-1] - 4, y + ROW_H - 2, 10, fill=t["row_alt"], outline="")
            # reference cell (grey label like the mockup)
            round_rect(b, xs[0] + 16, y + 6, xs[0] + rw - 16, y + ROW_H - 6, 8,
                       fill=t["accent"] if current else t["label"], outline="")
            b.create_text(xs[0] + rw / 2, y + ROW_H / 2, text=str(page),
                          fill="#FFFFFF" if current else (t["text"] if revealed else t["text_dim"]),
                          font=t.f_mono(12, True))
            if not revealed:
                for k in range(self.n_frames):
                    b.create_text(xs[1 + k] + fw / 2, y + ROW_H / 2, text="", fill=t["text_dim"])
                continue
            st = self.steps[i]
            for k in range(self.n_frames):
                cx1, cx2 = xs[1 + k] + 8, xs[2 + k] - 8
                val = st.frames[k]
                new = (not st.hit) and st.slot == k
                hit_cell = st.hit and st.slot == k
                if val is None:
                    b.create_text((cx1 + cx2) / 2, y + ROW_H / 2, text="-", fill=t["text_dim"], font=t.f_mono(12))
                    continue
                if new:
                    round_rect(b, cx1, y + 5, cx2, y + ROW_H - 5, 8, fill=t["accent"], outline="")
                    color, bold = "#FFFFFF", True
                elif hit_cell:
                    round_rect(b, cx1, y + 5, cx2, y + ROW_H - 5, 8, fill=t["hit_bg"], outline=t["hit"], width=2)
                    color, bold = t["hit"], True
                else:
                    color, bold = t["text"], False
                b.create_text((cx1 + cx2) / 2, y + ROW_H / 2, text=str(val), fill=color, font=t.f_mono(13, bold))
                if new and st.victim is not None:     # evicted page as a small amber superscript
                    b.create_text(cx2 - 3, y + 11, text=f"↑{st.victim}", fill=t["evict"], font=t.f_mono(8, True), anchor="e")
            rx1, rx2 = xs[1 + self.n_frames] + 14, xs[-1] - 14
            ok = st.hit
            round_rect(b, rx1, y + 7, rx2, y + ROW_H - 7, 12, fill=t["hit_bg"] if ok else t["fault_bg"], outline="")
            b.create_text((rx1 + rx2) / 2, y + ROW_H / 2, text="✓ HIT" if ok else "✗ FAULT",
                          fill=t["hit"] if ok else t["fault"], font=t.f_bold(10))
        if extra:
            y = n * ROW_H
            last = self.steps[-1]
            round_rect(b, 4, y + 4, xs[-1] - 4, y + ROW_H, 10, fill=t["surface_alt"], outline=t["border"])
            b.create_text(xs[0] + 14, y + ROW_H / 2 + 2, text="TOTAL", anchor="w", fill=t["text"], font=t.f_bold(10))
            b.create_text(xs[-1] - 14, y + ROW_H / 2 + 2, anchor="e",
                          text=f"{last.cum_hits} HITS  ·  {last.cum_faults} FAULTS",
                          fill=t["text"], font=t.f_bold(10))
