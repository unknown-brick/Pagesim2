import random
import unittest
from core.parser import parse_refs, validate_frames, generate_refs


class TestParser(unittest.TestCase):
    def test_separators(self):
        self.assertEqual(parse_refs("7, 0 1,2").refs, [7, 0, 1, 2])
        self.assertEqual(parse_refs("10, 11, 3").refs, [10, 11, 3])

    def test_no_separator_is_single_digits(self):
        r = parse_refs("7012")
        self.assertEqual(r.refs, [7, 0, 1, 2])
        self.assertEqual(r.note, "Read as 7, 0, 1, 2.")

    def test_errors(self):
        self.assertEqual(parse_refs("").error, "Please enter at least 1 page.")
        self.assertEqual(parse_refs("1 a 2").error, "'a' is not a valid page number.")
        self.assertIn("not a valid", parse_refs("1 -2").error)
        self.assertIn("too big", parse_refs("1 100").error)
        self.assertIn("Too many", parse_refs(" ".join(["1"] * 51)).error)

    def test_frames(self):
        self.assertIsNone(validate_frames(1))
        self.assertIsNone(validate_frames(8))
        self.assertIsNotNone(validate_frames(0))
        self.assertIsNotNone(validate_frames(9))

    def test_generate(self):
        for seed in range(50):
            refs = generate_refs(random.Random(seed))
            self.assertTrue(9 <= len(refs) <= 15)
            self.assertLess(len(set(refs)), len(refs))   # at least one repeat


if __name__ == "__main__":
    unittest.main()
