"""Build and measure modules in subprocesses, and turn what happens into plain-text verdicts."""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
SECRET = re.compile(r"KEY|TOKEN|SECRET|PASSW|CREDENTIAL", re.IGNORECASE)
YELLOW_LINE = re.compile(r'class="cython line score-(\d+)"[^\n]*?<span class="">0*(\d+)</span>')
MAX_ERROR_CHARS = 4000
MAX_MISMATCHES = 5


class GateFailure(Exception):
    """A candidate failed a gate. The message is written for whoever has to fix it."""

    def __init__(self, stage: str, message: str) -> None:
        """Remember which gate failed."""
        super().__init__(message)
        self.stage = stage


class LabError(Exception):
    """The setup is broken (no compiler, flaky workload), so no verdict would mean anything."""


@dataclass(frozen=True, slots=True)
class HotLine:
    """One line that still talks to the Python C API, and how often it runs."""

    number: int
    text: str
    yellowness: int
    executions: int | None

    @property
    def heat(self) -> int:
        """Rank by total interpreter work: how costly the line is times how often it runs."""
        return self.yellowness * (1 if self.executions is None else self.executions)


def scrubbed_environment() -> dict[str, str]:
    """Copy the environment without anything that looks like a credential."""
    return {name: value for name, value in os.environ.items() if not SECRET.search(name)}


class Lab:
    """Runs builds, checks and benchmarks for one module and one workload."""

    def __init__(self, module: Path, workload: Path, *, timeout: float = 120.0) -> None:
        """Take the original module, the workload that exercises it and a per-process time limit."""
        self.module = module.resolve()
        self.workload = workload.resolve()
        self.name = module.stem
        self.timeout = timeout

    def _python(self, script: str, *arguments: str, cwd: Path) -> subprocess.CompletedProcess[str]:
        # -I ignores PYTHON* variables and keeps the working directory off sys.path.
        return subprocess.run(
            [sys.executable, "-I", "-X", "utf8", str(HERE / script), *arguments],
            cwd=cwd,
            env=scrubbed_environment(),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=self.timeout,
        )

    def build(self, source: Path) -> Path:
        """Compile ``source`` and return the extension module."""
        directory = source.parent
        try:
            result = self._python("builder.py", self.name, source.name, cwd=directory)
        except subprocess.TimeoutExpired:
            raise GateFailure("cython", f"compilation took longer than {self.timeout:.0f}s") from None
        output = f"{result.stdout}\n{result.stderr}"
        (directory / "build.log").write_text(output, encoding="utf-8")
        if result.returncode:
            stage = {3: "cython", 4: "c"}.get(result.returncode, "build")
            raise GateFailure(stage, _relevant(output))
        built = [path for path in (directory / "out").rglob("*") if path.suffix in {".pyd", ".so"}]
        if len(built) != 1:
            raise GateFailure("build", f"expected one extension module, found {len(built)}")
        return built[0]

    def run(self, mode: str, module_file: Path, directory: Path) -> dict[str, Any]:
        """Run the worker in one mode and return its JSON answer."""
        result_file = directory.resolve() / f"{mode}.json"
        result_file.unlink(missing_ok=True)
        arguments = [mode, self.name, str(module_file), str(self.workload), str(result_file)]
        try:
            result = self._python("worker.py", *arguments, str(self.module.parent), cwd=directory)
        except subprocess.TimeoutExpired:
            raise GateFailure(mode, f"still running after {self.timeout:.0f}s; possible infinite loop") from None
        if result.returncode or not result_file.exists():
            detail = _relevant(result.stderr) or "no error output, which usually means a segfault"
            raise GateFailure(mode, f"process died with exit code {result.returncode:#x}\n{detail}")
        answer: dict[str, Any] = json.loads(result_file.read_text(encoding="utf-8"))
        return answer

    def expected(self, directory: Path) -> dict[str, Any]:
        """Record what the original does, twice, because a flaky workload cannot judge anything."""
        try:
            first = self.run("check", self.module, directory)
            second = self.run("check", self.module, directory)
        except GateFailure as failure:
            raise LabError(f"the original module fails its own workload:\n{failure}") from failure
        if not first["cases"]:
            raise LabError("the workload has no cases")
        if '"unsupported"' in json.dumps(first["cases"]):
            raise LabError("workload cases must return plain data: numbers, strings, lists, tuples, dicts, sets")
        if differences := compare(first, second):
            raise LabError("the original gives different answers on two runs:\n" + "\n".join(differences))
        return first

    def hot_lines(self, source: Path, directory: Path, limit: int = 12) -> list[HotLine]:
        """Join Cython's per-line annotation scores with how often each line actually runs."""
        scores = yellow_lines(source.with_suffix(".html").read_text(encoding="utf-8"))
        text = source.read_text(encoding="utf-8").splitlines()
        counts: dict[str, int] | None
        try:
            # Pure-Python mode pays off here: the same file also runs uncompiled.
            counts = self.run("lines", source, directory)["counts"]
        except GateFailure:
            counts = None
        found = [
            HotLine(number, text[number - 1].strip(), score, None if counts is None else counts.get(str(number), 0))
            for number, score in scores.items()
            if score and number <= len(text)
        ]
        return sorted((line for line in found if line.heat), key=lambda line: -line.heat)[:limit]


def yellow_lines(html: str) -> dict[int, int]:
    """Read line scores out of the page that ``cython --annotate`` writes."""
    return {int(number): int(score) for score, number in YELLOW_LINE.findall(html)}


def compare(expected: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    """Describe the ways ``actual`` differs from ``expected``; an empty list means a match."""
    problems = [
        f"public name {name!r} is no longer visible from Python"
        for name in expected["names"]
        if name not in actual["names"]
    ]
    if len(expected["cases"]) != len(actual["cases"]):
        problems.append(f"expected {len(expected['cases'])} cases, got {len(actual['cases'])}")
    for (label, want), (_, got) in zip(expected["cases"], actual["cases"], strict=False):
        if not _same(want, got, expected["rel_tol"], expected["abs_tol"]):
            problems.append(f"case {label!r}: original {_describe(want)}, candidate {_describe(got)}")
    if len(problems) > MAX_MISMATCHES:
        problems = [*problems[:MAX_MISMATCHES], f"... and {len(problems) - MAX_MISMATCHES} more"]
    return problems


def _same(want: Any, got: Any, rel_tol: float, abs_tol: float) -> bool:
    if isinstance(want, list) and isinstance(got, list):
        if want[:1] == ["float"] == got[:1]:
            left, right = float.fromhex(want[1]), float.fromhex(got[1])
            both_nan = math.isnan(left) and math.isnan(right)
            return both_nan or math.isclose(left, right, rel_tol=rel_tol, abs_tol=abs_tol)
        return len(want) == len(got) and all(_same(a, b, rel_tol, abs_tol) for a, b in zip(want, got, strict=True))
    return type(want) is type(got) and bool(want == got)


def _decode(value: list[Any]) -> str:
    kind, *rest = value
    match kind:
        case "int":
            return hex(number) if abs(number := int(rest[0], 16)) > 10**18 else str(number)
        case "float":
            return repr(float.fromhex(rest[0]))
        case "list" | "tuple" | "set" | "frozenset":
            return f"{kind}({', '.join(_decode(item) for item in rest[0])})"
        case "dict":
            return "{" + ", ".join(f"{_decode(key)}: {_decode(item)}" for key, item in rest[0]) + "}"
        case "unsupported":
            return f"an object of type {rest[0]}"
        case _:
            return repr(rest[0])


def _describe(outcome: list[Any]) -> str:
    verb, detail = outcome
    text = detail if verb == "raised" else _decode(detail)
    return f"{verb} {text[:200]}{'...' if len(text) > 200 else ''}"


def _relevant(output: str) -> str:
    """Drop boilerplate and keep the part of compiler output that says what went wrong."""
    _, marker, tail = output.partition("Error compiling Cython file:")
    text = (marker + tail if marker else output).strip()
    if len(text) > MAX_ERROR_CHARS:
        # Cython puts the first error first; a Python traceback puts the point last.
        text = text[:MAX_ERROR_CHARS] if marker else text[-MAX_ERROR_CHARS:]
    return text
