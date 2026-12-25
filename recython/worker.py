"""Run one copy of a module against a workload, in a process of its own.

This file is executed as a script, never imported by the rest of the package. A bad
candidate can segfault, hang or corrupt memory, so nothing that matters lives here.

Usage: worker.py MODE MODULE_NAME MODULE_FILE WORKLOAD_FILE RESULT_JSON [IMPORT_DIR]

Modes:
    check  run every case from the workload and record what each one returned or raised
    bench  time the workload's ``bench`` function
    lines  count how often each line of the module executes during ``bench``
"""

from __future__ import annotations

import gc
import importlib.util
import json
import sys
import time
from pathlib import Path
from types import CodeType, ModuleType
from typing import Any

MIN_SAMPLE_SECONDS = 0.05
SAMPLES = 5


def load(name: str, path: str) -> ModuleType:
    """Import a source file or a compiled extension from an exact path."""
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look their own module up here
    spec.loader.exec_module(module)
    return module


def encode(value: Any) -> list[Any]:
    """Turn a value into JSON that still knows an int from a float from a bool."""
    kind = type(value)
    if value is None or kind in (bool, str):
        return [kind.__name__, value]
    if kind is int:
        return ["int", hex(value)]
    if kind is float:
        return ["float", value.hex()]
    if kind is bytes:
        return ["bytes", value.hex()]
    if kind in (list, tuple):
        return [kind.__name__, [encode(item) for item in value]]
    if kind is dict:
        return ["dict", [[encode(key), encode(item)] for key, item in value.items()]]
    if kind in (set, frozenset):
        return [kind.__name__, sorted((encode(item) for item in value), key=repr)]
    return ["unsupported", kind.__name__]


def public_names(module: ModuleType) -> list[str]:
    """List names the module itself defines, ignoring what it merely imported."""
    return sorted(
        name
        for name, value in vars(module).items()
        if not name.startswith("_")
        and not isinstance(value, ModuleType)
        and getattr(value, "__module__", module.__name__) == module.__name__
    )


def check(module: ModuleType, workload: ModuleType) -> dict[str, Any]:
    """Record the outcome of every case. An exception is an outcome too."""
    cases: list[list[Any]] = []
    for label, thunk in workload.cases(module):
        try:
            outcome = ["returned", encode(thunk())]
        except Exception as error:
            outcome = ["raised", type(error).__name__]
        cases.append([label, outcome])
    return {
        "names": public_names(module),
        "cases": cases,
        "rel_tol": getattr(workload, "REL_TOL", 1e-9),
        "abs_tol": getattr(workload, "ABS_TOL", 0.0),
    }


def bench(module: ModuleType, workload: ModuleType) -> dict[str, Any]:
    """Time ``bench`` and keep the best sample, the one least disturbed by other processes."""
    loops = 1
    gc.disable()

    def sample() -> float:
        started = time.perf_counter()
        for _ in range(loops):
            workload.bench(module)
        return time.perf_counter() - started

    while (elapsed := sample()) < MIN_SAMPLE_SECONDS:
        loops = max(loops * 2, int(loops * MIN_SAMPLE_SECONDS / max(elapsed, 1e-9)))
    return {"seconds": min([elapsed, *(sample() for _ in range(SAMPLES - 1))]) / loops}


def lines(module: ModuleType, workload: ModuleType) -> dict[str, Any]:
    """Count line executions with ``sys.monitoring`` (PEP 669)."""
    counts: dict[int, int] = {}
    target = module.__file__

    def on_line(code: CodeType, line: int) -> Any:
        if code.co_filename != target:
            return sys.monitoring.DISABLE
        counts[line] = counts.get(line, 0) + 1
        return None

    tool = sys.monitoring.PROFILER_ID
    sys.monitoring.use_tool_id(tool, "recython")
    sys.monitoring.register_callback(tool, sys.monitoring.events.LINE, on_line)
    sys.monitoring.set_events(tool, sys.monitoring.events.LINE)
    try:
        workload.bench(module)
    finally:
        sys.monitoring.set_events(tool, 0)
        sys.monitoring.free_tool_id(tool)
    return {"counts": counts}


def main(argv: list[str]) -> None:
    """Load both files, run one mode and leave the answer in a JSON file."""
    mode, name, module_file, workload_file, result_file, *import_dirs = argv
    sys.path[:0] = import_dirs
    module = load(name, module_file)
    workload = load("recython_workload", workload_file)
    result = {"check": check, "bench": bench, "lines": lines}[mode](module, workload)
    Path(result_file).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
