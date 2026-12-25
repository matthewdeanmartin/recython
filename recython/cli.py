"""Command line interface."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import recython
from recython import __version__, report
from recython.lab import GateFailure, Lab, LabError
from recython.loop import Judge, feedback, optimize
from recython.openrouter import DEFAULT_MODEL, Budget, OpenRouterBot


def build_parser() -> argparse.ArgumentParser:
    """Define the two commands."""
    parser = argparse.ArgumentParser(prog="recython", description=recython.__doc__)
    parser.add_argument("--version", action="version", version=f"recython {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("module", type=Path, help="the Python file to speed up")
    shared.add_argument("-w", "--workload", type=Path, help="default: MODULE_workload.py next to the module")
    shared.add_argument("--runs", type=Path, default=Path(".recython"), help="where to keep evidence (%(default)s)")
    shared.add_argument("--timeout", type=float, default=120.0, help="seconds per build or run (%(default)s)")
    shared.add_argument("--allow-unsafe", action="store_true", help="permit pointers, C arrays, cdivision and such")

    run = commands.add_parser("optimize", parents=[shared], help="let a bot rewrite the module, and judge it")
    run.add_argument("--model", default=DEFAULT_MODEL, help="OpenRouter model (%(default)s)")
    run.add_argument("--budget", type=float, default=0.10, help="hard limit in US dollars (%(default)s)")
    run.add_argument("--rounds", type=int, default=5, help="most attempts (%(default)s)")
    run.add_argument("--effort", choices=["low", "medium", "high"], default="medium", help="reasoning effort")
    run.add_argument("-o", "--output", type=Path, help="also copy the winning source here")

    check = commands.add_parser("check", parents=[shared], help="judge a rewrite you made yourself; no bot, no cost")
    check.add_argument("candidate", type=Path, help="your pure-Python-mode version of the module")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the program: 0 for a win, 1 for no win, 2 for a setup that cannot be judged."""
    args = build_parser().parse_args(argv)
    workload = args.workload or args.module.with_name(f"{args.module.stem}_workload.py")
    for path in (args.module, workload, getattr(args, "candidate", args.module)):
        if not path.is_file():
            print(f"recython: no such file: {path}", file=sys.stderr)
            return 2

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    directory = (args.runs / f"{args.module.stem}-{stamp}").resolve()
    lab = Lab(args.module, workload, timeout=args.timeout)
    try:
        judge = Judge(lab, directory, allow_unsafe=args.allow_unsafe)
        return _check(judge, args) if args.command == "check" else _optimize(judge, args)
    except (LabError, GateFailure) as error:
        print(f"recython: {error}", file=sys.stderr)
        return 2


def _check(judge: Judge, args: argparse.Namespace) -> int:
    verdict = judge.judge("candidate", args.candidate.read_text(encoding="utf-8"))
    if not verdict.passed:
        print(f"\n{verdict.detail}")
        return 1
    print("\n" + feedback(judge, verdict).split("```\n\n", 1)[1].split("\n\nSome of these", 1)[0])
    return 0 if verdict.seconds and verdict.seconds < judge.run.bar else 1


def _optimize(judge: Judge, args: argparse.Namespace) -> int:
    bot = OpenRouterBot(args.model, Budget(args.budget), effort=args.effort)
    run = optimize(judge, bot, rounds=args.rounds)
    report.write(judge, args.model)
    print(f"\n{report.headline(run)}\ncost ${run.cost:.5f}; {run.stopped}\nreport: {run.directory / 'report.md'}")
    if run.best is None:
        return 1
    if args.output:
        args.output.write_text(run.best.source, encoding="utf-8", newline="\n")
        print(f"wrote {args.output}")
    return 0
