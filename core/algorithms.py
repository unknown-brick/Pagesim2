"""Page replacement algorithms: FIFO, LRU and Optimal.

Pure Python logic - this file never imports tkinter.
Every algorithm shares ONE loop (`simulate`). The only thing that differs is
the function that picks the victim frame when memory is full.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Sequence

from .models import Step, Summary

ALGOS = ("FIFO", "LRU", "Optimal")
INF = float("inf")


def _next_use(refs: Sequence[int], page: int, after: int) -> float:
    """Index of the next time `page` is requested after position `after` (INF if never)."""
    for j in range(after + 1, len(refs)):
        if refs[j] == page:
            return j
    return INF


def _pick_victim(algo, refs, i, frames, loaded_at, last_used):
    """Return (slot_to_replace, explanation_tail) for a fault with full frames."""
    slots = range(len(frames))
    if algo == "FIFO":
        # Oldest loaded page = smallest loaded_at. Hits never change loaded_at.
        slot = min(slots, key=lambda s: loaded_at[s])
        return slot, f"FIFO evicts {frames[slot]}, the oldest loaded page"
    if algo == "LRU":
        # Least recently used = smallest last_used. Hits DO update last_used.
        slot = min(slots, key=lambda s: last_used[s])
        return slot, (f"LRU evicts {frames[slot]}, the least recently used page "
                      f"(last used at position {last_used[slot] + 1})")
    if algo == "Optimal":
        # Farthest next use wins. Pages never used again have INF.
        # Tie-break (several INF): the one loaded earliest (FIFO order).
        nxt = {s: _next_use(refs, frames[s], i) for s in slots}
        slot = max(slots, key=lambda s: (nxt[s], -loaded_at[s]))
        if nxt[slot] == INF:
            never = [s for s in slots if nxt[s] == INF]
            if len(never) > 1:
                return slot, (f"Optimal evicts {frames[slot]}: several pages are never needed "
                              f"again, so the tie is broken by FIFO order (loaded earliest)")
            return slot, f"Optimal evicts {frames[slot]}, which is never needed again"
        return slot, (f"Optimal evicts {frames[slot]}, which is not needed until "
                      f"position {int(nxt[slot]) + 1} (the farthest)")
    raise ValueError(f"Unknown algorithm: {algo}")


def simulate(refs: Sequence[int], n_frames: int, algo: str) -> List[Step]:
    """Run one algorithm over the whole reference string and return every step."""
    if n_frames < 1:
        raise ValueError("n_frames must be at least 1")
    frames: List[Optional[int]] = [None] * n_frames       # what is in each frame
    loaded_at: List[Optional[int]] = [None] * n_frames    # when each page was loaded
    last_used: List[Optional[int]] = [None] * n_frames    # when each page was last requested
    hits = faults = 0
    steps: List[Step] = []

    for i, page in enumerate(refs):
        victim = None
        if page in frames:                                 # ---- HIT
            slot = frames.index(page)
            last_used[slot] = i
            hits += 1
            hit = True
            reason = f"Page {page} is already in Frame {slot + 1}, so this is a HIT."
        else:                                              # ---- FAULT
            hit = False
            faults += 1
            if None in frames:                             # free frame: no eviction
                slot = frames.index(None)                  # lowest-index empty frame
                reason = (f"Page {page} is not in memory. Frame {slot + 1} is empty, "
                          f"so it is loaded there (no eviction).")
            else:                                          # memory full: evict someone
                slot, tail = _pick_victim(algo, refs, i, frames, loaded_at, last_used)
                victim = frames[slot]
                reason = f"Page {page} is not in memory. Frames are full. {tail}."
            frames[slot] = page
            loaded_at[slot] = i
            last_used[slot] = i
        steps.append(Step(i, page, tuple(frames), hit, victim, slot, reason,
                          hits, faults, tuple(loaded_at), tuple(last_used)))
    return steps


def run_all(refs: Sequence[int], n_frames: int,
            algos: Sequence[str] = ALGOS) -> Dict[str, List[Step]]:
    """Run several algorithms on the same input: {algo_name: [Step, ...]}."""
    return {a: simulate(refs, n_frames, a) for a in algos}


def summarize(steps: Sequence[Step]) -> Summary:
    """Totals and percentages for a finished run."""
    total = len(steps)
    hits = steps[-1].cum_hits if steps else 0
    faults = steps[-1].cum_faults if steps else 0
    return Summary(hits, faults, total,
                   100.0 * hits / total if total else 0.0,
                   100.0 * faults / total if total else 0.0,
                   steps[-1].frames if steps else ())
