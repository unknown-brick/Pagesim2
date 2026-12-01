"""Pop-up screens: Help, Tests, Belady's demo, Export, Settings, Select Algorithm."""
from __future__ import annotations
import tkinter as tk
from tkinter import filedialog

import reports
from core.algorithms import ALGOS, simulate, summarize
from core.selftest import BELADY, run_acceptance
from .branding import load_logo, logo_bg
from .team import TeamChart, load_team
from .welcome import AlgoCards
from .widgets import RButton, Segmented, round_rect


class Modal(tk.Toplevel):
    """Themed pop-up window centred over the main window."""

    def __init__(self, app, title: str, w: int, h: int, heading: str = ""):
        t = app.theme
        super().__init__(app.root)
        self.app, self.t = app, t
        self.title(title)
        self.configure(bg=t["bg"])
        self.transient(app.root)
        self.resizable(True, True)
        self._min = (w, h)
        head = tk.Frame(self, bg=t["bg"])
        head.pack(fill="x", padx=24, pady=(20, 8))
        tk.Label(head, text=heading or title, bg=t["bg"], fg=t["text"], font=t.f_title(20)).pack(side="left")
        self.body = tk.Frame(self, bg=t["bg"])
        self.body.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.bind("<Escape>", lambda e: self.destroy())
        self.after_idle(self.fit)
        self.after(50, self._focus)

    def fit(self):
        """Size the window to its content (never smaller than the design size) and centre it."""
        try:
            self.update_idletasks()
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            w = min(max(self._min[0], self.winfo_reqwidth()), sw - 80)
            h = min(max(self._min[1], self.winfo_reqheight()), sh - 120)
            r = self.app.root
            x = max(0, r.winfo_rootx() + (r.winfo_width() - w) // 2)
            y = max(0, r.winfo_rooty() + (r.winfo_height() - h) // 2)
            self.minsize(w, h)
            self.geometry(f"{w}x{h}+{x}+{y}")
        except tk.TclError:
            pass

    def _focus(self):
        try:
            self.focus_set()
        except tk.TclError:
            pass


# ------------------------------------------------------------------ help
def show_help(app):
    m = Modal(app, "Help", 760, 680, "Help & User Guide")
    t = app.theme
    box = tk.Text(m.body, wrap="word", bd=0, relief="flat", bg=t["surface"], fg=t["text"], padx=22, pady=18,
                  font=t.f_body(11), spacing1=2, spacing3=6, highlightthickness=1, highlightbackground=t["border"])
    sb = tk.Scrollbar(m.body, command=box.yview)
    box.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    box.pack(fill="both", expand=True)
    box.tag_configure("h", font=t.f_section(14), foreground=t["accent"], spacing1=14)
    box.tag_configure("b", font=t.f_bold(11))
    box.tag_configure("k", font=t.f_mono(11, True), foreground=t["accent"])
    def H(x): box.insert("end", x + "\n", "h")
    def P(x): box.insert("end", x + "\n")
    def B(label, x): box.insert("end", label, "b"); box.insert("end", " " + x + "\n")
    H("What is page replacement?")
    P("A program uses more pages than the computer has memory frames. When a requested page is not in a "
      "frame (a FAULT), the OS must evict one page to make room. The algorithm decides which one.")
    H("The algorithms")
    B("FIFO:", "evicts the page that has been in memory the longest. Hits do NOT change the order.")
    B("LRU:", "evicts the page that has not been used for the longest time. Hits DO refresh recency.")
    B("Optimal:", "evicts the page whose next use is the farthest in the future (or never).")
    B("Optimal tie-break:", "if several pages are never used again, the one loaded earliest is evicted (FIFO order).")
    B("Empty frames:", "on a fault the lowest-numbered empty frame is filled first; nothing is evicted.")
    H("How to read the trace table")
    P("One row per reference. Columns are Frame 1..N after that step ('-' = empty). The bold blue cell is the page "
      "just loaded; the small amber ↑ number is the page evicted. A green outlined cell is a HIT. "
      "The last column says HIT or FAULT. Click any row to jump to that step.")
    B("Hit ratio", "= hits ÷ total refs.   ")
    B("Fault ratio", "= faults ÷ total refs.")
    H("Input rules")
    P("Pages are whole numbers 0 to 99, up to 50 of them. Separate with commas, spaces or both. "
      "A string with no separators (7012) is read as single digits 7 0 1 2. Multi-digit pages need separators "
      "(10, 11, 3). Frames: 1 to 8.")
    H("Keyboard shortcuts")
    for k, d in [("Space", "play / pause"), ("← / →", "step back / forward"), ("Home / End", "first / last step"),
                 ("1 2 3", "switch algorithm tab"), ("4", "Compare view (2+ algorithms)"), ("Esc", "close a pop-up")]:
        box.insert("end", f"  {k:<12}", "k"); box.insert("end", d + "\n")
    H("About")
    P("PT 101 · Platform Technologies · BatState-U Alangilan, CICS.\nGroup 8 · KAYO BAHALA.\n"
      "Built with Python and tkinter (standard library only). The algorithm code is in core/algorithms.py.")
    box.configure(state="disabled")


# ------------------------------------------------------------------ tests
def show_tests(app):
    m = Modal(app, "Tests", 820, 560, "Built-in Tests")
    t = app.theme
    rows = run_acceptance()
    tk.Label(m.body, text="Expected vs actual page faults. “Actual” is computed live by core/algorithms.py.",
             bg=t["bg"], fg=t["text_dim"], font=t.f_body(10)).pack(anchor="w", pady=(0, 10))
    grid = tk.Frame(m.body, bg=t["surface"], highlightthickness=1, highlightbackground=t["border"])
    grid.pack(fill="x")
    for c, h in enumerate(["Test case"] + list(ALGOS)):
        tk.Label(grid, text=h, bg=t["sidebar"], fg="#FFFFFF", font=t.f_bold(10), padx=10, pady=8,
                 anchor="w").grid(row=0, column=c, sticky="ew")
    grid.grid_columnconfigure(0, weight=1)
    passed = total = 0
    for r, (name, exp, act) in enumerate(rows, start=1):
        bg = t["surface"] if r % 2 else t["row_alt"]
        tk.Label(grid, text=name, bg=bg, fg=t["text"], font=t.f_body(10), padx=10, pady=9, anchor="w").grid(row=r, column=0, sticky="ew")
        for c, (e, a) in enumerate(zip(exp, act), start=1):
            ok = e == a
            total += 1
            passed += ok
            tk.Label(grid, text=f"{'✓' if ok else '✗'}  exp {e} / got {a}", bg=bg,
                     fg=t["hit"] if ok else t["fault"], font=t.f_bold(10), padx=10, pady=9, anchor="w").grid(row=r, column=c, sticky="ew")
    allok = passed == total
    tk.Label(m.body, text=f"{passed} / {total} checks passed" + ("  ✓" if allok else "  ✗"), bg=t["bg"],
             fg=t["hit"] if allok else t["fault"], font=t.f_section(14)).pack(anchor="w", pady=(14, 0))
    tk.Label(m.body, text="Run the full unit tests in a terminal:  python -m unittest discover -s tests -t .",
             bg=t["bg"], fg=t["text_dim"], font=t.f_mono(10)).pack(anchor="w", pady=(6, 0))


# ------------------------------------------------------------------ Belady
def show_belady(app):
    m = Modal(app, "Belady's anomaly", 760, 520, "Belady's Anomaly Demo")
    t = app.theme
    f3 = summarize(simulate(BELADY, 3, "FIFO")).faults
    f4 = summarize(simulate(BELADY, 4, "FIFO")).faults
    tk.Label(m.body, text="Reference string: " + " ".join(map(str, BELADY)) + "   (FIFO)", bg=t["bg"], fg=t["text"],
             font=t.f_mono(11, True)).pack(anchor="w", pady=(0, 12))
    c = tk.Canvas(m.body, height=190, bg=t["bg"], highlightthickness=0)
    c.pack(fill="x")
    def draw(_=None):
        c.delete("all")
        w = max(c.winfo_width(), 500)
        tw = (w - 90) / 2
        for i, (n, f) in enumerate([(3, f3), (4, f4)]):
            x = i * (tw + 90)
            worse = i == 1 and f4 > f3
            round_rect(c, x, 0, x + tw, 180, 18, fill=t["surface"], outline=t["fault"] if worse else t["border"], width=2)
            c.create_text(x + tw / 2, 32, text=f"{n} frames", fill=t["text_dim"], font=t.f_bold(12))
            c.create_text(x + tw / 2, 98, text=str(f), fill=t["fault"] if worse else t["text"], font=t.f_title(56))
            c.create_text(x + tw / 2, 152, text="page faults", fill=t["text_dim"], font=t.f_body(11))
        c.create_text(tw + 45, 90, text="→", fill=t["accent"], font=t.f_title(30))
    c.bind("<Configure>", draw)
    tk.Label(m.body, wraplength=680, justify="left", bg=t["bg"], fg=t["text"], font=t.f_bold(12),
             text=(f"More frames gave MORE faults ({f4} vs {f3}). With FIFO, adding memory can make things worse "
                   "because it evicts by age, not by how useful a page is. LRU and Optimal never do this.")).pack(anchor="w", pady=(16, 14))
    def load():
        m.destroy()
        app.start_run(list(BELADY), 3, list(ALGOS), " ".join(map(str, BELADY)))
    RButton(m.body, t, "Open this in the simulator (3 frames)", load, "primary", 330, 46, radius=23).pack(anchor="w")


# ------------------------------------------------------------------ export
def show_export(app):
    m = Modal(app, "Export", 520, 330, "Export Results")
    t = app.theme
    s = app.state
    status = tk.Label(m.body, text="", bg=t["bg"], fg=t["hit"], font=t.f_bold(10), wraplength=460, justify="left")
    def do(kind):
        ext = ".csv" if kind == "csv" else ".txt"
        path = filedialog.asksaveasfilename(parent=m, defaultextension=ext, initialfile="pagesim_report" + ext,
                                            filetypes=[("CSV file" if kind == "csv" else "Text file", "*" + ext)])
        if not path:
            return
        try:
            if kind == "csv":
                reports.export_csv(path, s.n_frames, s.results)
            else:
                reports.export_txt(path, s.refs, s.n_frames, s.results)
            status.configure(text="✓ Saved: " + path, fg=t["hit"])
        except OSError as e:
            status.configure(text="✗ Could not save: " + str(e), fg=t["fault"])
    tk.Label(m.body, text="Exports every selected algorithm's full trace.", bg=t["bg"], fg=t["text_dim"],
             font=t.f_body(11)).pack(anchor="w", pady=(0, 14))
    RButton(m.body, t, "Export CSV  (opens in Excel)", lambda: do("csv"), "primary", 300, 46, radius=23).pack(anchor="w", pady=4)
    RButton(m.body, t, "Export TXT  (trace report)", lambda: do("txt"), "ghost", 300, 46, radius=23).pack(anchor="w", pady=4)
    status.pack(anchor="w", pady=(12, 0))


# ------------------------------------------------------------------ settings
def show_settings(app):
    m = Modal(app, "Settings", 780, 560, "Settings")
    t, s = app.theme, app.state
    tabs = {"General": tk.Frame(m.body, bg=t["bg"]), "Team": tk.Frame(m.body, bg=t["bg"])}

    def show(name):
        for k, f in tabs.items():
            f.pack_forget()
        tabs[name].pack(fill="both", expand=True, pady=(14, 0))
        m.after_idle(m.fit)
    Segmented(m.body, t, list(tabs), "General", show, seg_w=120).pack(anchor="w")

    # ---------- General
    g = tabs["General"]
    def row(label, hint):
        tk.Label(g, text=label, bg=t["bg"], fg=t["text"], font=t.f_section(13)).pack(anchor="w", pady=(10, 0))
        tk.Label(g, text=hint, bg=t["bg"], fg=t["text_dim"], font=t.f_small(10)).pack(anchor="w", pady=(0, 6))
    row("Theme", "Light or dark. Saved for next time.")
    Segmented(g, t, ["Light", "Dark"], t.name.capitalize(), lambda v: (m.destroy(), app.set_theme(v.lower())),
              seg_w=110).pack(anchor="w")
    row("Reduce animations", "Skips the motion and jumps straight to each final state.")
    Segmented(g, t, ["Off", "On"], "On" if s.reduce_anim else "Off",
              lambda v: app.set_reduce(v == "On"), seg_w=110).pack(anchor="w")
    row("Playback speed", "Also available in the playback bar. At 4x animations are skipped.")
    Segmented(g, t, ["0.5x", "1x", "2x", "4x"], f"{s.speed:g}x", lambda v: app.set_speed(float(v[:-1])),
              seg_w=80).pack(anchor="w")

    # ---------- Team (text comes from team.json)
    team = load_team()
    grp = team["group"]
    f = tabs["Team"]
    box = tk.Frame(f, bg=t["accent_soft"])
    box.pack(fill="x")
    logo = load_logo(150)
    if logo is not None:
        m._logo = logo                                      # keep a reference so tk does not drop the image
        tk.Label(box, image=logo, bg=logo_bg(logo), bd=0).pack(side="right", padx=14, pady=10)
    info = tk.Frame(box, bg=t["accent_soft"])
    info.pack(side="left", fill="x", expand=True)
    tk.Label(info, text=f"{grp['name']} · {grp['tagline']}", bg=t["accent_soft"], fg=t["text"], font=t.f_bold(13),
             anchor="w", padx=16, pady=10).pack(fill="x")
    tk.Label(info, text=f"{grp['subject']}\n{grp['school']}", bg=t["accent_soft"], fg=t["text_dim"],
             font=t.f_body(10), justify="left", anchor="w", padx=16).pack(fill="x", pady=(0, 10))
    tk.Label(f, text="Member flowchart and roles", bg=t["bg"], fg=t["text"], font=t.f_section(13)).pack(anchor="w", pady=(14, 6))
    TeamChart(f, t, team["members"]).pack(fill="x")
    tk.Label(f, text="Group 8 Roles, Names, and Github usernames.",
             bg=t["bg"], fg=t["text_dim"], font=t.f_small(9)).pack(anchor="w", pady=(8, 0))
    show("General")


# ------------------------------------------------------------------ select algorithm
def show_select_algo(app):
    m = Modal(app, "Select Algorithm", 560, 400, "Select Algorithms")
    t, s = app.theme, app.state
    tk.Label(m.body, text="Pick one or more. Two or more unlock the Compare view.", bg=t["bg"], fg=t["text_dim"],
             font=t.f_body(11)).pack(anchor="w", pady=(0, 10))
    chosen = {"v": list(s.algos)}
    AlgoCards(m.body, t, s.algos, lambda sel: chosen.update(v=sel), t["bg"]).pack(fill="x")
    def apply():
        m.destroy()
        app.start_run(s.refs, s.n_frames, chosen["v"], s.text)
    RButton(m.body, t, "Apply and restart", apply, "primary", 220, 46, radius=23).pack(anchor="w", pady=(16, 0))
