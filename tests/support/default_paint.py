"""The default-style paint of the test place that the golden tests of one process share (ADR 0104).

Key types: `DefaultPaint`, what the `default_paint` fixture (`tests/conftest.py`) hands out;
`shared_default_paint`, which paints it once and guards it; `guarded`, the guard itself; and
`SharedPaintChangedError`, what a write to it raises.

A test never gets the painted directory. It asks for a copy, `painted_in` for the plates
alone and `cache_in` for the whole cache, and may letter beside that or paint over it. The
basemap, the style and the track are the shared objects themselves.

Invariants: the painted files are read-only while they are shared, which stops a write by an
ordinary user; and whoever writes, root included, every file and value is compared with what
was painted when the sharing ends, and a difference raises.

It does not letter or compose anything, and it is not for a paint in another style or of
another place: those tests paint their own.
"""

import dataclasses
import hashlib
import shutil
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from support.golden import PaintedPlace, paint_test_place

_READ_ONLY = 0o444
_WRITABLE = 0o644


class SharedPaintChangedError(AssertionError):
    """A test wrote to the shared paint, so what later tests read was not what was painted."""


class DefaultPaint:
    """One paint of the test place, handed out as copies of its files."""

    def __init__(self, directory: Path, painted: PaintedPlace) -> None:
        """Keep the cache directory that was painted into, and what the paint returned."""
        self._directory = directory
        self._painted = painted

    def painted_in(self, directory: Path) -> PaintedPlace:
        """Copy the plates into `directory`, and return the paint with its plates there."""
        plates = self._painted.plates
        _copy(plates.directory, directory)
        return self._painted._replace(plates=dataclasses.replace(plates, directory=directory))

    def cache_in(self, directory: Path) -> Path:
        """Copy the whole cache into `directory`, the track, payloads and plates, and return it."""
        _copy(self._directory, directory)
        return directory


@contextmanager
def shared_default_paint(directory: Path) -> Generator[DefaultPaint]:
    """Paint the test place into `directory` and share it, guarded, for the length of the block.

    Raises:
        SharedPaintChangedError: When a file or a value of the paint changed inside the block.
    """
    painted = paint_test_place(directory)
    with guarded(directory, painted):
        yield DefaultPaint(directory, painted)


@contextmanager
def guarded(directory: Path, *values: object) -> Generator[None]:
    """Hold a directory's files read-only, and require them and `values` unchanged at the end.

    Values are compared by their `repr`, which for the frozen records of a paint is all they hold.

    Raises:
        SharedPaintChangedError: When a file was added, removed or changed, or a value was changed.
    """
    before, said = _digests(directory), _digest(repr(values).encode())
    for path in _files(directory):
        path.chmod(_READ_ONLY)
    yield
    for path in _files(directory):
        path.chmod(_WRITABLE)
    after = _digests(directory)
    changed = sorted(n for n in before.keys() | after.keys() if before.get(n) != after.get(n))
    if changed:
        raise SharedPaintChangedError(f"a test wrote to the shared paint: {', '.join(changed)}")
    if _digest(repr(values).encode()) != said:
        raise SharedPaintChangedError("a test changed the shared basemap, plates, style or track")


def _copy(source: Path, target: Path) -> None:
    """Copy every file under `source` to `target` with the usual permissions, not the source's."""
    for path in _files(source):
        copy = target / path.relative_to(source)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, copy)


def _files(directory: Path) -> list[Path]:
    """Every file under a directory, in order."""
    return sorted(path for path in directory.rglob("*") if path.is_file())


def _digests(directory: Path) -> dict[str, str]:
    """The digest of every file under a directory, by its path within it."""
    return {str(p.relative_to(directory)): _digest(p.read_bytes()) for p in _files(directory)}


def _digest(data: bytes) -> str:
    """The sha256 of some bytes."""
    return hashlib.sha256(data).hexdigest()
