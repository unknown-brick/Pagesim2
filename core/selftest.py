"""Built-in acceptance cases used by the in-app Tests screen. Results are always computed live."""
from __future__ import annotations
from typing import List, Tuple

from .algorithms import ALGOS, run_all, summarize

TEXTBOOK = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
PRACTICE = [3, 1, 4, 2, 1, 5, 6, 2, 4, 7, 1, 8, 3]

# (name, refs, frames, expected faults for FIFO, LRU, Optimal)
ACCEPTANCE = [
    ("Textbook (20 refs, 3 frames)", TEXTBOOK, 3, (15, 12, 9)),
    ("Belady's anomaly, 3 frames", BELADY, 3, (9, 10, 7)),
    ("Belady's anomaly, 4 frames", BELADY, 4, (10, 8, 6)),
    ("Instructor practice sheet (5 frames)", PRACTICE, 5, (10, 10, 8)),
    ("1 frame: only repeats can hit", [1, 2, 2, 3, 3, 1], 1, (4, 4, 4)),
    ("Frames >= unique pages (no eviction)", [1, 2, 3, 1, 2, 3, 4], 8, (4, 4, 4)),
    ("All identical pages", [5] * 10, 3, (1, 1, 1)),
]


def run_acceptance() -> List[Tuple[str, Tuple[int, ...], Tuple[int, ...]]]:
    """Return [(case name, expected faults, actual faults)] - actual comes from the real algorithms."""
    rows = []
    for name, refs, n, expected in ACCEPTANCE:
        res = run_all(refs, n)
        actual = tuple(summarize(res[a]).faults for a in ALGOS)
        rows.append((name, expected, actual))
    return rows
