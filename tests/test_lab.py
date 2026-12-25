from pathlib import Path
from typing import Any

import pytest

from recython import worker
from recython.lab import GateFailure, Lab, LabError, compare, scrubbed_environment, yellow_lines


def answer(value: Any, **extra: Any) -> dict[str, Any]:
    outcome = ["returned", worker.encode(value)]
    return {"names": [], "cases": [["case", outcome]], "rel_tol": 1e-9, "abs_tol": 0.0} | extra


@pytest.mark.parametrize(
    ("want", "got", "same"),
    [
        (1.0, 1.0 + 1e-12, True),
        (1.0, 1.001, False),
        (float("nan"), float("nan"), True),
        (float("inf"), float("inf"), True),
        (1, 1.0, False),
        (1, True, False),
        ([1.0, 2.0], [1.0, 2.0 + 1e-12], True),
        ([1.0], (1.0,), False),
        ([1.0], [1.0, 1.0], False),
        ({"a": 1.0}, {"a": 1.0}, True),
        ({3, 1, 2}, {1, 2, 3}, True),
        (2**70, 2**70, True),
        (2**70, 0, False),
    ],
)
def test_compare(want: Any, got: Any, same: bool) -> None:
    assert (compare(answer(want), answer(got)) == []) is same


def test_compare_explains_itself() -> None:
    raised = answer(0, cases=[["case", ["raised", "ValueError"]]])
    assert compare(raised, answer(3)) == ["case 'case': original raised ValueError, candidate returned 3"]
    assert "'gone'" in compare(answer(0, names=["gone"]), answer(0))[0]


def test_yellow_lines_reads_the_annotation_page() -> None:
    html = '<pre class="cython line score-12" onclick="f()">+<span class="">07</span>: x</pre>\n'
    html += '<pre class="cython line score-0">&#xA0;<span class="">08</span>: y</pre>'
    assert yellow_lines(html) == {7: 12, 8: 0}


def test_candidates_never_see_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "x")
    monkeypatch.setenv("GITHUB_TOKEN", "x")
    monkeypatch.setenv("HARMLESS", "x")
    environment = scrubbed_environment()
    assert "HARMLESS" in environment
    assert not {"OPENROUTER_API_KEY", "GITHUB_TOKEN"} & environment.keys()


def test_flaky_workloads_are_refused(module: Path, workload: Path, tmp_path: Path) -> None:
    workload.write_text("import random\ndef cases(m):\n    yield 'x', random.random\n", encoding="utf-8")
    with pytest.raises(LabError, match="different answers"):
        Lab(module, workload).expected(tmp_path)


def test_infinite_loops_are_stopped(module: Path, workload: Path, tmp_path: Path) -> None:
    workload.write_text("def cases(m):\n    while True: pass\n    yield\n", encoding="utf-8")
    with pytest.raises(GateFailure, match="infinite loop"):
        Lab(module, workload, timeout=2).run("check", module, tmp_path)


def test_line_counts(module: Path, workload: Path, tmp_path: Path) -> None:
    counts = Lab(module, workload).run("lines", module, tmp_path)["counts"]
    assert counts["8"] == 5000  # the loop body
    assert counts["9"] == 1  # the return
