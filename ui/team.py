"""Team info (from team.json) and the member flowchart shown in Settings > Team.

Edit team.json to change names, roles and the group text. Put profile pictures (PNG or GIF,
square works best) in assets/members/ and point "photo" at them. A missing photo shows initials.
"""
from __future__ import annotations
import json
import os
import tkinter as tk
import webbrowser
from typing import Dict, List

from .widgets import round_rect

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEAM_FILE = os.path.join(ROOT, "team.json")

DEFAULT_TEAM = {
    "group": {"name": "Group 8", "tagline": "KAYO BAHALA",
              "subject": "PT 101 · Platform Technologies · ",
              "school": "Batangas State University, Alangilan Campus · CICS"},
    "members": [{"name": f"Member {i} Name", "role": "Role", "task": "", "github": "", "photo": ""} for i in range(1, 6)],
}


def load_team() -> Dict:
    """Read team.json; fall back to placeholders if the file is missing or broken."""
    try:
        with open(TEAM_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        group = {**DEFAULT_TEAM["group"], **data.get("group", {})}
        members = [{"name": "", "role": "", "task": "", "github": "", "photo": "", **m} for m in data.get("members", [])][:5]
        return {"group": group, "members": members or DEFAULT_TEAM["members"]}
    except (OSError, ValueError, TypeError, AttributeError):
        return DEFAULT_TEAM


def _initials(name: str, index: int) -> str:
    words = name.split()
    if not words or name.lower().startswith("member "):
        return str(index + 1)
    return (words[0][0] + words[-1][0]).upper() if len(words) > 1 else words[0][:2].upper()


class Avatar(tk.Canvas):
    """Round profile picture. Uses the photo if it loads, otherwise a coloured circle with initials."""

    def __init__(self, parent, theme, member: dict, index: int, d: int, bg: str):
        super().__init__(parent, width=d, height=d, bg=bg, highlightthickness=0, bd=0)
        self._img = None
        path = ""
        photo = member.get("photo", "")
        if photo:
            base = os.path.join(ROOT, photo)
            # tkinter only reads PNG/GIF, so a .jpg/.webp falls back to a .png with the same name
            for cand in (base, os.path.splitext(base)[0] + ".png"):
                if os.path.isfile(cand) and cand.lower().endswith((".png", ".gif")):
                    path = cand
                    break
        if path:
            try:
                img = tk.PhotoImage(file=path)
                k = max(1, min(img.width(), img.height()) // d)
                self._img = img.subsample(k, k) if k > 1 else img
            except tk.TclError:
                self._img = None
        c = d / 2
        if self._img is not None:
            self.create_image(c, c, image=self._img)
            # circular mask: a very thick ring in the background colour hides everything outside the circle
            self.create_oval(c - 1.5 * d, c - 1.5 * d, c + 1.5 * d, c + 1.5 * d, outline=bg, width=2 * d)
            self.create_oval(1, 1, d - 1, d - 1, outline=theme["accent"], width=3)
        else:
            self.create_oval(1, 1, d - 1, d - 1, fill=theme["accent"], outline=theme["accent"])
            self.create_text(c, c, text=_initials(member.get("name", ""), index), fill="#FFFFFF",
                             font=theme.f_bold(max(9, int(d * 0.32))))


class TeamChart(tk.Canvas):
    """Flowchart: the leader on top, the other members connected underneath."""

    def __init__(self, parent, theme, members: List[dict], bg=None):
        super().__init__(parent, width=720, height=360, bg=bg or theme["bg"], highlightthickness=0, bd=0)
        self.t, self.members = theme, members
        self._wins: List[tk.Widget] = []
        self.bind("<Configure>", lambda e: self.render())

    def render(self):
        t = self.t
        self.delete("all")
        for wdg in self._wins:
            wdg.destroy()
        self._wins = []
        w = max(self.winfo_width(), 560)
        if not self.members:
            return
        lead, kids = self.members[0], self.members[1:]
        # ---- leader node
        lw, lh, ly = min(340, w - 40), 128, 8
        lx = (w - lw) / 2
        self._node(lx, ly, lw, lh, lead, 0, leader=True)
        # ---- children nodes
        n = max(1, len(kids))
        gap = 14
        cw = min(168, (w - 2 * 12 - gap * (n - 1)) / n)
        total = n * cw + (n - 1) * gap
        x0 = (w - total) / 2
        cy, ch = ly + lh + 52, 222
        bus_y = ly + lh + 26
        line = t["accent"]
        self.create_line(w / 2, ly + lh, w / 2, bus_y, fill=line, width=2)
        centers = [x0 + i * (cw + gap) + cw / 2 for i in range(len(kids))]
        if centers:
            self.create_line(min(centers + [w / 2]), bus_y, max(centers + [w / 2]), bus_y, fill=line, width=2)
        for i, (m, cx) in enumerate(zip(kids, centers)):
            self.create_line(cx, bus_y, cx, cy, fill=line, width=2, arrow="last", arrowshape=(9, 11, 4))
            self._node(cx - cw / 2, cy, cw, ch, m, i + 1)
        self.configure(height=int(cy + ch + 10))

    def _text_flow(self, cx, top, w, m, anchor, align_color_leader=False, justify="center"):
        """Stack name, @github, role and task so long text never overlaps. Returns the bottom y."""
        t = self.t
        user = m.get("github", "").strip().lstrip("@")
        rows = [(m.get("name", "").strip(), t["text"], t.f_bold(11), 3, None),
                (f"@{user}" if user else "", t["text_dim"], t.f_mono(9, True), 3, user),
                (m.get("role", ""), t["accent"], t.f_bold(10), 4, None),
                (m.get("task", ""), t["text_dim"], t.f_small(9), 0, None)]
        cur = top
        for text, color, font, gap, link in rows:
            if not text:
                continue
            it = self.create_text(cx, cur, text=text, anchor=anchor, fill=color, font=font, width=w, justify=justify)
            if link:                                   # click @username to open the GitHub profile
                self.tag_bind(it, "<Button-1>", lambda e, u=link: webbrowser.open(f"https://github.com/{u}"))
                self.tag_bind(it, "<Enter>", lambda e: self.configure(cursor="hand2"))
                self.tag_bind(it, "<Leave>", lambda e: self.configure(cursor=""))
            cur = self.bbox(it)[3] + gap
        return cur

    def _node(self, x, y, w, h, m, index, leader=False):
        t = self.t
        fill = t["accent_soft"] if leader else t["surface"]
        round_rect(self, x, y, x + w, y + h, 16, fill=fill, outline=t["accent"] if leader else t["border"], width=2)
        d = 72
        av = Avatar(self, t, m, index, d, fill)
        self._wins.append(av)
        if leader:
            self.create_window(x + 18 + d / 2, y + h / 2, window=av)
            tx = x + 18 + d + 14
            self._text_flow(tx, y + 12, w - (tx - x) - 12, m, "nw", justify="left")
        else:
            self.create_window(x + w / 2, y + 16 + d / 2, window=av)
            self._text_flow(x + w / 2, y + 16 + d + 10, w - 14, m, "n")
