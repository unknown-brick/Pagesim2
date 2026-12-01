"""Compare view: racing fault bars + cumulative fault line chart + winner marker."""
from __future__ import annotations
import tkinter as tk
from typing import Dict, List

from core.models import Step
from .widgets import draw_pill, round_rect

KEY = {"FIFO": "c_fifo", "LRU": "c_lru", "Optimal": "c_optimal"}


class CompareView(tk.Canvas):
    def __init__(self, parent, theme, bg=None):
        super().__init__(parent, highlightthickness=0, bd=0, bg=bg or theme["surface"])
        self.t = theme
        self.results: Dict[str, List[Step]] = {}
        self.pos = 0
        self.bind("<Configure>", lambda e: self.render())

    def set_run(self, results):
        self.results, self.pos = results, 0
        self.render()

    def set_pos(self, pos):
        self.pos = pos
        self.render()

    def render(self):
        t = self.t
        self.delete("all")
        if not self.results:
            return
        w, h = max(self.winfo_width(), 400), max(self.winfo_height(), 300)
        algos = list(self.results)
        n = len(next(iter(self.results.values())))
        done = self.pos >= n and n > 0
        totals = {a: self.results[a][-1].cum_faults for a in algos}
        best = min(totals.values())
        winners = [a for a in algos if totals[a] == best]
        # ----- racing bars
        self.create_text(20, 22, text="Page faults so far (shorter bar = better)", anchor="w",
                         fill=t["text"], font=t.f_section(12))
        bx0, bx1 = 110, w - 190
        for r, a in enumerate(algos):
            y = 54 + r * 46
            sofar = self.results[a][self.pos - 1].cum_faults if self.pos > 0 else 0
            col = t[KEY[a]]
            self.create_text(20, y + 14, text=a, anchor="w", fill=t["text"], font=t.f_bold(11))
            round_rect(self, bx0, y, bx1, y + 28, 14, fill=t["surface_alt"], outline="")
            fw = (bx1 - bx0) * (sofar / n) if n else 0
            if sofar:
                round_rect(self, bx0, y, max(bx0 + 28, bx0 + fw), y + 28, 14, fill=col, outline="")
            self.create_text(bx1 + 12, y + 14, text=f"{sofar} faults", anchor="w", fill=t["text"], font=t.f_bold(11))
            if done and a in winners:
                label = "TIE" if len(winners) == len(algos) and len(algos) > 1 else \
                        ("★ BEST (tie)" if len(winners) > 1 else "★ BEST")
                draw_pill(self, w - 112, y + 2, w - 16, y + 26, label, t["accent_soft"], t["accent"], t, 9)
        # ----- line chart
        top = 54 + len(algos) * 46 + 22
        self.create_text(20, top, text="Cumulative page faults", anchor="w", fill=t["text"], font=t.f_section(12))
        cx0, cx1, cy0, cy1 = 64, w - 30, top + 22, h - 46
        if cy1 - cy0 < 60:
            return
        ymax = max(max(totals.values()), 1)
        for g in range(ymax + 1):
            y = cy1 - (cy1 - cy0) * g / ymax
            if ymax > 12 and g % 2:
                continue
            self.create_line(cx0, y, cx1, y, fill=t["border"])
            self.create_text(cx0 - 8, y, text=str(g), anchor="e", fill=t["text_dim"], font=t.f_small(9))
        for i in range(1, n + 1):
            if n > 20 and i % 5 and i != n:
                continue
            x = cx0 + (cx1 - cx0) * i / n
            self.create_text(x, cy1 + 12, text=str(i), fill=t["text_dim"], font=t.f_small(9))
        self.create_text((cx0 + cx1) / 2, h - 12, text="Reference number", fill=t["text_dim"], font=t.f_small(9))
        self.create_text(14, (cy0 + cy1) / 2, text="Faults", angle=90, fill=t["text_dim"], font=t.f_small(9))
        for a in algos:
            col = t[KEY[a]]
            pts = [(cx0, cy1)]
            for i in range(self.pos):
                pts.append((cx0 + (cx1 - cx0) * (i + 1) / n,
                            cy1 - (cy1 - cy0) * self.results[a][i].cum_faults / ymax))
            if len(pts) > 1:
                self.create_line(*[c for p in pts for c in p], fill=col, width=3, smooth=False,
                                 capstyle="round", joinstyle="round")
                x, y = pts[-1]
                self.create_oval(x - 5, y - 5, x + 5, y + 5, fill=col, outline=t["surface"], width=2)
        lx = w - 30 - 90 * len(algos)
        for a in algos:                                   # legend
            self.create_oval(lx, top - 5, lx + 10, top + 5, fill=t[KEY[a]], outline="")
            self.create_text(lx + 16, top, text=a, anchor="w", fill=t["text"], font=t.f_small(9))
            lx += 90
