"""Plain data classes shared by the logic and the UI. No tkinter here."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class Step:
    """What happened for ONE page reference."""
    index: int                      # 0-based position in the reference string
    page: int                       # the page that was requested
    frames: Tuple[Optional[int], ...]   # frame contents AFTER this step (None = empty)
    hit: bool                       # True = HIT, False = FAULT
    victim: Optional[int]           # page that was evicted (None if no eviction)
    slot: int                       # 0-based frame index that was read or written
    reason: str                     # full-sentence explanation
    cum_hits: int                   # hits so far (including this step)
    cum_faults: int                 # faults so far (including this step)
    loaded_at: Tuple[Optional[int], ...]  # per frame: step index when its page was loaded
    last_used: Tuple[Optional[int], ...]  # per frame: step index when its page was last used


@dataclass(frozen=True)
class Summary:
    """Totals for one finished run."""
    hits: int
    faults: int
    total: int
    hit_ratio: float                # 0..100
    fault_ratio: float              # 0..100
    final_frames: Tuple[Optional[int], ...]
