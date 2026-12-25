"""Everything we can reject by reading a candidate, before compiling or running it.

This is a guard rail, not a sandbox. It stops the mistakes and shortcuts a model
plausibly makes. It would not stop a determined attacker.
"""

from __future__ import annotations

import ast
import re

FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef

ALLOWED_CIMPORTS = {"cython.cimports.libc.math"}
ALWAYS_ALLOWED_IMPORTS = {"cython", "array", "math"}
ESCAPE_HATCHES = {"__import__", "breakpoint", "compile", "eval", "exec", "globals", "input", "open", "setattr"}
UNSAFE_DIRECTIVES = {"boundscheck": False, "wraparound": False, "initializedcheck": False, "cdivision": True}
UNSAFE_ATTRIBUTES = {"pointer", "address", "inline"}

FENCE = re.compile(r"^```[ \t]*(?:python|py|cython)?[ \t]*\r?\n(.*?)^```[ \t]*$", re.DOTALL | re.MULTILINE)
MAGIC_COMMENT = re.compile(r"^\s*#\s*(cython|distutils)\s*:", re.MULTILINE)


def extract_code(reply: str) -> str | None:
    """Return the single fenced code block in a reply, or None if there is not exactly one."""
    blocks = FENCE.findall(reply)
    return blocks[0] if len(blocks) == 1 else None


def find_problems(original: str, candidate: str, *, allow_unsafe: bool = False) -> list[str]:
    """Compare a candidate with the original source and list every rule it breaks."""
    try:
        new = ast.parse(candidate)
    except SyntaxError as error:
        return [f"line {error.lineno}: not valid Python: {error.msg}"]
    old = ast.parse(original)
    problems = _import_problems(old, new) + _escape_problems(old, new) + _surface_problems(old, new)
    if MAGIC_COMMENT.search(candidate):
        problems.append("remove '# cython:' and '# distutils:' comments; the harness owns the build settings")
    if not allow_unsafe:
        problems += _unsafe_problems(new)
    return problems


def _imports(tree: ast.AST) -> dict[str, int]:
    found: dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {alias.name: node.lineno for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            found["." * node.level + (node.module or "")] = node.lineno
    return found


def _import_problems(old: ast.AST, new: ast.AST) -> list[str]:
    allowed = set(_imports(old)) | ALWAYS_ALLOWED_IMPORTS | ALLOWED_CIMPORTS | {"__future__"}
    problems = [
        f"line {line}: import of {name!r} is not allowed (the original does not import it)"
        for name, line in _imports(new).items()
        if name not in allowed
    ]
    # Aliases would hide directives from the checks below, so there is one spelling only.
    for node in ast.walk(new):
        if isinstance(node, ast.ImportFrom) and node.module == "cython":
            problems.append(f"line {node.lineno}: write 'import cython', not 'from cython import ...'")
        if isinstance(node, ast.Import) and any(a.name == "cython" and a.asname for a in node.names):
            problems.append(f"line {node.lineno}: do not rename the cython module")
    return problems


def _escape_problems(old: ast.AST, new: ast.AST) -> list[str]:
    used_before = {node.id for node in ast.walk(old) if isinstance(node, ast.Name)}
    return [
        f"line {node.lineno}: {node.id}() is not allowed (the original does not use it)"
        for node in ast.walk(new)
        if isinstance(node, ast.Name) and node.id in ESCAPE_HATCHES - used_before
    ]


def _cython_attribute(node: ast.AST) -> str | None:
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "cython":
        return node.attr
    return None


def _unsafe_problems(tree: ast.AST) -> list[str]:
    problems = []
    for node in ast.walk(tree):
        attribute = _cython_attribute(node)
        if attribute and (attribute in UNSAFE_ATTRIBUTES or re.match(r"p+_", attribute)):
            problems.append(f"{node.lineno}: cython.{attribute} gives up memory safety")  # type: ignore[attr-defined]
        if isinstance(node, ast.Call):
            called = _cython_attribute(node.func)
            if called in UNSAFE_DIRECTIVES:
                argument = node.args[0] if node.args else None
                safe = isinstance(argument, ast.Constant) and argument.value is not UNSAFE_DIRECTIVES[called]
                if not safe:
                    problems.append(f"{node.lineno}: cython.{called}({UNSAFE_DIRECTIVES[called]}) changes semantics")
            if called == "cast" and node.args and _cython_attribute(node.args[0]) is None:
                problems.append(f"{node.lineno}: cython.cast to a non-C type is unchecked")
        if isinstance(node, ast.Subscript) and _cython_attribute(node.value) not in {None, "const", "volatile"}:
            sliced = any(isinstance(part, ast.Slice) for part in ast.walk(node.slice))
            if not sliced:
                problems.append(f"{node.lineno}: C arrays are never bounds-checked; use a typed memoryview")
    return [f"line {problem}" for problem in problems]


def _signature(function: FunctionNode) -> tuple[object, ...]:
    """Reduce a signature to what a caller can observe. Annotations are free to change."""
    arguments = function.args
    return (
        isinstance(function, ast.AsyncFunctionDef),
        [argument.arg for argument in arguments.posonlyargs],
        [argument.arg for argument in arguments.args],
        arguments.vararg and arguments.vararg.arg,
        [argument.arg for argument in arguments.kwonlyargs],
        arguments.kwarg and arguments.kwarg.arg,
        [ast.dump(default) for default in arguments.defaults],
        [default and ast.dump(default) for default in arguments.kw_defaults],
    )


def _is_public(name: str) -> bool:
    return not name.startswith("_") or (name.startswith("__") and name.endswith("__"))


def _surface_problems(old: ast.Module | ast.ClassDef, new: ast.Module | ast.ClassDef, prefix: str = "") -> list[str]:
    """Check that every public function, class and method survived with the same signature."""
    problems = []
    current = {node.name: node for node in new.body if isinstance(node, FunctionNode | ast.ClassDef)}
    for before in old.body:
        if not isinstance(before, FunctionNode | ast.ClassDef) or not _is_public(before.name):
            continue
        name = prefix + before.name
        after = current.get(before.name)
        if after is None:
            problems.append(f"public name {name!r} is missing")
        elif isinstance(before, ast.ClassDef) != isinstance(after, ast.ClassDef):
            problems.append(f"line {after.lineno}: {name!r} changed between class and function")
        elif isinstance(before, ast.ClassDef) and isinstance(after, ast.ClassDef):
            problems += _surface_problems(before, after, f"{name}.")
        elif isinstance(before, FunctionNode) and isinstance(after, FunctionNode):
            if _signature(before) != _signature(after):
                problems.append(f"line {after.lineno}: {name!r} must keep its parameter names, order and defaults")
            if any(_cython_attribute(decorator) == "cfunc" for decorator in after.decorator_list):
                problems.append(f"line {after.lineno}: @cython.cfunc hides {name!r} from Python; use @cython.ccall")
    return problems
