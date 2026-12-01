"""CSV and TXT export of the frame-by-frame traces."""
from __future__ import annotations
import csv
from typing import Dict, List, Sequence

from core.algorithms import summarize
from core.models import Step


def export_csv(path: str, n_frames: int, results: Dict[str, List[Step]]) -> None:
    """Excel-friendly CSV: Algorithm, Step, Reference, Frame 1..N, Result, Evicted, Hits so far, Faults so far."""
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Algorithm", "Step", "Reference"] + [f"Frame {i + 1}" for i in range(n_frames)]
                   + ["Result", "Evicted", "Hits so far", "Faults so far"])
        for algo, steps in results.items():
            for s in steps:
                w.writerow([algo, s.index + 1, s.page] + ["-" if p is None else p for p in s.frames]
                           + ["HIT" if s.hit else "FAULT", "" if s.victim is None else s.victim,
                              s.cum_hits, s.cum_faults])


def export_txt(path: str, refs: Sequence[int], n_frames: int, results: Dict[str, List[Step]]) -> None:
    """Plain-text report in the same layout as the instructor's practice sheet."""
    lines = ["PAGE REPLACEMENT SIMULATION REPORT", "=" * 40,
             "Reference string: " + " ".join(map(str, refs)),
             f"Page frames: {n_frames}", ""]
    for algo, steps in results.items():
        sm = summarize(steps)
        lines.append(f"{algo}")
        lines.append("-" * 40)
        lines.append(f"{'Ref':>4} | " + " ".join(f"F{i + 1:<2}" for i in range(n_frames)) + " | Result")
        for s in steps:
            cells = " ".join(f"{'-' if p is None else p:<3}" for p in s.frames)
            lines.append(f"{s.page:>4} | {cells} | {'HIT' if s.hit else 'FAULT'}")
        lines.append(f"Total: {sm.faults} FAULTS / {sm.hits} HITS")
        lines.append(f"Hit ratio   = hits / total refs   = {sm.hits}/{sm.total} = {sm.hit_ratio:.1f}%")
        lines.append(f"Fault ratio = faults / total refs = {sm.faults}/{sm.total} = {sm.fault_ratio:.1f}%")
        lines.append("Final frames: " + " ".join("-" if p is None else str(p) for p in sm.final_frames))
        lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
