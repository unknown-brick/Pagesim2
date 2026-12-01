"""Input parsing and validation. Never imports tkinter."""
from __future__ import annotations
import random
import re
from dataclasses import dataclass
from typing import List, Optional

MAX_REFS = 50
MAX_PAGE = 99
MIN_FRAMES, MAX_FRAMES = 1, 8

PRESETS = {
    "Textbook": ("7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1", 3),
    "Belady's": ("1 2 3 4 1 2 5 1 2 3 4 5", 3),
    "Practice Activity": ("3 1 4 2 1 5 6 2 4 7 1 8 3", 5),
    "Worst case": ("1 2 3 4 5 6 7 8 9 0 1 2", 3),
    "Locality-heavy": ("1 2 1 2 3 1 2 3 1 2 4 1 2 4 5 1 2", 3),
}


@dataclass(frozen=True)
class ParseResult:
    refs: List[int]
    error: Optional[str] = None
    note: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None and len(self.refs) > 0


def parse_refs(text: str) -> ParseResult:
    """Turn the typed text into a list of page numbers.

    * Separators: comma, space, semicolon or arrow (any mix).
    * No separator at all ("7012") is read as single digits 7 0 1 2.
    * Multi-digit pages (10, 42) are only accepted when separated.
    """
    text = (text or "").strip()
    if not text:
        return ParseResult([], "Please enter at least 1 page.")
    note = None
    if re.search(r"[,\s;\u2192]", text):
        tokens = [t for t in re.split(r"[,\s;\u2192]+", text) if t]
    else:
        tokens = list(text)
        if len(tokens) > 1:
            note = "Read as " + ", ".join(tokens) + "."
    refs: List[int] = []
    for tok in tokens:
        if not tok.isascii() or not tok.isdigit():
            return ParseResult([], f"'{tok}' is not a valid page number.")
        value = int(tok)
        if value > MAX_PAGE:
            return ParseResult([], f"'{tok}' is too big. Pages go from 0 to {MAX_PAGE}.")
        refs.append(value)
    if len(refs) > MAX_REFS:
        return ParseResult([], f"Too many pages ({len(refs)}). The maximum is {MAX_REFS}.")
    return ParseResult(refs, None, note)


def validate_frames(n: int) -> Optional[str]:
    """Return an error message, or None if the frame count is fine."""
    if not isinstance(n, int) or not (MIN_FRAMES <= n <= MAX_FRAMES):
        return f"Frames must be between {MIN_FRAMES} and {MAX_FRAMES}."
    return None


def generate_refs(rng: Optional[random.Random] = None) -> List[int]:
    """Random string of 9-15 pages (0-9) drawn from a small pool so repeats (hits) happen."""
    rng = rng or random.Random()
    length = rng.randint(9, 15)
    pool = rng.sample(range(10), rng.randint(5, 7))
    return [rng.choice(pool) for _ in range(length)]
