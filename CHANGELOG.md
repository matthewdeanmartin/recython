# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]
### Changed
- **Breaking:** recython is a new program with the same name. A bot proposes a rewrite of one module; ordinary code compiles it, compares its behaviour with the original, times it, and reports the evidence back to the bot. Nothing from the previous command line, configuration or Python API carries over.
- **Breaking:** Models are reached through OpenRouter with `OPENROUTER_API_KEY`. `OPENAI_API_KEY` is no longer read.
- **Breaking:** Requires Python 3.12 or newer, for `sys.monitoring`, and a C compiler.

### Added
- `recython optimize MODULE` runs the whole loop within a hard dollar limit and writes a report with the winning diff.
- `recython check MODULE CANDIDATE` puts a hand-written rewrite through the same gates, with no bot and no cost.
- A workload file next to each module defines what correct means (`cases`) and what fast means (`bench`).
- Every result is compared with the unmodified module compiled by Cython, so the bot gets credit only for what it adds.
- Five worked examples and a documentation site.

### Removed
- **Breaking:** The `convert`, `maintain`, `plan`, `validate`, `prompts` and `config` commands, the `ais` script, `[tool.recython]` configuration and prompt profiles.
- **Breaking:** Classic `.pyx` and `.pxd` output. Pure Python mode can be parsed, checked and run uncompiled, which the new workflow depends on.
- The hand-made Cython benchmarks. Two of the three crashed the interpreter when given lists of unequal length.
