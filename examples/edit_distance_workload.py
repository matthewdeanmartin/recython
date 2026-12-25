"""What correct and fast mean for edit_distance.py."""

PAIRS = [
    ("", ""),
    ("", "abc"),
    ("abc", ""),
    ("kitten", "sitting"),
    ("flaw", "lawn"),
    ("naïve", "naive"),
    ("🐍🐍", "🐍"),
]
WORDS = ["cython", "python", "pythons", "typhoon", "pylon", "marathon"]


def cases(m):
    for left, right in PAIRS:
        yield f"edit_distance({left!r}, {right!r})", lambda left=left, right=right: m.edit_distance(left, right)
    yield "edit_distance of long strings", lambda: m.edit_distance("ab" * 150, "ba" * 120 + "c")
    yield "closest, first of a tie wins", lambda: m.closest("pythn", WORDS)
    yield "closest with no candidates", lambda: m.closest("x", [])


def bench(m):
    m.edit_distance("the quick brown fox " * 8, "a lazy dog jumped over " * 7)
    m.closest("pythonic", WORDS)
