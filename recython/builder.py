"""Compile one pure-Python-mode source file. Executed as a script in its own process.

Usage: builder.py MODULE_NAME SOURCE_FILE   (run from the directory to build in)

The exit code says which compiler was unhappy, because the two mean different things:
Cython errors are the author's fault, C errors may just mean there is no C compiler.
"""

from __future__ import annotations

import sys

CYTHON_FAILED = 3
C_FAILED = 4


def main(argv: list[str]) -> int:
    """Translate to C, then build the extension into ``out/``."""
    from Cython.Build import cythonize
    from Cython.Compiler.Errors import CompileError
    from setuptools import Extension, setup

    name, source = argv
    try:
        extensions = cythonize(  # type: ignore[no-untyped-call]
            [Extension(name, [source])], annotate=True, force=True, language_level=3
        )
    except CompileError:
        return CYTHON_FAILED
    try:
        setup(
            name=name,
            ext_modules=extensions,
            script_args=["--quiet", "build_ext", "--build-lib", "out", "--build-temp", "tmp"],
        )
    except SystemExit as error:  # how setuptools reports a failed C compile
        print(error, file=sys.stderr)
        return C_FAILED
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
