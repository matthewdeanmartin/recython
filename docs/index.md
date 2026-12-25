# recython

Recython makes speeding up a Python module with Cython a repeatable command that costs
pennies. A cheap language model writes the Cython, and ordinary code decides whether to
believe it.

The model never grades its own work. Each rewrite must keep the public interface, compile,
give the same answers as the original (including the same errors), and run faster than the
original compiled by Cython with no changes. When a rewrite fails, the model gets the
evidence and another try.

- [Getting started](quickstart.md): run it on an example for about a cent.
- [Writing a workload](workloads.md): the part you have to do well.
- [How it works](how-it-works.md): a tour of the code, for people who want to build this kind of loop.
- [What we learned](lessons.md): results, and the mistakes the gates caught.

## Should you use it?

Use it when you want the same procedure every time: one command, the same checks, a hard
spending limit and a report. When the module changes, run it again for another cent. The
model's answers vary between runs, but what counts as passing does not.

For a one-off, or a package recython refuses, a coding agent such as Claude Code is the better
choice.

Recython is also small enough to read in a sitting, if you want to learn how to build a loop
like this.

## Roadmap

- Publish to PyPI. Until then, run recython from a clone.
