# Getting started

You need [uv](https://docs.astral.sh/uv/), a C compiler, and an
[OpenRouter](https://openrouter.ai/) key. On Windows the compiler is Visual Studio Build
Tools; on macOS, `xcode-select --install`; on Linux, `gcc` and the Python headers.

```bash
git clone https://github.com/matthewdeanmartin/recython
cd recython
uv sync
export OPENROUTER_API_KEY=...
uv run recython optimize examples/edit_distance.py --budget 0.05
```

If the key is in a file, `uv run --env-file path/to/.env recython ...` reads it.

The run ends with a one-line result and the path of a report. Everything it saw is kept
under `.recython/`: each prompt, reply, candidate, compiler log and Cython annotation page.
Add `--output fast.py` to copy out the winning source.

## Without a bot

`check` puts your own rewrite through the same gates. It needs no key and costs nothing.

```bash
uv run recython check examples/edit_distance.py my_version.py
```

It is a good way to learn Cython: write a version, see which lines still cost the most,
and try again.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--workload FILE` | `MODULE_workload.py` | what correct and fast mean |
| `--model NAME` | `openai/gpt-6-luna` | any OpenRouter model |
| `--budget USD` | `0.10` | hard limit for the run |
| `--rounds N` | `5` | most attempts |
| `--effort LEVEL` | `medium` | reasoning effort |
| `--timeout SECONDS` | `120` | limit for each build or run |
| `--allow-unsafe` | off | permit pointers, C arrays, `cdivision(True)` and similar |

`optimize` exits with 0 for a win, 1 for no win, and 2 if nothing could be judged.
`check` does the same.

!!! warning "It runs code written by a model"

    Candidates run on your machine, as you. A static check refuses new imports and the
    obvious escape hatches, and environment variables that look like credentials are
    removed. That stops accidents, not attacks. Use a container if that matters to you.

## Limits

- One self-contained module at a time. Relative imports are refused.
- The module name must be importable, so not `__main__.py`.
- Your source and workload are sent to OpenRouter and the model's provider.
