"""String comparison, the kind of loop Cython is good at and Python is not."""

from __future__ import annotations

import array
import cython


@cython.cfunc
def _distance_codes(
    left: cython.const[cython.uint][:],
    right: cython.const[cython.uint][:],
) -> cython.Py_ssize_t:
    n: cython.Py_ssize_t = len(right) - 1
    row: cython.longlong[:] = array.array("q", range(n + 1))
    i: cython.Py_ssize_t
    j: cython.Py_ssize_t
    diagonal: cython.Py_ssize_t
    above: cython.Py_ssize_t
    deletion: cython.Py_ssize_t
    insertion: cython.Py_ssize_t
    substitution: cython.Py_ssize_t

    for i in range(1, len(left)):
        diagonal = row[0]
        row[0] = i
        for j in range(1, n + 1):
            above = row[j]
            deletion = above + 1
            insertion = row[j - 1] + 1
            substitution = diagonal + (left[i] != right[j])
            if deletion < insertion:
                if deletion < substitution:
                    row[j] = deletion
                else:
                    row[j] = substitution
            elif insertion < substitution:
                row[j] = insertion
            else:
                row[j] = substitution
            diagonal = above

    return row[n]


def edit_distance(left: str, right: str) -> int:
    """Levenshtein distance between two strings."""
    if type(left) is str and type(right) is str:
        left_codes = array.array("I")
        left_codes.frombytes(left.encode("utf-32", "surrogatepass"))
        right_codes = array.array("I")
        right_codes.frombytes(right.encode("utf-32", "surrogatepass"))
        left_view: cython.const[cython.uint][:] = left_codes
        right_view: cython.const[cython.uint][:] = right_codes
        return _distance_codes(left_view, right_view)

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
