"""The attribution writes no file: it strokes in memory, and no letters module opens a temporary directory.

The check walks the AST of `maps/attribution.py` for a call of `nib_plate` or `Image.open` and
an import of `tempfile`, and of every module under `letters/` for an import of `tempfile`.
"""

import ast

from support import REPO_ROOT

SRC = REPO_ROOT / "src" / "pyntpot"
ATTRIBUTION = SRC / "maps" / "attribution.py"


def _imports_tempfile(tree: ast.AST) -> bool:
    """Whether the module imports `tempfile`, by `import` or `from`."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(a.name == "tempfile" for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and node.module == "tempfile":
            return True
    return False


def _calls(tree: ast.AST) -> set[str]:
    """The dotted tail of every called name: `nib_plate`, `Image.open`."""
    found: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name):
            found.add(func.id)
        elif isinstance(func, ast.Attribute):
            found.add(func.attr)
            if isinstance(func.value, ast.Name):
                found.add(f"{func.value.id}.{func.attr}")
    return found


def test_the_attribution_writes_and_reads_no_plate_file() -> None:
    """`attribution.py` calls neither `nib_plate` nor `Image.open` and imports no `tempfile`."""
    tree = ast.parse(ATTRIBUTION.read_text())
    assert not _imports_tempfile(tree)
    assert _calls(tree) & {"nib_plate", "Image.open"} == set()


def test_no_letters_module_imports_tempfile() -> None:
    """No module under `letters/` imports `tempfile`."""
    offenders = [
        path.relative_to(SRC).as_posix()
        for path in sorted((SRC / "letters").rglob("*.py"))
        if _imports_tempfile(ast.parse(path.read_text()))
    ]
    assert offenders == []
