# What we learned

All runs used `openai/gpt-6-luna` through OpenRouter in December 2026, with Cython 3.3 and
Python 3.15 on a Windows desktop. The rewrites are in
[`examples/optimized`](https://github.com/matthewdeanmartin/recython/tree/main/examples/optimized),
exactly as the model wrote them.

| Example | Compiled unchanged | Bot's rewrite | Same rewrite, uncompiled |
|---|---:|---:|---:|
| `checksums` | fails | 10.7x | fails |
| `edit_distance` | 1.2x | 19.5x | 0.76x |
| `fuzzy_arithmetic` | 0.7x | 175x | 4.6x |
| `multiple_regression` | 1.5x | 13.4x | 0.57x |
| `orbital_mechanics` | 0.7x | 41.5x | 0.98x |

Speeds are relative to plain Python. A run cost between half a cent and 1.2 cents. Model output varies, and
so do timings on a desktop, so expect different numbers: an earlier batch got 339x on
`fuzzy_arithmetic` and 24x on `edit_distance`. Five small numeric examples say little about
your code.

## Cython alone often does nothing

Two of the five examples got *slower* when compiled unchanged. The speed comes from C types
and typed buffers in the hot loop, not from the compiler.

## 175x was too good to be true

The `fuzzy_arithmetic` loop computes the same value on every iteration. The model noticed
and moved the work out of the loop. That is a fair optimization, but that part isn't Cython's
doing: the rewrite is 4.6x faster even uncompiled. That is why recython times it both ways.

## Handwritten code failed too

This repository used to ship three hand-made Cython modules. Put through the same checks, two
**crashed the interpreter** when given lists of unequal length: they had replaced
`zip(..., strict=True)` with an index loop and turned bounds checking off. The third
returned `-inf` where Python raises `ZeroDivisionError`. Nobody had tested bad input.

That is why unsafe directives are refused by default.

## Integers are the hard part

Every version of `checksums` that failed did so in one of three ways:

- `data: bytes` is only a hint to Python, but compiled code enforces it and rejects a `bytearray`.
  Even the unmodified module fails this way.
- `value * 0x100000001B3` is Python arithmetic, whatever type `value` has, because the literal
  needs more than 32 bits. The result then doesn't fit back into C.
- `(high << 16) | low` with `cython.uint` variables is computed as a signed C `long`. That is
  32 bits on Windows, so the checksum came out negative.

The winner relies on 64-bit wraparound, so it gives wrong answers if you run it *without*
compiling it. The report warns about that.

## The model forgot its own mistakes

At first, each round showed the model only its latest version and verdict. In one run on `checksums`
it fixed the overflow and broke `bytearray`, then fixed `bytearray` and brought the overflow back,
until the rounds ran out. Two changes followed: a list of earlier failures in the prompt, and the
three facts above in the system prompt. It went from one win in two runs to three in three.
That is too few runs to say which change helped, or how much.
