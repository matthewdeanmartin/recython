# recython

[Product page](https://matthewdeanmartin.github.io/recython/)

**The bot proposes. Ordinary code decides.**

Speeding up a Python module with Cython becomes a repeatable command that costs pennies.
Recython asks a cheap language model for a rewrite, then compiles it, compares its answers
with the original's, times it, and sends the evidence back for another try. The model never
grades its own work.

```bash
git clone https://github.com/matthewdeanmartin/recython
cd recython
export OPENROUTER_API_KEY=...
uv run recython optimize examples/edit_distance.py --budget 0.05
```

```text
  control: correct, 1.2x plain Python
  attempt-1: correct, 7.3x plain Python
  attempt-2: failed at static: line 11: not valid Python: invalid syntax. Perhaps you forgot a comma?
  attempt-3: correct, 19.3x plain Python
  attempt-4: correct, 19.5x plain Python

19.6x faster than plain Python. Compiling the unmodified module gives 1.2x, so the bot's own
contribution is 16.0x.
cost $0.00647
```

You need [uv](https://docs.astral.sh/uv/), Python 3.12 or newer and a C compiler. The budget
is a hard limit: a request that might cross it is never sent.

## Results

| Example | Compiled unchanged | Bot's rewrite |
|---|---:|---:|
| `checksums` | fails | 10.7x |
| `edit_distance` | 1.2x | 19.5x |
| `fuzzy_arithmetic` | 0.7x | 175x |
| `multiple_regression` | 1.5x | 13.4x |
| `orbital_mechanics` | 0.7x | 41.5x |

Speeds are relative to plain Python, using `openai/gpt-6-luna`. Each run cost between half a
cent and 1.2 cents. The model's answers vary, so your numbers will too, and it doesn't win
every time. The 175x is flattering: the example repeats the same work on every loop, and the
model moved it out. That alone gives 4.6x without compiling anything.
[What we learned](https://recython.readthedocs.io/en/latest/lessons/) has the details,
including the failures.

## What it checks

A rewrite has to:

1. keep every public name, parameter and default;
2. avoid new imports and anything that turns off memory safety;
3. compile;
4. return the same values and raise the same exceptions as the original;
5. beat the original *compiled by Cython unchanged*, not just plain Python.

You decide what "same" and "fast" mean in a small
[workload file](https://recython.readthedocs.io/en/latest/workloads/) next to the module.

To judge a rewrite of your own, with no key and no cost:

```bash
uv run recython check examples/edit_distance.py mine.py
```

## Should you use it?

Use it when you want the same procedure every time, for pennies: one command, the same checks,
a spending limit, and a report you can read afterwards. Run it again when the module changes.

For a one-off, or for a package with relative imports, which recython refuses, a coding agent
is the better choice.

It is also a small, complete example of a propose, verify, measure loop.
[How it works](https://recython.readthedocs.io/en/latest/how-it-works/) is a tour of the code.

**It runs code written by a model, on your machine, as you.** The checks stop accidents, not
attacks. Use a container if that matters.

## Roadmap

- Publish to PyPI. Until then, run it from a clone as shown above.

## Development

`make check-llm` takes seconds, `make check` about two minutes. MIT licensed.
