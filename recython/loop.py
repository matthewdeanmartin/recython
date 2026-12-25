"""The workflow: measure, let the bot propose, judge, feed the verdict back, repeat."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from recython.lab import GateFailure, HotLine, Lab, LabError, compare
from recython.openrouter import Bot, BudgetExceeded, OpenRouterError
from recython.static_gate import extract_code, find_problems

SYSTEM_PROMPT = Path(__file__).parent / "prompts" / "system.md"
WORTHWHILE = 1.05  # differences under 5% are indistinguishable from benchmark noise

Say = Callable[[str], None]


def say_now(message: str) -> None:
    """Print without buffering, because rounds are slow and output is often piped."""
    print(message, flush=True)


@dataclass(slots=True)
class Verdict:
    """What the gates concluded about one candidate."""

    label: str
    source: str
    stage: str = "passed"
    detail: str = ""
    seconds: float | None = None
    hot_lines: list[HotLine] = field(default_factory=list)
    extension: Path | None = None
    cost: float = 0.0

    @property
    def passed(self) -> bool:
        """Whether the candidate is correct. Being fast is a separate question."""
        return self.stage == "passed"


@dataclass(slots=True)
class Run:
    """Everything a report needs to know."""

    module: Path
    directory: Path
    original_seconds: float = 0.0
    control: Verdict | None = None
    attempts: list[Verdict] = field(default_factory=list)
    best: Verdict | None = None
    stopped: str = ""
    final: dict[str, float] = field(default_factory=dict)
    uncompiled_seconds: float | None = None

    @property
    def bar(self) -> float:
        """The time a candidate has to beat: the better of plain Python and plain Cython."""
        control = self.control.seconds if self.control else None
        return min(self.original_seconds, control or self.original_seconds)

    @property
    def cost(self) -> float:
        """Total billed cost."""
        return sum(attempt.cost for attempt in self.attempts)


class Judge:
    """Puts candidates through the gates, cheapest gate first."""

    def __init__(self, lab: Lab, directory: Path, *, allow_unsafe: bool = False, say: Say = say_now) -> None:
        """Measure the original module and the compiled-but-unmodified control."""
        self.lab = lab
        self.allow_unsafe = allow_unsafe
        self.say = say
        self.original = lab.module.read_text(encoding="utf-8")
        self.run = Run(lab.module, directory.resolve())  # subprocesses change directory
        if problems := find_problems(self.original, self.original, allow_unsafe=True):
            raise LabError("cannot work on this module:\n" + "\n".join(problems))
        if not lab.name.isidentifier() or lab.name == "__main__":
            raise LabError(f"{lab.module.name} cannot be a Cython module; rename it to something importable")
        if any(line.startswith("from .") for line in self.original.splitlines()):
            raise LabError("modules with relative imports are not supported; recython handles one file at a time")

        say("measuring the original in plain Python")
        base = self._directory("original")
        self.expected: dict[str, Any] = lab.expected(base)
        self.run.original_seconds = lab.run("bench", lab.module, base)["seconds"]

        say("compiling the original unchanged, as the control")
        self.run.control = self.judge("control", self.original, static=False)
        if self.run.control.stage == "c":
            raise LabError(f"the C compiler does not work:\n{self.run.control.detail}")

    def _directory(self, label: str) -> Path:
        path = self.run.directory / label
        path.mkdir(parents=True, exist_ok=True)
        return path

    def judge(self, label: str, source: str, *, static: bool = True) -> Verdict:
        """Run every gate in order and stop at the first failure."""
        verdict = Verdict(label, source)
        directory = self._directory(label)
        path = directory / f"{self.lab.name}.py"
        path.write_text(source, encoding="utf-8", newline="\n")
        try:
            if static and (problems := find_problems(self.original, source, allow_unsafe=self.allow_unsafe)):
                raise GateFailure("static", "\n".join(problems))
            verdict.extension = self.lab.build(path)
            if problems := compare(self.expected, self.lab.run("check", verdict.extension, directory)):
                raise GateFailure("check", "\n".join(problems))
            verdict.seconds = self.lab.run("bench", verdict.extension, directory)["seconds"]
            verdict.hot_lines = self.lab.hot_lines(path, directory)
        except GateFailure as failure:
            verdict.stage, verdict.detail = failure.stage, str(failure)
        self.say(f"  {label}: {self.summary(verdict)}")
        return verdict

    def summary(self, verdict: Verdict) -> str:
        """Describe a verdict in one line."""
        if verdict.seconds is None:
            first_line = next((line for line in verdict.detail.splitlines() if line.strip("- ")), "")
            return f"failed at {verdict.stage}: {first_line[:120]}"
        return f"correct, {self.run.original_seconds / verdict.seconds:.1f}x plain Python"

    def remeasure(self) -> None:
        """Time the finalists again, because the best of several noisy timings flatters itself."""
        run = self.run
        assert run.best is not None
        assert run.best.extension is not None
        assert run.control is not None
        finalists = {"original": self.lab.module, "best": run.best.extension}
        if run.control.passed and run.control.extension:
            finalists["control"] = run.control.extension
        directory = self._directory("final")
        for _ in range(3):  # interleaved, so a slow moment hits everyone
            for name, module_file in finalists.items():
                seconds = self.lab.run("bench", module_file, directory)["seconds"]
                run.final[name] = min(seconds, run.final.get(name, seconds))
        # Uncompiled, the winner shows how much came from a better algorithm and not from C.
        source = run.directory / run.best.label / f"{self.lab.name}.py"
        with suppress(GateFailure):
            if compare(self.expected, self.lab.run("check", source, directory)):
                return  # typically C integers that wrap where Python's grow
            run.uncompiled_seconds = self.lab.run("bench", source, directory)["seconds"]


def optimize(judge: Judge, bot: Bot, *, rounds: int = 5) -> Run:
    """Alternate between the bot and the judge until progress stops."""
    run = judge.run
    system = SYSTEM_PROMPT.read_text(encoding="utf-8")
    workload = judge.lab.workload.read_text(encoding="utf-8")
    task = _task(judge, workload)
    latest: Verdict | None = None
    earlier: list[str] = []
    run.stopped = f"used all {rounds} rounds"

    for number in range(1, rounds + 1):
        label = f"attempt-{number}"
        prompt = task if latest is None else f"{task}\n\n{feedback(judge, latest, earlier)}"
        directory = judge._directory(label)
        (directory / "prompt.md").write_text(prompt, encoding="utf-8")
        judge.say(f"round {number}: asking the bot")
        try:
            reply = bot.ask(system, prompt)
        except (BudgetExceeded, OpenRouterError) as error:
            run.stopped = str(error)
            break
        (directory / "reply.md").write_text(reply.text, encoding="utf-8")

        source = extract_code(reply.text)
        if source is None and reply.text.strip().strip(".`*") == "DONE" and run.best:
            run.attempts.append(Verdict(label, "", "done", "the bot had nothing to add", cost=reply.cost))
            run.stopped = "the bot said it was done"
            break
        if source is None:
            verdict = Verdict(
                label,
                latest.source if latest else judge.original,
                "format",
                "the reply must contain exactly one fenced ```python block",
            )
            judge.say(f"  {label}: {judge.summary(verdict)}")
        else:
            verdict = judge.judge(label, source)
        verdict.cost = reply.cost
        run.attempts.append(verdict)
        if latest and latest.stage in {"static", "check"}:
            earlier += [line for line in latest.detail.splitlines() if line not in earlier]
        latest = verdict

        if verdict.seconds is not None:
            previous = run.best.seconds if run.best and run.best.seconds else run.bar
            if verdict.seconds * WORTHWHILE < previous:
                run.best = verdict
            elif run.best:
                run.stopped = "the last correct attempt was not meaningfully faster"
                break

    if run.best:
        judge.say("timing the finalists again")
        judge.remeasure()
        others = [seconds for name, seconds in run.final.items() if name != "best"]
        if run.final["best"] * WORTHWHILE >= min(others):
            run.best = None
            run.stopped += "; the apparent win did not survive a second measurement"
    return run


def _task(judge: Judge, workload: str) -> str:
    control = judge.run.control
    assert control is not None
    parts = [
        f"Rewrite the module `{judge.lab.name}`.",
        f"```python\n{judge.original}```",
        "This workload decides correctness (`cases`) and speed (`bench`):",
        f"```python\n{workload}```",
    ]
    if control.passed:
        parts.append(f"Compiled unchanged, the original is {judge.summary(control)}. That is the time to beat.")
        parts.append("Lines of the original that cost the most when compiled unchanged:\n" + _table(control.hot_lines))
    else:
        parts.append(f"The original does not work when compiled unchanged:\n\n{control.detail}")
    return "\n\n".join(parts)


def feedback(judge: Judge, verdict: Verdict, earlier: Sequence[str] = ()) -> str:
    """Tell the bot exactly what the gates saw, and what they objected to in earlier rounds."""
    previous = f"Your previous version:\n\n```python\n{verdict.source}```\n\n"
    if not verdict.passed:
        text = f"{previous}It was rejected at the `{verdict.stage}` gate:\n\n{verdict.detail}\n\nFix the cause."
        # Prompts carry no history, so without this the bot trades one bug for the last one, forever.
        if old := [line for line in earlier if line not in verdict.detail]:
            text += " Versions before that failed in other ways. Do not bring these back:\n\n" + "\n".join(old)
        return text
    return (
        f"{previous}It is {judge.summary(verdict)}. Lines that still use the Python C API, "
        f"ranked by cost times executions:\n\n{_table(verdict.hot_lines)}\n\n"
        "Some of these are unavoidable. If a real gain remains, reply with the complete improved module. "
        "Otherwise reply with only the word DONE."
    )


def _table(lines: list[HotLine]) -> str:
    rows = [
        f"- line {line.number}, cost {line.yellowness}, "
        f"{'executions unknown' if line.executions is None else f'run {line.executions:,} times'}: `{line.text}`"
        for line in lines
    ]
    return "\n".join(rows) or "(none)"
