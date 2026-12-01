"""Right-hand readout card: step reason sentence, stat tiles, ratios, current frames."""
from __future__ import annotations
import tkinter as tk
from typing import Dict, List, Optional

from core.models import Step
from .compare import KEY
from .widgets import draw_chip, draw_pill, round_rect


class Readout(tk.Canvas):
    def __init__(self, parent, theme, bg=None):
        super().__init__(parent, highlightthickness=0, bd=0, bg=bg or theme["surface"])
        self.t = theme
        self.data = dict(mode="idle")
        self.bind("<Configure>", lambda e: self.render())

    def show_single(self, algo: str, step: Optional[Step], pos: int, total: int, n_frames: int):
        self.data = dict(mode="single", algo=algo, step=step, pos=pos, total=total, n=n_frames)
        self.render()

    def show_compare(self, results: Dict[str, List[Step]], pos: int, total: int):
        self.data = dict(mode="compare", results=results, pos=pos, total=total)
        self.render()

    # ---------------------------------------------------------- drawing
    def _tile(self, x, y, w, h, label, value, sub, color=None):
        t = self.t
        round_rect(self, x, y, x + w, y + h, 12, fill=t["surface_alt"], outline="")
        self.create_text(x + 12, y + 14, text=label, anchor="w", fill=t["text_dim"], font=t.f_small(9))
        self.create_text(x + 12, y + 38, text=value, anchor="w", fill=color or t["text"], font=t.f_title(20))
        if sub:
            self.create_text(x + 12, y + h - 12, text=sub, anchor="w", fill=t["text_dim"], font=t.f_small(9))

    def render(self):
        t = self.t
        self.delete("all")
        w = max(self.winfo_width(), 240)
        d = self.data
        if d["mode"] == "single":
            self._render_single(w, d)
        elif d["mode"] == "compare":
            self._render_compare(w, d)

    def _render_single(self, w, d):
        t = self.t
        st, pos, total = d["step"], d["pos"], d["total"]
        done = pos >= total and total > 0
        self.create_text(4, 16, text=f"{d['algo']}", anchor="w", fill=t["accent"], font=t.f_section(13))
        self.create_text(w - 4, 16, text=f"Step {pos} / {total}", anchor="e", fill=t["text_dim"], font=t.f_mono(11, True))
        if st is None:
            msg = "Press ▶ to start. Page requests are served one at a time, in order."
        elif done:
            msg = (f"Done! {st.cum_faults} page faults and {st.cum_hits} hits.\n" + st.reason)
        else:
            msg = st.reason
        self.create_text(4, 40, text=msg, anchor="nw", width=w - 12, fill=t["text"], font=t.f_bold(12))
        if st is not None:
            draw_pill(self, 4, 142, 104, 168, "✓ HIT" if st.hit else "✗ FAULT",
                      t["hit_bg"] if st.hit else t["fault_bg"], t["hit"] if st.hit else t["fault"], t, 10)
            if st.victim is not None:
                draw_pill(self, 112, 142, 232, 168, f"evicted {st.victim}", t["surface_alt"], t["evict"], t, 10)
        hits = st.cum_hits if st else 0
        faults = st.cum_faults if st else 0
        seen = pos
        hr = 100.0 * hits / seen if seen else 0.0
        fr = 100.0 * faults / seen if seen else 0.0
        tw = (w - 12) / 2
        y = 184
        self._tile(4, y, tw, 78, "HITS", str(hits), "", t["hit"])
        self._tile(8 + tw, y, tw, 78, "FAULTS", str(faults), "", t["fault"])
        self._tile(4, y + 86, tw, 78, "HIT RATIO", f"{hr:.1f}%", f"{hits} ÷ {seen}" if seen else "hits ÷ refs", t["hit"])
        self._tile(8 + tw, y + 86, tw, 78, "FAULT RATIO", f"{fr:.1f}%", f"{faults} ÷ {seen}" if seen else "faults ÷ refs", t["fault"])
        y2 = y + 176
        self.create_text(4, y2, text="Hit ratio = hits ÷ total refs\nFault ratio = faults ÷ total refs",
                         anchor="nw", fill=t["text_dim"], font=t.f_small(9))
        y3 = y2 + 52
        self.create_text(4, y3, text="FINAL FRAMES" if done else "FRAMES NOW", anchor="w",
                         fill=t["text_dim"], font=t.f_small(9))
        frames = st.frames if st else (None,) * d["n"]
        size = min(40, (w - 12) / max(1, d["n"]) - 6)
        for i, p in enumerate(frames):
            cx = 4 + size / 2 + i * (size + 6)
            if p is None:
                round_rect(self, cx - size / 2, y3 + 14, cx + size / 2, y3 + 14 + size, size * 0.28,
                           fill=t["surface_alt"], outline=t["border"])
                self.create_text(cx, y3 + 14 + size / 2, text="-", fill=t["text_dim"], font=t.f_mono(12))
            else:
                draw_chip(self, cx, y3 + 14 + size / 2, p, size, t["accent"], t["text_on_accent"], t)

    def _render_compare(self, w, d):
        t = self.t
        res, pos, total = d["results"], d["pos"], d["total"]
        self.create_text(4, 16, text="Comparison", anchor="w", fill=t["accent"], font=t.f_section(13))
        self.create_text(w - 4, 16, text=f"Step {pos} / {total}", anchor="e", fill=t["text_dim"], font=t.f_mono(11, True))
        y = 44
        for a, steps in res.items():
            st = steps[pos - 1] if pos > 0 else None
            f, h = (st.cum_faults, st.cum_hits) if st else (0, 0)
            round_rect(self, 4, y, w - 8, y + 92, 14, fill=t["surface_alt"], outline="")
            self.create_rectangle(4, y + 20, 9, y + 72, fill=t[KEY[a]], outline="")
            self.create_text(24, y + 18, text=a, anchor="w", fill=t["text"], font=t.f_bold(12))
            self.create_text(24, y + 52, text=f"{f}", anchor="w", fill=t["fault"], font=t.f_title(22))
            self.create_text(70, y + 58, text="faults", anchor="w", fill=t["text_dim"], font=t.f_small(9))
            self.create_text(w / 2 + 10, y + 52, text=f"{h}", anchor="w", fill=t["hit"], font=t.f_title(22))
            self.create_text(w / 2 + 50, y + 58, text="hits", anchor="w", fill=t["text_dim"], font=t.f_small(9))
            self.create_text(24, y + 80, text=f"fault ratio {100.0 * f / pos:.1f}%" if pos else "fault ratio —",
                             anchor="w", fill=t["text_dim"], font=t.f_small(9))
            y += 102
        if pos >= total and total:
            totals = {a: s[-1].cum_faults for a, s in res.items()}
            best = min(totals.values())
            winners = [a for a, v in totals.items() if v == best]
            if len(winners) == len(res) and len(res) > 1:
                txt = f"TIE: every algorithm has {best} faults."
            else:
                txt = f"★ BEST: {' & '.join(winners)} with {best} faults."
            self.create_text(4, y + 6, text=txt, anchor="nw", width=w - 12, fill=t["accent"], font=t.f_bold(12))
