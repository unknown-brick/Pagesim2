import unittest
from core.algorithms import simulate, run_all, summarize, ALGOS

TEXTBOOK = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
PRACTICE = [3, 1, 4, 2, 1, 5, 6, 2, 4, 7, 1, 8, 3]

# (name, refs, frames, FIFO faults, LRU faults, Optimal faults)
CASES = [
    ("Textbook", TEXTBOOK, 3, 15, 12, 9),
    ("Belady 3 frames", BELADY, 3, 9, 10, 7),
    ("Belady 4 frames", BELADY, 4, 10, 8, 6),
    ("Practice Activity", PRACTICE, 5, 10, 10, 8),
]


class TestFaultCounts(unittest.TestCase):
    def test_acceptance_table(self):
        for name, refs, n, f, l, o in CASES:
            res = run_all(refs, n)
            got = tuple(summarize(res[a]).faults for a in ALGOS)
            self.assertEqual(got, (f, l, o), name)


class TestPracticeSheetTraces(unittest.TestCase):
    """Frame-by-frame rows copied from the instructor's practice sheet."""
    def test_fifo_rows(self):
        s = simulate(PRACTICE, 5, "FIFO")
        self.assertEqual(s[4].frames, (3, 1, 4, 2, None))
        self.assertEqual(s[6].frames, (6, 1, 4, 2, 5))
        self.assertEqual(s[9].frames, (6, 7, 4, 2, 5))
        self.assertEqual(s[12].frames, (6, 7, 1, 8, 3))

    def test_lru_rows(self):
        s = simulate(PRACTICE, 5, "LRU")
        self.assertEqual(s[9].frames, (6, 7, 4, 2, 5))
        self.assertEqual(s[12].frames, (8, 7, 4, 3, 1))

    def test_optimal_rows(self):
        s = simulate(PRACTICE, 5, "Optimal")
        self.assertEqual(s[6].frames, (3, 1, 4, 2, 6))
        self.assertEqual(s[11].frames, (3, 8, 7, 2, 6))
        self.assertEqual(summarize(s).hits, 5)


class TestEdgeCases(unittest.TestCase):
    def test_one_frame(self):
        for a in ALGOS:
            s = simulate([1, 2, 2, 3, 3, 1], 1, a)
            self.assertEqual(summarize(s).faults, 4, a)

    def test_frames_ge_unique_pages(self):
        for a in ALGOS:
            s = simulate([1, 2, 3, 1, 2, 3, 4], 8, a)
            self.assertEqual(summarize(s).faults, 4, a)
            self.assertTrue(all(x.victim is None for x in s), a)

    def test_all_identical(self):
        for a in ALGOS:
            sm = summarize(simulate([5] * 10, 3, a))
            self.assertEqual((sm.faults, sm.hits), (1, 9), a)

    def test_belady_anomaly(self):
        f3 = summarize(simulate(BELADY, 3, "FIFO")).faults
        f4 = summarize(simulate(BELADY, 4, "FIFO")).faults
        self.assertGreater(f4, f3)

    def test_optimal_tie_break_is_fifo_order(self):
        # After 1,2,3 are loaded, 4 arrives and none of them is ever used again.
        s = simulate([1, 2, 3, 4], 3, "Optimal")
        self.assertEqual(s[3].victim, 1)          # loaded earliest

    def test_optimal_never_worse(self):
        for _, refs, n, *_ in CASES:
            r = run_all(refs, n)
            best = summarize(r["Optimal"]).faults
            self.assertLessEqual(best, summarize(r["FIFO"]).faults)
            self.assertLessEqual(best, summarize(r["LRU"]).faults)


class TestInvariants(unittest.TestCase):
    def test_invariants(self):
        for _, refs, n, *_ in CASES:
            for a in ALGOS:
                steps = simulate(refs, n, a)
                sm = summarize(steps)
                self.assertEqual(sm.hits + sm.faults, len(refs))
                for st in steps:
                    filled = [p for p in st.frames if p is not None]
                    self.assertEqual(len(filled), len(set(filled)))
                    self.assertIn(st.page, st.frames)


if __name__ == "__main__":
    unittest.main()
