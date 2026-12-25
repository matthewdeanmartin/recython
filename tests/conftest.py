from pathlib import Path

import pytest

EXAMPLES = Path(__file__).parent.parent / "examples"

SLOW = '''"""Sum of squares."""


def total(values: list[int], scale: float = 1.0) -> float:
    """Add up squares."""
    result = 0.0
    for value in values:
        result += value * value * scale
    return result
'''

WORKLOAD = """
def cases(m):
    yield "small", lambda: m.total([1, 2, 3])
    yield "empty", lambda: m.total([])
    yield "large", lambda: m.total([70000, 70000])
    yield "wrong type", lambda: m.total(None)


def bench(m):
    m.total(list(range(5000)))
"""


@pytest.fixture
def module(tmp_path: Path) -> Path:
    path = tmp_path / "squares.py"
    path.write_text(SLOW, encoding="utf-8")
    (tmp_path / "squares_workload.py").write_text(WORKLOAD, encoding="utf-8")
    return path


@pytest.fixture
def workload(module: Path) -> Path:
    return module.with_name("squares_workload.py")
