# How it works

Recython is a loop with a language model at one point and ordinary code everywhere else.

```text
measure original ─► compile it unchanged (the control)
                          │
              ┌───────────▼───────────┐
              │ model proposes module │◄───────────────┐
              └───────────┬───────────┘                │
     format ► static ► cython ► c ► check ► bench      │
              └───────────┬───────────┘                │
                  failure or hot lines ────────────────┘
                          │ no more progress, or no more money
                time the finalists again ─► report
```

## The gates

They run cheapest first, and the first failure ends the attempt.

| Gate | Question | Code |
|---|---|---|
| format | Is there exactly one code block? | `static_gate.py` |
| static | Same public signatures? No new imports, unsafe directives or escape hatches? | `static_gate.py` |
| cython, c | Does it compile? | `builder.py` |
| check | Same results and same exceptions as the original? | `worker.py`, `lab.py` |
| bench | How fast is it? | `worker.py` |

## Ideas worth stealing

**Use a control.** Cython makes many modules faster with no edits at all. Comparing a
rewrite with plain Python would credit the model for that. Recython compiles the untouched
original and reports the model's own contribution separately. Sometimes it is nothing.

**Pick an output format your code can read.** Classic `.pyx` files are a language of their
own. Pure Python mode is ordinary Python, so `ast` can compare signatures and find
forbidden constructs, and the same file runs both compiled and uncompiled.

**Send measurements, not advice.** Cython's annotation page scores each line by how much
it leans on the interpreter. Python's `sys.monitoring` counts how often each line runs.
Multiplied together, they rank the lines worth fixing, and that table is the feedback:

```text
- line 26, cost 23, run 26,072 times: `substitution = previous[j - 1] + (left[i - 1] != right[j - 1])`
```

**Reserve money before spending it.** The client works out the most a request could cost
and refuses to send it if that would cross the limit. A dropped connection counts as
billed.

**Give each round a fresh prompt, plus a list of old mistakes.** The model sees the task,
its last version and that version's verdict, not the whole conversation, so prompts stay
small. The list matters: without it, the model fixed one bug by bringing back another.

**Distrust your own benchmark.** The best of several noisy timings is partly luck. The
finalists are timed again, taking turns, and a win that disappears is not reported.

**Expect crashes.** Candidates are compiled C. They run in separate processes with a time
limit, so a segfault is just another failed gate.

## The files

| File | Job |
|---|---|
| `loop.py` | the workflow; start reading here |
| `lab.py` | runs subprocesses and compares answers |
| `worker.py` | runs one module against one workload |
| `builder.py` | compiles one module |
| `static_gate.py` | rules checked without running anything |
| `openrouter.py` | the model client and its budget |
| `report.py`, `cli.py` | output and arguments |
| `prompts/system.md` | everything the model is told about Cython |

## What it cannot promise

Passing means the rewrite matched on *your cases*. An overflow no case provokes will get
through. Read the diff in the report before you ship it.
