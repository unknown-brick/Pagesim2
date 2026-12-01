# PageSim: Page Replacement Simulator (FIFO, LRU, Optimal)

PT 101 – Platform Technologies · Topic 2 · BatState-U Alangilan, CICS
**Group 8 · KAYO BAHALA**

A desktop app (Python + tkinter, standard library only) that simulates three page replacement
algorithms on the same reference string, shows a frame-by-frame trace in the instructor's
practice-sheet format, and compares the results. Nothing is hard-coded: every result is computed
live by `core/algorithms.py`.

## 1. How to set up and run
1. Install **Python 3.10 or newer** (https://www.python.org). On Windows, tick *tcl/tk* during install (it is on by default). On Ubuntu/Debian: `sudo apt install python3-tk`.
2. Download or clone this folder. No `pip install` is needed.
3. Open a terminal inside the folder and run:
   ```
   python main.py
   ```
4. To run the unit tests:
   ```
   python -m unittest discover -s tests -t . -v
   ```

## 2. How to use the program
1. The **Welcome** screen shows a live FIFO demo. Click **Let's go →** (or **Skip intro**).
2. **Set up** the simulation:
   1. Type a reference string (e.g. `7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1`), press **Generate**, or click a preset (Textbook, Belady's, Practice Activity, Worst case, Locality-heavy).
   2. Choose the number of page frames (1–8).
   3. Pick one or more algorithms (at least one).
   4. Press **Start simulation** (or Enter).
3. Watch the simulation. Use the bottom bar: ⏮ ◀ ▶/⏸ ▶ ⏭, the scrubber, and the speed buttons. Click any row of the trace table to jump to that step.
4. Switch algorithm with the tabs at the top (FIFO | LRU | Optimal | Compare).
5. Sidebar: **Start Simulation** (restart) · **New String** · **Select Algorithm** · **Compare** · **Export** (CSV/TXT) · **Tests** · **Settings** (theme, reduce animations, speed). The **?** button opens Help.

Keyboard: `Space` play/pause · `←/→` step · `Home/End` first/last · `1 2 3` algorithm tabs · `4` Compare · `Esc` close pop-up.

## 3. Input and output interpretation
**Input**
- Reference string: whole numbers 0–99, up to 50 pages, separated by commas and/or spaces. `7012` (no separators) is read as `7 0 1 2`. Multi-digit pages need separators (`10, 11, 3`).
- Frames: 1–8.

**Trace table** (same layout as the practice sheet): one row per reference; `Frame 1..N` shows memory *after* that step (`-` = empty); the last column is HIT or FAULT. A bold blue cell is the page just loaded, the small amber `↑n` is the page evicted, a green outlined cell is a hit.

**Totals**: `Hit ratio = hits ÷ total refs`, `Fault ratio = faults ÷ total refs`, final frames, and a TOTAL row (`x HITS · y FAULTS`).

**Compare**: racing bars and a cumulative-fault line chart. The algorithm with the fewest faults gets ★ BEST (ties show TIE).

## 4. Algorithm rules used
| Algorithm | Victim when frames are full |
|---|---|
| FIFO | page loaded the longest ago (hits do not change order) |
| LRU | page whose last use is oldest (hits refresh recency) |
| Optimal | page whose next use is farthest away; if several are never used again, the one **loaded earliest** (FIFO tie-break) |

On a fault with a free frame, the lowest-numbered empty frame is used (no eviction).

## 5. Repository layout
```
main.py              entry point
core/                pure logic, NO tkinter (this is what you explain in the defense)
  algorithms.py      FIFO / LRU / Optimal (one shared loop, commented line by line)
  parser.py          input parsing and validation
  models.py          Step and Summary dataclasses
  selftest.py        acceptance cases used by the in-app Tests screen
ui/                  tkinter interface (theme, widgets, welcome, stage, trace table, compare, dialogs)
reports.py           CSV and TXT export
team.json            group name, member names, roles, GitHub usernames and photo paths (edit this)
assets/members/      member profile pictures (PNG/GIF are shown; other formats via tools/prepare_photos.py)
assets/logo/         team logo: put source.png here, run tools/prepare_logo.py (crops it and makes the sizes)
tools/prepare_photos.py  converts JPG/WEBP photos to 72x72 PNGs (needs: pip install pillow)
tests/               unit tests (algorithms and parser)
docs/test_cases.md   test cases with expected vs actual results
```

## 6. Testing evidence
See `docs/test_cases.md`. Test cases: textbook string (15/12/9), Belady's anomaly (FIFO 9 → 10 faults),
and the instructor's practice sheet (FIFO 10/3, LRU 10/3, Optimal 8/5).

## 7. AI assistance disclosure
Parts of this project (the program structure, the user interface code, and this documentation) were
drafted with help from an AI assistant (Claude by Anthropic) and then reviewed and tested by the group.
All members must be able to explain `core/algorithms.py` and `core/parser.py`. Update this section with
your own words and each member's contribution, as required by the course policy.

## 8. References
- Silberschatz, Galvin, Gagne. *Operating System Concepts* (page replacement chapter).
- Instructor's PT 101 Practice Activity and Final Project guidelines.
