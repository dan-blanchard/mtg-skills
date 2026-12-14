"""No module-level name is bound twice in the links, lanes and crosswalk modules.

A second binding silently wins at import while an earlier reader may have been
written against the first. Parsed with ``ast``, never imported.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[2] / "mtg-utils" / "src" / "mtg_utils"
_DIRS = (
    _SRC / "_analysis" / "links",
    _SRC / "_analysis" / "lanes",
    _SRC / "_card_ir" / "crosswalk",
)
# (file name, name) pairs whose two bindings differ and are left for a scored slice.
KNOWN_EXCEPTIONS: set[tuple[str, str]] = set()


def _is_overload(node: ast.AST) -> bool:
    decorators = getattr(node, "decorator_list", [])
    for d in decorators:
        target = d.attr if isinstance(d, ast.Attribute) else getattr(d, "id", "")
        if target == "overload":
            return True
    return False


def _bindings(tree: ast.Module) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names = [node.target.id]
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            names = [] if _is_overload(node) else [node.name]
        else:
            continue
        out.extend((n, node.lineno) for n in names if n != "__all__")
    return out


def _files() -> list[Path]:
    return sorted(p for d in _DIRS for p in d.rglob("*.py"))


def test_the_directories_exist():
    assert all(d.is_dir() for d in _DIRS)
    assert _files()


@pytest.mark.parametrize("path", _files(), ids=lambda p: p.name)
def test_no_name_is_bound_twice(path: Path):
    seen: dict[str, int] = {}
    twice: list[str] = []
    for name, line in _bindings(ast.parse(path.read_text(encoding="utf-8"))):
        if name in seen and (path.name, name) not in KNOWN_EXCEPTIONS:
            twice.append(f"{path.name}: {name!r} bound at line {seen[name]} and {line}")
        seen.setdefault(name, line)
    assert not twice, "\n".join(twice)
