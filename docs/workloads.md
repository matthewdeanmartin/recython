# Writing a workload

A workload is a Python file with two functions. Recython can only be as right as `cases`
and as relevant as `bench`, so this is where your effort should go.

```python
def cases(m):
    """Yield (label, function) pairs. `m` is the module under test."""
    yield "typical", lambda: m.mean([1.0, 2.0, 4.0])
    yield "empty", lambda: m.mean([])


def bench(m):
    """Do the work you want to be fast."""
    m.mean([float(n) for n in range(10_000)])
```

Recython runs every case against the original first. What it returned or raised becomes the
expected answer, so you never write one down.

## Good cases

- **Bad input.** An exception is an answer too. Unequal lengths, empty input, `None` and
  the wrong type are where rewrites most often differ.
- **Big numbers.** C integers overflow; Python's do not. Go past 2³¹ and 2⁶³ if your
  callers could.
- **Every type callers pass.** Typing a parameter as `bytes` makes Cython refuse a
  `bytearray` that plain Python accepted.
- **Things callers can see**, such as public constants, `repr` and equality.

Cases must return plain data: numbers, strings, bytes, `None`, and lists, tuples, dicts or
sets of them. Unpack objects into tuples. An `int` does not equal a `float` here.

A case can reveal too much difference as well as too little. If you don't care about a
behaviour, leave it out, because the model will spend speed on preserving it.

## Tolerance

Floats must agree to a relative tolerance of `1e-9`. Set `REL_TOL` or `ABS_TOL` at the top
of the workload to change that.

## A good benchmark

Make `bench` look like your real use, taking somewhere between a millisecond and a second.
Work done in the workload itself, such as building the input, is timed too and hides the
improvement, so keep it small.

Do not ask the model to write the workload. It would be setting its own exam.
