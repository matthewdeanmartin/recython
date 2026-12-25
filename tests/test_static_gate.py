import pytest

from recython.static_gate import extract_code, find_problems

ORIGINAL = """
import json

LIMIT = 3

def area(width, height=2, *, unit="m"):
    return width * height

def _helper(x):
    return x

class Shape:
    def grow(self, by): ...
    def _secret(self): ...
"""


def problems(candidate: str, **options: bool) -> str:
    return "\n".join(find_problems(ORIGINAL, candidate, **options))


def test_the_original_passes_its_own_gate() -> None:
    assert problems(ORIGINAL) == ""


def test_private_code_may_change() -> None:
    assert problems(ORIGINAL.replace("_helper", "_other").replace("def _secret(self): ...", "")) == ""


@pytest.mark.parametrize(
    ("old", "new", "complaint"),
    [
        ("def area", "def zone", "'area' is missing"),
        ("height=2", "height=3", "'area' must keep"),
        ("*, unit", "unit", "'area' must keep"),
        ("def grow(self, by)", "def grow(self, amount)", "'Shape.grow' must keep"),
        ("def area", "@cython.cfunc\ndef area", "hides 'area'"),
        ("import json", "import json, os", "import of 'os'"),
        ("import json", "from cython.cimports.libc.stdlib import system", "libc.stdlib"),
        ("import json", "from cython import boundscheck", "import cython"),
        ("import json", "import cython as c", "rename"),
        ("return x", "return eval(x)", "eval()"),
        ("LIMIT = 3", "# cython: boundscheck=False", "comments"),
        ("LIMIT = 3", "LIMIT = (", "not valid Python"),
    ],
)
def test_rejections(old: str, new: str, complaint: str) -> None:
    assert complaint in problems(ORIGINAL.replace(old, new, 1))


@pytest.mark.parametrize(
    "line",
    [
        "x = cython.boundscheck(False)",
        "x = cython.cdivision(True)",
        "x: cython.double[10]",
        "x: cython.p_double",
        "x: cython.pointer[cython.int]",
        "x = cython.cast(Shape, y)",
    ],
)
def test_unsafe_code_needs_permission(line: str) -> None:
    assert problems(ORIGINAL + line)
    assert not problems(ORIGINAL + line, allow_unsafe=True)


@pytest.mark.parametrize(
    "line",
    [
        "x = cython.boundscheck(True)",
        "x: cython.double[:]",
        "x: cython.const[cython.uchar][:]",
        "x = cython.cast(cython.double, y)",
    ],
)
def test_safe_cython_is_welcome(line: str) -> None:
    assert not problems(ORIGINAL + line)


def test_extract_code_wants_exactly_one_block() -> None:
    assert extract_code("Here:\n```python\nx = 1\n```\nEnjoy!") == "x = 1\n"
    assert extract_code("```\r\nx = 1\n```") == "x = 1\n"
    assert extract_code("x = 1") is None
    assert extract_code("```python\na\n```\n```python\nb\n```") is None
