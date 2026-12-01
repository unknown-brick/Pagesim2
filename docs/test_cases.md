# Test Cases (expected vs actual)

Actual results come from running `core/algorithms.py`. Re-run with `python -m unittest discover -s tests -t .` or the in-app **Tests** screen.

## Test Case 1. Textbook string, 3 frames

**Input:** `7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1`

**Explanation:** The classic textbook reference string. Optimal must be the lowest, and the counts are the well-known 15 / 12 / 9.

| Check | Expected | Actual | Result |
|---|---|---|---|
| FIFO / LRU / Optimal faults | (15, 12, 9) | (15, 12, 9) (hits (5, 8, 11)) | PASS |

_Screenshot: insert the program screenshot for this case here._

## Test Case 2. Belady's anomaly (FIFO), 3 vs 4 frames

**Input:** `1 2 3 4 1 2 5 1 2 3 4 5`

**Explanation:** Same string run with 3 and then 4 frames. FIFO gets WORSE with more memory (9 -> 10 faults); LRU and Optimal do not.

| Frames | Expected (FIFO / LRU / Optimal faults) | Actual | Result |
|---|---|---|---|
| 3 | (9, 10, 7) | (9, 10, 7) | PASS |
| 4 | (10, 8, 6) | (10, 8, 6) | PASS |

_Screenshot: insert the program screenshot for this case here._

## Test Case 3. Instructor practice sheet, 5 frames

**Input:** `3 1 4 2 1 5 6 2 4 7 1 8 3`

**Explanation:** Reference 3 1 4 2 1 5 6 2 4 7 1 8 3 from the PT 101 Practice Activity. Frame-by-frame rows match the sheet.

| Check | Expected | Actual | Result |
|---|---|---|---|
| FIFO / LRU / Optimal faults | (10, 10, 8) | (10, 10, 8) (hits (3, 3, 5)) | PASS |

**FIFO trace (5 frames):**

| Ref | F1 | F2 | F3 | F4 | F5 | Result |
|---|---|---|---|---|---|---|
| 3 | 3 | - | - | - | - | FAULT |
| 1 | 3 | 1 | - | - | - | FAULT |
| 4 | 3 | 1 | 4 | - | - | FAULT |
| 2 | 3 | 1 | 4 | 2 | - | FAULT |
| 1 | 3 | 1 | 4 | 2 | - | HIT |
| 5 | 3 | 1 | 4 | 2 | 5 | FAULT |
| 6 | 6 | 1 | 4 | 2 | 5 | FAULT |
| 2 | 6 | 1 | 4 | 2 | 5 | HIT |
| 4 | 6 | 1 | 4 | 2 | 5 | HIT |
| 7 | 6 | 7 | 4 | 2 | 5 | FAULT |
| 1 | 6 | 7 | 1 | 2 | 5 | FAULT |
| 8 | 6 | 7 | 1 | 8 | 5 | FAULT |
| 3 | 6 | 7 | 1 | 8 | 3 | FAULT |

_Screenshot: insert the program screenshot for this case here._
