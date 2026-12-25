"""The whole workflow with a real compiler and a scripted bot."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from recython import cli, report
from recython.lab import Lab
from recython.loop import Judge, Run, optimize
from recython.openrouter import Reply

from .conftest import EXAMPLES, SLOW

pytestmark = pytest.mark.compiler

FAST = SLOW.replace("def total", "import cython\n\n\ndef total").replace(
    "    result = 0.0\n    for value in values:\n        result += value * value * scale",
    "    result: cython.double = 0.0\n    factor: cython.double = scale\n    x: cython.double\n"
    "    for x in values:\n        result += x * x * factor",
)
OVERFLOWS = FAST.replace("x: cython.double", "x: cython.int")


class ScriptedBot:
    def __init__(self, *replies: str) -> None:
        self.replies: Iterator[str] = iter(replies)
        self.prompts: list[str] = []

    def ask(self, system: str, user: str) -> Reply:
        self.prompts.append(user)
        return Reply(next(self.replies), 0.001, 1, 1)


def fenced(source: str) -> str:
    return f"```python\n{source}```"


def play(module: Path, workload: Path, tmp_path: Path, bot: ScriptedBot) -> tuple[Judge, Run]:
    judge = Judge(Lab(module, workload), tmp_path / "run")
    return judge, optimize(judge, bot, rounds=5)


def test_every_failure_is_explained_until_the_bot_gets_it_right(module: Path, workload: Path, tmp_path: Path) -> None:
    bot = ScriptedBot(
        "I would rather chat.",
        fenced(FAST.replace("scale: float = 1.0", "scale: float = 2.0")),
        fenced(FAST.replace("cython.double = 0.0", "cython.dubble = 0.0")),
        fenced(OVERFLOWS),
        fenced(FAST),
    )
    judge, run = play(module, workload, tmp_path, bot)

    assert [attempt.stage for attempt in run.attempts] == ["format", "static", "cython", "check", "passed"]
    assert "exactly one fenced" in bot.prompts[1]
    assert "'total' must keep" in bot.prompts[2]
    assert "dubble" in bot.prompts[3]
    assert "case 'large': original returned 9800000000.0" in bot.prompts[4]
    assert "Do not bring these back" in bot.prompts[4]
    assert "'total' must keep" in bot.prompts[4]
    assert run.best is run.attempts[-1]
    assert run.cost == pytest.approx(0.005)

    assert "Uncompiled, the rewrite runs at" in report.headline(run)
    report.write(judge, "scripted")
    assert "bot's own contribution" in (tmp_path / "run" / "report.md").read_text(encoding="utf-8")
    assert json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))["best"] == "attempt-5"


def test_matching_plain_cython_is_not_a_win(module: Path, workload: Path, tmp_path: Path) -> None:
    _, run = play(module, workload, tmp_path, ScriptedBot(*[fenced(SLOW)] * 5))
    assert run.best is None
    assert report.headline(run).startswith("No win")


def test_done_ends_the_run(module: Path, workload: Path, tmp_path: Path) -> None:
    bot = ScriptedBot(fenced(FAST), "DONE")
    _, run = play(module, workload, tmp_path, bot)
    assert run.best is run.attempts[0]
    assert run.stopped == "the bot said it was done"


def test_check_command_judges_handwritten_code(
    module: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    candidate = tmp_path / "mine.py"
    candidate.write_text(OVERFLOWS, encoding="utf-8")
    assert cli.main(["check", str(module), str(candidate), "--runs", str(tmp_path / "runs")]) == 1
    assert "case 'large'" in capsys.readouterr().out


def test_missing_files_are_reported(tmp_path: Path) -> None:
    assert cli.main(["optimize", str(tmp_path / "nothing.py")]) == 2


@pytest.mark.parametrize(
    "name", ["checksums", "edit_distance", "fuzzy_arithmetic", "multiple_regression", "orbital_mechanics"]
)
def test_examples_have_a_usable_workload(name: str, tmp_path: Path) -> None:
    lab = Lab(EXAMPLES / f"{name}.py", EXAMPLES / f"{name}_workload.py")
    assert lab.expected(tmp_path)["cases"]
    assert lab.run("bench", lab.module, tmp_path)["seconds"] > 0
