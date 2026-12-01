"""Welcome flow: animated hero, then a 3-step setup (reference string, frames, algorithms)."""
from __future__ import annotations
import time
import tkinter as tk
import tkinter.font as tkfont
from typing import Callable, List, Optional

from core.algorithms import ALGOS, simulate
from core.parser import MAX_FRAMES, PRESETS, generate_refs, parse_refs
from .branding import load_logo, logo_bg
from .stage import Stage
from .widgets import (Card, RButton, Scheduler, Segmented, draw_chip, ease_out, lerp_color,
                      round_rect)

RULES = {
    "FIFO": ("⇄", "Evicts the page that has been in memory the longest."),
    "LRU": ("↻", "Evicts the page that has not been used for the longest time."),
    "Optimal": ("◎", "Evicts the page needed farthest in the future."),
}


# ================================================================ algorithm cards
class AlgoCards(tk.Frame):
    """Three selectable cards (at least one must stay selected)."""

    def __init__(self, parent, theme, selected, on_change: Callable[[List[str]], None], bg):
        super().__init__(parent, bg=bg)
        self.t, self.selected, self.on_change = theme, list(selected), on_change
        self.cards = {}
        for a in ALGOS:
            c = tk.Canvas(self, height=56, highlightthickness=0, bd=0, bg=bg, cursor="hand2")
            c.pack(fill="x", pady=3)
            c.bind("<Configure>", lambda e, a=a: self._draw(a))
            c.bind("<Button-1>", lambda e, a=a: self._toggle(a))
            self.cards[a] = c

    def _toggle(self, a):
        if a in self.selected:
            if len(self.selected) == 1:          # keep at least one
                return
            self.selected.remove(a)
        else:
            self.selected = [x for x in ALGOS if x in self.selected or x == a]
        for x in ALGOS:
            self._draw(x)
        self.on_change(list(self.selected))

    def _draw(self, a):
        t, c = self.t, self.cards[a]
        c.delete("all")
        w = max(c.winfo_width(), 200)
        on = a in self.selected
        round_rect(c, 1, 1, w - 1, 55, 14, fill=t["accent_soft"] if on else t["surface_alt"],
                   outline=t["accent"] if on else t["border"], width=2 if on else 1)
        c.create_oval(14, 12, 46, 44, fill=t["accent"] if on else t["border"], outline="")
        c.create_text(30, 28, text=RULES[a][0], fill="#FFFFFF", font=t.f_bold(14))
        c.create_text(60, 19, text=a, anchor="w", fill=t["text"], font=t.f_bold(12))
        c.create_text(60, 38, text=RULES[a][1], anchor="w", fill=t["text_dim"], font=t.f_small(9), width=w - 120)
        c.create_text(w - 22, 28, text="✓" if on else "", fill=t["accent"], font=t.f_bold(14))


# ================================================================ welcome
class Welcome(tk.Frame):
    def __init__(self, parent, app, init: dict):
        t = app.theme
        super().__init__(parent, bg=t["bg"])
        self.app, self.t = app, t
        self.sched = Scheduler(self)
        self.stage_no = init.get("stage", 1)
        self.text = tk.StringVar(value=init.get("text", PRESETS["Textbook"][0]))
        self.frames_n = init.get("frames", 3)
        self.algos = list(init.get("algos", ALGOS))
        self._slide_key = None
        self._demo_key = None
        self.parsed = parse_refs(self.text.get())
        self.hero = self._build_hero()
        self.setup = self._build_setup()
        if self.stage_no == 1:
            self.hero.place(x=0, y=0, relwidth=1, relheight=1)
            self.after(300, self._demo_start)
        else:
            self.setup.place(x=0, y=0, relwidth=1, relheight=1)
        self._validate()
        self.bind("<Destroy>", lambda e: self.sched.cancel_all() if e.widget is self else None)

    def snapshot(self) -> dict:
        return dict(stage=self.stage_no, text=self.text.get(), frames=self.frames_n, algos=list(self.algos))

    # ------------------------------------------------------------ stage 1: hero
    def _build_hero(self):
        t = self.t
        hero = tk.Frame(self, bg=t["bg"])
        hero.grid_columnconfigure(0, weight=46, uniform="h")
        hero.grid_columnconfigure(1, weight=54, uniform="h")
        hero.grid_rowconfigure(0, weight=1)
        left = tk.Canvas(hero, bg=t["sidebar"], highlightthickness=0, bd=0)
        left.grid(row=0, column=0, sticky="nsew")
        right = tk.Frame(hero, bg=t["bg"])
        right.grid(row=0, column=1, sticky="nsew")
        # buttons living on the blue panel
        self.go_btn = RButton(left, t, "Let's go  →", lambda: self.go_stage(2), "white", 200, 54, radius=27,
                              bg=t["sidebar"], font=t.f_bold(13))
        self.skip_btn = RButton(left, t, "Skip intro", lambda: self.go_stage(2, animate=False), "sidebar",
                                110, 40, bg=t["sidebar"], font=t.f_body(11))
        self._l_go = left.create_window(0, 0, window=self.go_btn, anchor="nw")
        self._l_skip = left.create_window(0, 0, window=self.skip_btn, anchor="nw")
        left.bind("<Configure>", lambda e: self._draw_left(left))
        self.left = left
        # right: theme toggle + demo card
        top = tk.Frame(right, bg=t["bg"])
        top.pack(fill="x", padx=28, pady=(20, 0))
        RButton(top, t, "◐", self.app.toggle_theme, "icon", 44, 40, radius=20, tooltip="Toggle light / dark").pack(side="right")
        tk.Label(top, text="LIVE DEMO", bg=t["bg"], fg=t["text_dim"], font=t.f_bold(10)).pack(side="left")
        card = Card(right, t, pad=14, radius=22)
        card.pack(fill="both", expand=True, padx=28, pady=(14, 28))
        hdr = tk.Frame(card.body, bg=t["surface"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="FIFO in action", bg=t["surface"], fg=t["text"], font=t.f_section(15)).pack(side="left")
        self.demo_counts = tk.Label(hdr, text="Hits 0  ·  Faults 0", bg=t["surface"], fg=t["text_dim"],
                                    font=t.f_mono(12, True))
        self.demo_counts.pack(side="right")
        self.demo_reason = tk.Label(card.body, text="", bg=t["surface"], fg=t["text_dim"], font=t.f_body(11),
                                    wraplength=520, justify="left", anchor="w")
        self.demo_reason.pack(fill="x", pady=(6, 0), side="bottom")
        self.demo_stage = Stage(card.body, t, self.sched, bg=t["surface"], show_title=False)
        self.demo_stage.pack(fill="both", expand=True)
        self.demo_refs = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3]
        self.demo_steps = simulate(self.demo_refs, 3, "FIFO")
        self.demo_stage.set_run(3, self.demo_refs, "FIFO")
        self.demo_i = 0
        return hero

    def _draw_left(self, c: tk.Canvas):
        """Draw the blue panel. Everything scales with the window so the text never gets cut off."""
        t = self.t
        c.delete("txt", "foot")
        w, h = max(c.winfo_width(), 300), max(c.winfo_height(), 400)
        s = max(0.7, min(1.7, min(w / 640, h / 780)))            # scale factor from the panel size
        x = int(max(30, w * 0.08))
        maxw = w - 2 * x
        soft = lerp_color("#FFFFFF", t["sidebar"], 0.25)

        def font(size, weight="normal"):
            return (t.ui, max(7, round(size * s)), weight)

        def height_of(item):
            b = c.bbox(item)
            return (b[3] - b[1]) if b else 0

        # title: shrink until the longest line fits the panel width
        tsize = round(38 * s)
        while tsize > 14 and tkfont.Font(family=t.ui, size=tsize, weight="bold").measure("Page Replacement") > maxw:
            tsize -= 1
        tfont = (t.ui, tsize, "bold")
        y = 20
        # pill
        pf = tkfont.Font(family=t.ui, size=max(7, round(9 * s)), weight="bold")
        label = "PT 101 · PLATFORM TECHNOLOGIES"
        pw, ph = min(maxw, pf.measure(label) + int(36 * s)), int(32 * s)
        round_rect(c, x, y, x + pw, y + ph, ph / 2, fill=t["sidebar_deep"], outline="", tags="txt")
        c.create_text(x + pw / 2, y + ph / 2, text=label, fill="#FFFFFF", font=font(9, "bold"), tags="txt")
        y += ph + int(26 * s)
        for line in ("Page Replacement", "Simulator"):
            it = c.create_text(x, y, text=line, anchor="nw", fill="#FFFFFF", font=tfont, tags="txt")
            y += height_of(it) + int(2 * s)
        y += int(14 * s)
        it = c.create_text(x, y, anchor="nw", width=maxw, fill=soft, font=font(13), tags="txt",
                           text="Watch FIFO, LRU and Optimal decide which page to evict, one reference at a time, "
                                "with every step explained.")
        y += height_of(it) + int(18 * s)
        for line in ("Compare all three algorithms side by side", "Belady's anomaly demo and built-in tests"):
            it = c.create_text(x, y, anchor="nw", width=maxw, text="✓  " + line, fill="#FFFFFF", font=font(11), tags="txt")
            y += height_of(it) + int(8 * s)
        y += int(18 * s)
        bw, bh = int(200 * s), int(54 * s)
        self.go_btn.resize(bw, bh, font(13, "bold"))
        self.skip_btn.resize(int(110 * s), int(40 * s), font(11))
        content_bottom = y + bh
        # footer: team logo on a white card (falls back to text if the logo files are missing)
        logo = load_logo(int(220 * s))
        self._logo = logo                                  # keep a reference so tk does not drop the image
        if logo is not None:
            pad = int(8 * s)
            fw, fh = logo.width() + 2 * pad, logo.height() + 2 * pad
            fy = h - fh - int(24 * s)
            round_rect(c, x, fy, x + fw, fy + fh, int(14 * s), fill=logo_bg(logo), outline="", tags="foot")
            c.create_image(x + fw / 2, fy + fh / 2, image=logo, tags="foot")
            c.create_text(x + fw + int(14 * s), fy + fh / 2, text="PLATFORM TECHNOLOGIES", anchor="w", fill=soft,
                          font=font(9), tags="foot")
        else:
            ff = tkfont.Font(family=t.ui, size=max(7, round(10 * s)), weight="bold")
            fw, fh = ff.measure("KAYO BAHALA Group 8") + int(40 * s), int(38 * s)
            fy = h - fh - int(28 * s)
            round_rect(c, x, fy, x + fw, fy + fh, fh / 2, fill="", outline="#FFFFFF", width=2, tags="foot")
            c.create_text(x + fw / 2, fy + fh / 2, text="KAYO BAHALA Group 8", fill="#FFFFFF",
                          font=font(10, "bold"), tags="foot")
        # centre the content block between the top and the footer
        dy = max(0, (fy - content_bottom) // 2 - 10)
        c.move("txt", 0, dy)
        by = y + dy
        c.coords(self._l_go, x, by)
        c.coords(self._l_skip, x + bw + int(14 * s), by + (bh - int(40 * s)) // 2)

    # ------------------------------------------------------------ hero demo loop
    def _demo_start(self):
        self.sched.cancel(self._demo_key)
        self._demo_key = self.sched.after(600, self._demo_tick)

    def _demo_stop(self):
        self.sched.cancel(self._demo_key)

    def _demo_tick(self):
        if self.stage_no != 1:
            return
        n = len(self.demo_steps)
        if self.demo_i >= n:                       # finished: pause, then loop
            self.demo_i = 0
            self.demo_stage.show_step(None, None, 0)
            self.demo_counts.configure(text="Hits 0  ·  Faults 0")
            self.demo_reason.configure(text="")
            self._demo_key = self.sched.after(1200, self._demo_tick)
            return
        st = self.demo_steps[self.demo_i]
        prev = self.demo_steps[self.demo_i - 1] if self.demo_i else None
        ms = 0 if self.app.state.reduce_anim else 520
        self.demo_stage.show_step(st, prev, ms)
        self.demo_counts.configure(text=f"Hits {st.cum_hits}  ·  Faults {st.cum_faults}")
        self.demo_reason.configure(text=st.reason)
        self.demo_i += 1
        self._demo_key = self.sched.after(1500 if self.demo_i < n else 2600, self._demo_tick)

    # ------------------------------------------------------------ stage 2: setup
    def _build_setup(self):
        t = self.t
        f = tk.Frame(self, bg=t["bg"])
        top = tk.Frame(f, bg=t["bg"])
        top.pack(fill="x", padx=40, pady=(24, 0))
        tk.Label(top, text="Set up your simulation", bg=t["bg"], fg=t["text"], font=t.f_title(24)).pack(side="left")
        RButton(top, t, "◐", self.app.toggle_theme, "icon", 44, 40, radius=20, tooltip="Toggle light / dark").pack(side="right")
        self.stepper = tk.Canvas(f, height=72, bg=t["bg"], highlightthickness=0, bd=0)
        self.stepper.pack(fill="x", padx=40, pady=(8, 0))
        self.stepper.bind("<Configure>", lambda e: self._draw_stepper())
        cols = tk.Frame(f, bg=t["bg"])
        cols.pack(fill="both", expand=True, padx=40, pady=(4, 0))
        cols.grid_columnconfigure(0, weight=58, uniform="c")
        cols.grid_columnconfigure(1, weight=42, uniform="c")
        cols.grid_rowconfigure(0, weight=0)
        # ---- 1) reference string card
        c1 = Card(cols, t, pad=18, radius=18)
        c1.configure(height=520)
        c1.grid(row=0, column=0, sticky="new", padx=(0, 10))
        b = c1.body
        tk.Label(b, text="1   Reference String", bg=t["surface"], fg=t["text"], font=t.f_section(14)).pack(anchor="w")
        tk.Label(b, text="Pages separated by commas or spaces. “7012” is read as 7 0 1 2.", bg=t["surface"],
                 fg=t["text_dim"], font=t.f_body(10)).pack(anchor="w", pady=(2, 10))
        ef = Card(b, t, pad=8, radius=12, fill=t["surface_alt"], bg=t["surface"])
        ef.configure(height=50)
        ef.pack(fill="x")
        self.entry = tk.Entry(ef.body, textvariable=self.text, bd=0, relief="flat", bg=t["surface_alt"], fg=t["text"],
                              insertbackground=t["text"], font=t.f_mono(14), highlightthickness=0)
        self.entry.pack(fill="both", expand=True, pady=2)
        self.text.trace_add("write", lambda *a: self._validate())
        self.entry.bind("<Return>", lambda e: self._start())
        grid = tk.Frame(b, bg=t["surface"])
        grid.pack(fill="x", pady=(12, 0))
        names = ["↻ Generate"] + list(PRESETS)
        for i, name in enumerate(names):
            cmd = self._generate if i == 0 else (lambda n=name: self._preset(n))
            RButton(grid, t, name, cmd, "primary" if i == 0 else "ghost", 150, 34, radius=17, bg=t["surface"],
                    font=t.f_bold(10)).grid(row=i // 3, column=i % 3, padx=(0, 8), pady=4, sticky="w")
        self.preview = tk.Canvas(b, height=84, bg=t["surface"], highlightthickness=0, bd=0)
        self.preview.pack(fill="x", pady=(10, 0))
        self.preview.bind("<Configure>", lambda e: self._draw_preview())
        self.msg = tk.Label(b, text="", bg=t["surface"], font=t.f_bold(10), anchor="w", justify="left")
        self.msg.pack(fill="x", pady=(4, 0))
        self.info = tk.Label(b, text="", bg=t["accent_soft"], fg=t["text"], font=t.f_body(10), justify="left",
                             anchor="w", padx=14, pady=10, wraplength=520)
        self.info.pack(fill="x", pady=(10, 0))
        # ---- 2) frames + 3) algorithms
        right = tk.Frame(cols, bg=t["bg"])
        right.grid(row=0, column=1, sticky="new", padx=(10, 0))
        c2 = Card(right, t, pad=18, radius=18)
        c2.configure(height=182)
        c2.pack(fill="x")
        tk.Label(c2.body, text="2   Page Frames", bg=t["surface"], fg=t["text"], font=t.f_section(14)).pack(anchor="w")
        tk.Label(c2.body, text="How many frames fit in memory (1 to 8).", bg=t["surface"], fg=t["text_dim"],
                 font=t.f_body(10)).pack(anchor="w", pady=(2, 8))
        self.seg = Segmented(c2.body, t, [str(i) for i in range(1, MAX_FRAMES + 1)], str(self.frames_n),
                             self._frames_changed, seg_w=40, bg=t["surface"])
        self.seg.pack(anchor="w")
        tk.Label(c2.body, text="Tip: more frames ≠ always fewer faults (Belady's anomaly).", bg=t["surface"],
                 fg=t["text_dim"], font=t.f_small(9)).pack(anchor="w", pady=(6, 0))
        c3 = Card(right, t, pad=18, radius=18)
        c3.configure(height=324)
        c3.pack(fill="x", pady=(14, 0))
        tk.Label(c3.body, text="3   Algorithms", bg=t["surface"], fg=t["text"], font=t.f_section(14)).pack(anchor="w", pady=(0, 6))
        AlgoCards(c3.body, t, self.algos, self._algos_changed, t["surface"]).pack(fill="x")
        # ---- bottom bar
        bar = tk.Frame(f, bg=t["bg"])
        bar.pack(fill="x", padx=40, pady=18)
        RButton(bar, t, "←  Back", lambda: self.go_stage(1), "ghost", 120, 48, radius=24).pack(side="left")
        self.summary = tk.Label(bar, text="", bg=t["bg"], fg=t["text_dim"], font=t.f_body(11))
        self.summary.pack(side="left", padx=18)
        self.start_btn = RButton(bar, t, "Start simulation  →", self._start, "primary", 240, 52, radius=26,
                                 font=t.f_bold(13))
        self.start_btn.pack(side="right")
        return f

    # ------------------------------------------------------------ setup behaviour
    def _generate(self):
        self.text.set(" ".join(map(str, generate_refs())))

    def _preset(self, name):
        text, frames = PRESETS[name]
        self.text.set(text)
        self.frames_n = frames
        self.seg.set(str(frames))
        self._validate()

    def _frames_changed(self, v):
        self.frames_n = int(v)
        self._validate()

    def _algos_changed(self, sel):
        self.algos = sel
        self._validate()

    def _validate(self):
        r = parse_refs(self.text.get())
        self.parsed = r
        if hasattr(self, "msg"):
            if r.error:
                self.msg.configure(text="✗  " + r.error, fg=self.t["fault"])
            elif r.note:
                self.msg.configure(text="ℹ  " + r.note, fg=self.t["text_dim"])
            else:
                self.msg.configure(text="✓  Looks good: %d pages." % len(r.refs), fg=self.t["hit"])
            if r.ok:
                u = len(set(r.refs))
                self.info.configure(text=f"{len(r.refs)} pages, {u} unique.  With {u} or more frames nothing is ever "
                                         f"evicted; with fewer, the algorithm has to choose a victim.")
            else:
                self.info.configure(text="Tip: try a preset above, or press Generate for a random string.")
            self._draw_preview()
            self._draw_stepper()
            self.start_btn.configure_button(enabled=r.ok)
            self.summary.configure(text=(f"{len(r.refs)} pages · {self.frames_n} frames · " + ", ".join(self.algos))
                                   if r.ok else "Fix the reference string to continue")

    def _draw_preview(self):
        t, c = self.t, self.preview
        c.delete("all")
        w = max(c.winfo_width(), 200)
        refs = self.parsed.refs if self.parsed.ok else []
        if not refs:
            c.create_text(4, 10, text="Your parsed pages will appear here.", anchor="w", fill=t["text_dim"], font=t.f_small(10))
            return
        size, gap = 28, 6
        per = max(1, int((w - 4) // (size + gap)))
        for i, p in enumerate(refs):
            r, k = divmod(i, per)
            if r >= 3:
                c.create_text(4 + (size + gap) * 0, 3 * (size + gap) + 4, text="…", fill=t["text_dim"], anchor="w")
                break
            draw_chip(c, 4 + size / 2 + k * (size + gap), size / 2 + 2 + r * (size + gap), p, size,
                      t["accent_soft"], t["accent"], t, font_size=10)

    def _draw_stepper(self):
        t, c = self.t, self.stepper
        c.delete("all")
        w = max(c.winfo_width(), 600)
        labels = ["Reference", "Frames", "Algorithms"]
        valid = [self.parsed.ok, True, len(self.algos) >= 1]
        span = min(560, w - 80)
        x0 = (w - span) / 2
        for i, lab in enumerate(labels):
            x = x0 + i * span / 2
            if i:
                c.create_line(x - span / 2 + 22, 24, x - 22, 24, fill=t["border"], width=3)
            c.create_oval(x - 18, 6, x + 18, 42, fill=t["hit"] if valid[i] else t["accent"], outline="")
            c.create_text(x, 24, text="✓" if valid[i] else str(i + 1), fill="#FFFFFF", font=t.f_bold(12))
            c.create_text(x, 58, text=lab, fill=t["text"], font=t.f_bold(10))

    def _start(self):
        if self.parsed.ok:
            self.app.start_run(self.parsed.refs, self.frames_n, self.algos, self.text.get())

    # ------------------------------------------------------------ slide transition (~250 ms)
    def go_stage(self, to: int, animate: bool = True):
        if to == self.stage_no:
            return
        self.sched.cancel(self._slide_key)
        W = max(self.winfo_width(), 1)
        inc, out = (self.setup, self.hero) if to == 2 else (self.hero, self.setup)
        direction = 1 if to == 2 else -1
        self.stage_no = to
        if to == 2:
            self._demo_stop()
        else:
            self._demo_start()
        if not animate or self.app.state.reduce_anim:
            out.place_forget()
            inc.place(x=0, y=0, relwidth=1, relheight=1)
        else:
            inc.place(x=direction * W, y=0, relwidth=1, relheight=1)
            inc.lift()
            t0 = time.perf_counter()

            def tick():
                p = min(1.0, (time.perf_counter() - t0) / 0.25)
                k = ease_out(p)
                inc.place(x=int(direction * W * (1 - k)), y=0, relwidth=1, relheight=1)
                out.place(x=int(-direction * W * k), y=0, relwidth=1, relheight=1)
                if p < 1.0:
                    self._slide_key = self.sched.after(16, tick)
                else:
                    out.place_forget()
            tick()
        if to == 2:
            self.after(280, lambda: self.entry.focus_set() if self.entry.winfo_exists() else None)
