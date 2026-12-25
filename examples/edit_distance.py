"""String comparison, the kind of loop Cython is good at and Python is not."""

from __future__ import annotations


def edit_distance(left: str, right: str) -> int:
    """Levenshtein distance between two strings."""
    previous = list(range(len(right) + 1))
    for i, a in enumerate(left, start=1):
        current = [i]
        for j, b in enumerate(right, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def closest(word: str, candidates: list[str]) -> str:
    """Return the first candidate with the smallest distance to ``word``."""
    if not candidates:
        raise ValueError("no candidates")
    return min(candidates, key=lambda candidate: edit_distance(word, candidate))
