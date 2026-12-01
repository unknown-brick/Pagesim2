"""Main window: owns AppState, the playback controller and builds the screens."""
from __future__ import annotations
import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass, field
from typing import Dict, List

from core.algorithms import ALGOS, run_all
from core.models import Step
from core.parser import PRESETS
from . import dialogs
from .branding import load_logo, logo_bg
from .compare import CompareView
from .readout import Readout
from .stage import Stage
from .theme import Theme, load_settings, save_settings
from .trace_view import TraceView
from .welcome import Welcome
from .widgets import Card, RButton, Scheduler, Scrubber, Segmented, lerp_color, round_rect


@dataclass
class AppState:
    """Everything the app remembers. One instance, owned by App (no globals)."""
    refs: List[int] = field(default_factory=list)
    n_frames: int = 3
    algos: List[str] = field(default_factory=lambda: list(ALGOS))
    text: str = PRESETS["Textbook"][0]
    results: Dict[str, List[Step]] = field(default_factory=dict)
    tab: str = "FIFO"
    pos: int = 0                    # how many references have been revealed (0..N)
    playing: bool = False
    speed: float = 1.0
    reduce_anim: bool = False
    mode: str = "welcome"


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        cfg = load_settings()
        self.theme = Theme(cfg["theme"])
        self.theme.init_fonts()
        self.state = AppState(speed=cfg["speed"], reduce_anim=cfg["reduce_anim"])
        self.sched = Scheduler(root)
        self.welcome = None
        self._timer = None
        root.title("PageSim · Page Replacement Simulator · Group 8")
        root.geometry("1360x860")
        root.minsize(1100, 720)
        for key, fn in [("<space>", self.toggle_play), ("<Right>", self.step_next), ("<Left>", self.step_prev),
                        ("<Home>", lambda: self.seek(0)), ("<End>", lambda: self.seek(len(self.state.refs)))]:
            root.bind(key, lambda e, fn=fn: self._key(fn))
        for i in range(1, 5):
            root.bind(str(i), lambda e, i=i: self._key(lambda: self._tab_by_index(i - 1)))
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.show_welcome({"stage": 1})

    # ------------------------------------------------------------ plumbing
    def _key(self, fn):
        if self.state.mode != "main" or isinstance(self.root.focus_get(), tk.Entry):
            return None
        fn()
        return "break"

    def _clear(self):
        self.pause()
        self.sched.cancel_all()
        for child in self.root.winfo_children():
            child.destroy()
        self.welcome = None
        self.root.configure(bg=self.theme["bg"])

    def quit(self):
        self.sched.cancel_all()
        self.root.destroy()

    def save(self):
        save_settings({"theme": self.theme.name, "speed": self.state.speed, "reduce_anim": self.state.reduce_anim})

    # ------------------------------------------------------------ screens
    def show_welcome(self, init: dict):
        self._clear()
        self.state.mode = "welcome"
        self.welcome = Welcome(self.root, self, init)
        self.welcome.pack(fill="both", expand=True)

    def new_string(self):
        s = self.state
        self.show_welcome({"stage": 2, "text": s.text, "frames": s.n_frames, "algos": s.algos})

    def start_run(self, refs, n_frames, algos, text):
        s = self.state
        s.refs, s.n_frames, s.algos, s.text = list(refs), n_frames, list(algos), text
        s.results = run_all(s.refs, n_frames, s.algos)
        s.tab, s.pos = s.algos[0], 0
        self.build_main()
        self.sched.after(600, self.play)          # auto-start after the screen settles

    def build_main(self):
        self._clear()
        t, s = self.theme, self.state
        s.mode = "main"
        self.root.configure(bg=t["bg"])
        # ---------- sidebar
        side = tk.Frame(self.root, bg=t["sidebar"], width=240)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        size = 15
        while size > 8 and tkfont.Font(family=t.ui, size=size, weight="bold").measure("PAGE REPLACEMENT") > 240 - 44:
            size -= 1                                  # shrink until the title fits the sidebar
        tk.Label(side, text="PAGE REPLACEMENT", bg=t["sidebar"], fg="#FFFFFF", font=(t.ui, size, "bold")).pack(anchor="w", padx=22, pady=(30, 0))
        tk.Label(side, text="SIMULATOR", bg=t["sidebar"], fg=lerp_color("#FFFFFF", t["sidebar"], 0.35),
                 font=t.f_bold(11)).pack(anchor="w", padx=22)
        tk.Label(side, text="PT 101 · Topic 2", bg=t["sidebar"], fg=lerp_color("#FFFFFF", t["sidebar"], 0.45),
                 font=t.f_small(9)).pack(anchor="w", padx=22, pady=(2, 18))
        items = [("▶", "Start Simulation", self.restart, "Restart from the first reference"),
                 ("✎", "New String", self.new_string, "Enter a new reference string"),
                 ("☰", "Select Algorithm", lambda: dialogs.show_select_algo(self), "Choose FIFO / LRU / Optimal"),
                 ("⇆", "Compare", lambda: self.set_tab("Compare"), "Compare all selected algorithms"),
                 ("⤓", "Export", lambda: dialogs.show_export(self), "Save CSV or TXT"),
                 ("✓", "Tests", lambda: dialogs.show_tests(self), "Run built-in tests"),
                 ("⚙", "Settings", lambda: dialogs.show_settings(self), "Theme, animations, speed")]
        self.side_btns = {}
        for icon, label, cmd, tip in items:
            tk.Frame(side, bg=t["sidebar_deep"], height=2).pack(fill="x")
            b = RButton(side, t, label, cmd, "sidebar", 240, 48, icon=icon, radius=0, bg=t["sidebar"], tooltip=tip, anchor="w")
            b.pack(fill="x")
            self.side_btns[label] = b
        tk.Frame(side, bg=t["sidebar_deep"], height=2).pack(fill="x")
        self.side_btns["Compare"].configure_button(enabled=len(s.algos) >= 2)
        logo = load_logo(176)
        self._logo = logo                                   # keep a reference so tk does not drop the image
        if logo is not None:
            bh = logo.height() + 22
            badge = tk.Canvas(side, width=204, height=bh, bg=t["sidebar"], highlightthickness=0)
            badge.pack(side="bottom", pady=22)
            round_rect(badge, 2, 2, 202, bh - 2, 20, fill=logo_bg(logo), outline="#FFFFFF", width=3)
            badge.create_image(102, bh / 2, image=logo)
        else:                                               # no logo files: show the text badge
            badge = tk.Canvas(side, width=204, height=74, bg=t["sidebar"], highlightthickness=0)
            badge.pack(side="bottom", pady=22)
            round_rect(badge, 2, 2, 202, 72, 20, fill=t["sidebar_deep"], outline="#FFFFFF", width=3)
            badge.create_text(102, 24, text="Group 8", fill="#FFFFFF", font=t.f_bold(13))
            badge.create_text(102, 49, text="KAYO BAHALA", fill="#FFFFFF", font=t.f_title(14))
        # ---------- main area
        main = tk.Frame(self.root, bg=t["bg"])
        main.pack(side="left", fill="both", expand=True, padx=26, pady=20)
        head = tk.Frame(main, bg=t["bg"])
        head.pack(fill="x", pady=(0, 14))
        titles = tk.Frame(head, bg=t["bg"])
        titles.pack(side="left")
        tk.Label(titles, text="Simulation", bg=t["bg"], fg=t["text"], font=t.f_title(22)).pack(anchor="w")
        tk.Label(titles, text=f"{len(s.refs)} references · {s.n_frames} frames", bg=t["bg"], fg=t["text_dim"],
                 font=t.f_body(11)).pack(anchor="w")
        tabs = s.algos + (["Compare"] if len(s.algos) >= 2 else [])
        self.tabs = tabs
        self.tab_seg = Segmented(head, t, tabs, s.tab, self.set_tab, seg_w=104, height=42)
        self.tab_seg.pack(side="right")
        # playback row (packed first at the bottom so it never gets squeezed out)
        row = tk.Frame(main, bg=t["bg"])
        row.pack(side="bottom", fill="x", pady=(14, 0))
        self._build_playback(row)
        body = tk.Frame(main, bg=t["bg"])
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=0, minsize=306)
        body.grid_rowconfigure(0, weight=1)
        left = tk.Frame(body, bg=t["bg"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        # single-algorithm view: stage + trace
        self.single = tk.Frame(left, bg=t["bg"])
        sc = Card(self.single, t, pad=6, radius=18)
        sc.configure(height=262)
        sc.pack(fill="x")
        self.stage = Stage(sc.body, t, self.sched)
        self.stage.pack(fill="both", expand=True)
        tc = Card(self.single, t, pad=10, radius=18)
        tc.pack(fill="both", expand=True, pady=(14, 0))
        self.trace = TraceView(tc.body, t, on_jump=self.seek)
        self.trace.pack(fill="both", expand=True)
        # compare view
        self.compare_box = tk.Frame(left, bg=t["bg"])
        cc = Card(self.compare_box, t, pad=10, radius=18)
        cc.pack(fill="both", expand=True)
        top = tk.Frame(cc.body, bg=t["surface"])
        top.pack(fill="x", pady=(0, 6))
        RButton(top, t, "Belady's Anomaly demo", lambda: dialogs.show_belady(self), "ghost", 220, 36, radius=18,
                bg=t["surface"], font=t.f_bold(10)).pack(side="right")
        self.compare = CompareView(cc.body, t)
        self.compare.pack(fill="both", expand=True)
        # readout
        rc = Card(body, t, pad=14, radius=18)
        rc.grid(row=0, column=1, sticky="nsew")
        self.readout = Readout(rc.body, t)
        self.readout.pack(fill="both", expand=True)
        self._load_tab()
        self.refresh(0)

    def _build_playback(self, row):
        t, s = self.theme, self.state
        deep = t["sidebar_deep"]
        pill = Card(row, t, pad=8, radius=30, fill=deep)
        pill.configure(height=76)
        pill.pack(side="left", fill="x", expand=True)
        b = pill.body
        def tb(text, cmd, tip, w=44):
            btn = RButton(b, t, text, cmd, "sidebar", w, 44, radius=22, bg=deep, tooltip=tip, font=t.f_bold(13))
            btn.pack(side="left", padx=2)
            return btn
        tb("⏮", lambda: self.seek(0), "First step (Home)")
        tb("◀", self.step_prev, "Step back (←)")
        self.play_btn = RButton(b, t, "▶", self.toggle_play, "white", 56, 48, radius=24, bg=deep, tooltip="Play / pause (Space)",
                                font=t.f_bold(15))
        self.play_btn.pack(side="left", padx=6)
        tb("▶", self.step_next, "Step forward (→)")
        tb("⏭", lambda: self.seek(len(s.refs)), "Last step (End)")
        self.step_lbl = tk.Label(b, text="", bg=deep, fg="#FFFFFF", font=t.f_mono(12, True), width=8)
        self.step_lbl.pack(side="left", padx=(10, 4))
        sp = Segmented(b, t, ["0.5x", "1x", "2x", "4x"], f"{s.speed:g}x", lambda v: self.set_speed(float(v[:-1])),
                       seg_w=48, height=36, bg=deep, font=t.f_bold(9))
        sp.pack(side="right", padx=(6, 6))
        self.scrub = Scrubber(b, t, self.seek, bg=deep, track=t["sidebar"])
        self.scrub.pack(side="left", fill="x", expand=True, padx=6)
        RButton(row, t, "?", lambda: dialogs.show_help(self), "white", 50, 50, radius=25, bg=t["bg"],
                tooltip="Help & shortcuts", font=t.f_bold(15)).pack(side="left", padx=(14, 0))

    # ------------------------------------------------------------ tabs
    def _tab_by_index(self, i):
        if i < len(self.tabs):
            self.set_tab(self.tabs[i])

    def set_tab(self, name):
        s = self.state
        if s.mode != "main" or name == s.tab:
            return
        if name == "Compare" and len(s.algos) < 2:
            return
        s.tab = name
        self.tab_seg.set(name)
        self._load_tab()
        self.refresh(0)

    def _load_tab(self):
        s = self.state
        if s.tab == "Compare":
            self.single.pack_forget()
            self.compare_box.pack(fill="both", expand=True)
            self.compare.set_run(s.results)
        else:
            self.compare_box.pack_forget()
            self.single.pack(fill="both", expand=True)
            self.stage.set_run(s.n_frames, s.refs, s.tab)
            self.trace.set_run(s.refs, s.n_frames, s.results[s.tab])

    # ------------------------------------------------------------ render current position
    def refresh(self, anim_ms: int = 0):
        s = self.state
        n = len(s.refs)
        if s.tab == "Compare":
            self.compare.set_pos(s.pos)
            self.readout.show_compare(s.results, s.pos, n)
        else:
            steps = s.results[s.tab]
            st = steps[s.pos - 1] if s.pos > 0 else None
            prev = steps[s.pos - 2] if s.pos > 1 else None
            self.stage.show_step(st, prev, anim_ms)
            self.trace.set_pos(s.pos)
            self.readout.show_single(s.tab, st, s.pos, n, s.n_frames)
        self.scrub.set(s.pos, n)
        self.step_lbl.configure(text=f"{s.pos} / {n}")
        self.play_btn.configure_button(text="⏸" if s.playing else "▶")

    # ------------------------------------------------------------ playback controller
    def _delay(self) -> int:
        return int(1100 / self.state.speed)

    def _anim_ms(self) -> int:
        s = self.state
        if s.reduce_anim or s.speed >= 4 or s.tab == "Compare":
            return 0
        return min(520, int(self._delay() * 0.55))

    def play(self):
        s = self.state
        if s.mode != "main":
            return
        if s.pos >= len(s.refs):
            s.pos = 0
            self.refresh(0)
        s.playing = True
        self.play_btn.configure_button(text="⏸")
        self.sched.cancel(self._timer)
        self._timer = self.sched.after(150, self._tick)

    def pause(self):
        self.state.playing = False
        self.sched.cancel(self._timer)
        self._timer = None
        try:
            if self.state.mode == "main":
                self.play_btn.configure_button(text="▶")
        except (tk.TclError, AttributeError):
            pass

    def toggle_play(self):
        self.pause() if self.state.playing else self.play()

    def _tick(self):
        s = self.state
        if not s.playing:
            return
        if s.pos >= len(s.refs):
            self.pause()
            return
        s.pos += 1
        self.refresh(self._anim_ms())
        if s.pos >= len(s.refs):
            self.pause()
        else:
            self._timer = self.sched.after(self._delay(), self._tick)

    def step_next(self):
        self.pause()
        s = self.state
        if s.pos < len(s.refs):
            s.pos += 1
            self.refresh(self._anim_ms())

    def step_prev(self):
        self.pause()
        s = self.state
        if s.pos > 0:
            s.pos -= 1
            self.refresh(0)

    def seek(self, pos: int):
        s = self.state
        s.pos = max(0, min(len(s.refs), pos))
        self.refresh(0)
        if s.playing:
            if s.pos >= len(s.refs):
                self.pause()
            else:
                self.sched.cancel(self._timer)
                self._timer = self.sched.after(self._delay(), self._tick)

    def restart(self):
        self.seek(0)
        self.play()

    # ------------------------------------------------------------ settings
    def set_speed(self, v: float):
        self.state.speed = v
        self.save()
        if self.state.playing:
            self.sched.cancel(self._timer)
            self._timer = self.sched.after(self._delay(), self._tick)

    def set_reduce(self, v: bool):
        self.state.reduce_anim = v
        self.save()

    def toggle_theme(self):
        self.set_theme("dark" if self.theme.name == "light" else "light")

    def set_theme(self, name: str):
        if name == self.theme.name:
            return
        self.theme.name = name
        self.save()
        s = self.state
        if s.mode == "welcome" and self.welcome is not None:
            self.show_welcome(self.welcome.snapshot())
        else:
            pos, was_playing = s.pos, s.playing
            self.build_main()
            s.pos = pos
            self.refresh(0)
            if was_playing and pos < len(s.refs):
                self.play()
