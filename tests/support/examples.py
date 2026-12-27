"""Run a script of examples/ the way its test does: load it without its main block, call its `main`, return the file it wrote.

`load_example` and `run_example` take a script of `examples/` itself by its name; `load_script` and
`run_script` take any script by its path, as the gallery's pictures are run (`support.pictures`).
"""

import runpy
import sys
from pathlib import Path
from typing import Any

from support import REPO_ROOT

#: The tutorial scripts, one per rung.
EXAMPLES_DIR: Path = REPO_ROOT / "examples"


def load_script(script: Path, run_name: str) -> dict[str, Any]:
    """Run a script as `run_name` and return its namespace.

    The script's directory is on `sys.path` for the call and restored after, because
    `runpy.run_path` on a single file does not put it there, so a script's `from labelled_grid
    import ...` would otherwise raise `ModuleNotFoundError`.

    Args:
        script: The script's file.
        run_name: The `__name__` the script runs under; anything but `__main__` skips its main block.

    Returns:
        The script's global namespace once it has run.
    """
    saved = list(sys.path)
    sys.path.insert(0, str(script.parent))
    try:
        return runpy.run_path(str(script), run_name=run_name)
    finally:
        sys.path[:] = saved


def load_example(stem: str, run_name: str) -> dict[str, Any]:
    """Run `examples/<stem>.py` as `run_name` and return its namespace, as `load_script` does."""
    return load_script(EXAMPLES_DIR / f"{stem}.py", run_name)


def run_script(script: Path, out_dir: Path, **options: object) -> Path:
    """Load a script under a name other than `__main__`, call its `main`, return its path.

    Args:
        script: The script's file.
        out_dir: The directory the script writes into.
        **options: Keyword arguments passed on to the script's `main`.

    Returns:
        The path of the finished image the script's `main` returns.
    """
    namespace = load_script(script, f"example_{script.stem}")
    written = namespace["main"](out_dir, **options)
    assert isinstance(written, Path), f"{script.name}'s main returned {written!r}"
    return written


def run_example(stem: str, out_dir: Path, **options: object) -> Path:
    """Run `examples/<stem>.py` as `run_script` does, and return the image it wrote."""
    return run_script(EXAMPLES_DIR / f"{stem}.py", out_dir, **options)
