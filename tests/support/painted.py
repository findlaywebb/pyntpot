"""What is painted of a picture at full size, in tiles and stages, and the stamp that says what it is of.

One folder a picture, `PAINTED_DIR/<name>/`, which is never committed: `tiles/<column>-<row>.webp`, the
sheet in squares of `TILE_PX`, less at the right and the foot; `stages/<number>.webp`, the sheet as it stood
after some of its script's painting calls; and `stamp.json`. The painter writes the stamp last
(`write_stamp`), so a folder without one is half painted and is not read.

A stamp holds two hashes. `inputs` is of all that the sheet was painted from: when it is not today's, the
picture is painted again (`painted_from`). The other is of the committed picture: when that has changed,
`read_full_size` gives nothing, because the sheet is of another picture. So a sheet stays up while it is painted again.

Key type: `FullSize`, what a page needs of a folder. It does not paint, hash a script or look into the tiles.
"""

import hashlib
import logging
from pathlib import Path
from typing import NamedTuple

from pydantic import BaseModel, ConfigDict, ValidationError

from support import REPO_ROOT

logger = logging.getLogger(__name__)

#: Where the painted folders are, one a picture, by its name.
PAINTED_DIR: Path = REPO_ROOT / ".gallery-painted"

#: The width and height of a tile, in pixels of the sheet.
TILE_PX = 512

#: The fewest stages worth keeping and worth a slider. A page shows all but the last, which is nearly the
#: finished picture; that stands in its place.
FEWEST_STAGES = 4

_STAMP = "stamp.json"


class FullSize(NamedTuple):
    """A sheet at full size.

    Attributes:
        size: The sheet's width and height, in pixels.
        stages: The function that laid each stage, in order; empty when the script gave too few to show.
    """

    size: tuple[int, int]
    stages: tuple[str, ...]

    @property
    def tiles(self) -> tuple[str, ...]:
        """The tiles' paths in the picture's folder, row by row."""
        columns, rows = (-(-length // TILE_PX) for length in self.size)
        return tuple(tile_path(column, row) for row in range(rows) for column in range(columns))


class _Stamp(BaseModel):
    """A stamp as it is written."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    inputs: str
    picture: str
    size: tuple[int, int]
    stages: tuple[str, ...]


def tile_path(column: int, row: int) -> str:
    """Return a tile's path in its picture's folder, counted from the top left."""
    return f"tiles/{column}-{row}.webp"


def stage_path(number: int) -> str:
    """Return a stage's path in its picture's folder, counted from nought."""
    return f"stages/{number:02d}.webp"


def write_stamp(
    folder: Path, inputs: str, committed: bytes, size: tuple[int, int], stages: tuple[str, ...]
) -> None:
    """Stamp a picture's folder as painted; the last thing written there.

    Args:
        folder: The picture's folder.
        inputs: The hash of all that the sheet was painted from.
        committed: The bytes of the picture's committed file.
        size: The sheet's width and height, in pixels.
        stages: The function that laid each stage, in order.
    """
    picture = hashlib.sha256(committed).hexdigest()
    stamp = _Stamp(inputs=inputs, picture=picture, size=size, stages=stages)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / _STAMP).write_text(stamp.model_dump_json(), encoding="utf-8")


def _read_stamp(folder: Path) -> _Stamp | None:
    """Return a folder's stamp, or None when it has none or one that cannot be read, which is logged."""
    path = folder / _STAMP
    if not path.is_file():
        return None
    try:
        return _Stamp.model_validate_json(path.read_bytes())
    except ValidationError as exc:
        logger.warning("%s cannot be read, so its picture counts as not painted: %s", path, exc)
        return None


def painted_from(folder: Path) -> str | None:
    """Return the hash of what a folder's sheet was painted from, or None when it is not painted."""
    stamp = _read_stamp(folder)
    return stamp.inputs if stamp else None


def read_full_size(folder: Path, committed: bytes) -> FullSize | None:
    """Return what is painted of a picture, if it is of the picture that is committed.

    Args:
        folder: The picture's folder, there or not.
        committed: The bytes of the picture's committed file.

    Returns:
        The sheet, or None when it is not painted, half painted, or painted for another file.
    """
    stamp = _read_stamp(folder)
    if stamp is None or stamp.picture != hashlib.sha256(committed).hexdigest():
        return None
    return FullSize(stamp.size, stamp.stages)
