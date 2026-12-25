# Agent notes for recython

Recython is a loop: a model proposes a Cython rewrite of one module, and ordinary code
judges it. `docs/how-it-works.md` is the tour; `recython/loop.py` is where to start reading.

## Commands

- `make check-llm`: terse lint and the tests that need no compiler. Seconds. Use it while editing.
- `make check`: everything, including tests that compile C. About two minutes. Run before handing off.
- `make format`: fix and format.
- `make docs`: strict documentation build.

Run tools through `uv run` or `make`, never the system Python.

## Rules of the design

- The model never grades its own work. Don't let it write workloads, and don't skip a gate because the reply claims something.
- `recython/worker.py` and `recython/builder.py` run as isolated scripts in subprocesses. They must not import from `recython`, and nothing else may import a candidate.
- Compare speed with the control (the unmodified module compiled), not only with plain Python.
- Runtime dependencies are Cython and setuptools. Think hard before adding another.
- `examples/optimized/` is model output, kept as judged. Don't tidy it.

## Spending

`recython optimize` costs real money. Don't run it unless the owner asked for a live run.
The tests use a scripted bot and never touch the network.

## Releases

Add entries with `uv run kaclm add`. Workflows own version bumps; see `docs/releasing.md`.
After changing any `uses:` line, run `gh actions-lock --relock` and `gh actions-lock --verify`.
