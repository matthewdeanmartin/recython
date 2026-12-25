"""Write down what happened, for people (report.md) and for programs (run.json)."""

from __future__ import annotations

import json
from difflib import unified_diff

from recython.loop import WORTHWHILE, Judge, Run


def headline(run: Run) -> str:
    """Give the honest one-line result, crediting plain Cython for its share."""
    if run.best is None:
        compiled = run.control is not None and run.control.seconds is not None
        if compiled and run.bar < run.original_seconds:
            gain = run.original_seconds / run.bar
            return f"No win for the bot. Compiling the unmodified module already gives {gain:.1f}x; use that."
        if not compiled:
            return "No win for the bot, and the unmodified module does not pass when compiled."
        return "No win for the bot, and compiling the unmodified module does not help either."
    best = run.final["best"]
    text = f"{run.final['original'] / best:.1f}x faster than plain Python"
    if "control" in run.final:
        text += (
            f". Compiling the unmodified module gives {run.final['original'] / run.final['control']:.1f}x, "
            f"so the bot's own contribution is {run.final['control'] / best:.1f}x"
        )
    else:
        text += ". The unmodified module does not pass when compiled, so there is no control to compare with"
    if run.uncompiled_seconds is None:
        text += ". Uncompiled, the rewrite does not pass, so never run it without compiling it"
    else:
        gain = run.final["original"] / run.uncompiled_seconds
        text += f". Uncompiled, the rewrite runs at {gain:.2g}x"
        if gain > WORTHWHILE:
            text += ", so part of the gain is a better algorithm rather than C"
    return text + "."


def write(judge: Judge, model: str) -> None:
    """Write both reports into the run directory."""
    run = judge.run
    control = [run.control] if run.control else []
    rows = [
        f"| {verdict.label} | {verdict.stage} | {_speedup(run, verdict.seconds)} | ${verdict.cost:.5f} |"
        for verdict in [*control, *run.attempts]
    ]
    sections = [
        f"# {run.module.name}",
        headline(run),
        f"Model: `{model}`. Cost: ${run.cost:.5f}. Stopped because: {run.stopped}.",
        "| candidate | verdict | vs. plain Python | cost |\n|---|---|---:|---:|\n" + "\n".join(rows),
    ]
    sections += [
        f"## {verdict.label} failed at `{verdict.stage}`\n\n```text\n{verdict.detail}\n```"
        for verdict in [*control, *run.attempts]
        if verdict.detail and verdict.stage != "done"
    ]
    if run.best:
        diff = unified_diff(
            judge.original.splitlines(), run.best.source.splitlines(), "original", run.best.label, lineterm=""
        )
        sections.append("## Winning change\n\n```diff\n" + "\n".join(diff) + "\n```")
    (run.directory / "report.md").write_text("\n\n".join(sections) + "\n", encoding="utf-8")

    record = {
        "module": run.module.name,
        "model": model,
        "cost_usd": run.cost,
        "stopped": run.stopped,
        "original_seconds": run.original_seconds,
        "best": run.best.label if run.best else None,
        "final_seconds": run.final,
        "uncompiled_seconds": run.uncompiled_seconds,
        "candidates": [
            {"label": v.label, "stage": v.stage, "seconds": v.seconds, "cost_usd": v.cost, "detail": v.detail}
            for v in [*control, *run.attempts]
        ],
    }
    (run.directory / "run.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def _speedup(run: Run, seconds: float | None) -> str:
    return "" if seconds is None else f"{run.original_seconds / seconds:.1f}x"
