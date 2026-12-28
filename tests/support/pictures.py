"""The gallery's registry: every finished picture, the family it is in, and what it may weigh.

A picture is one script in `examples/pictures/` and one `[[picture]]` in its family's file there,
`<family>.toml`, which also holds the family's title, its place in the gallery and its opening
paragraph. A new family is a new file. Everything else is made from the two: the picture and its
thumbnail (`golden/make_pictures.py`), and the pages and their lines in the nav
(`support.picture_pages`).

Key types: `Picture`, one entry; `Family`, a file of them; `Piece`, a picture or a detail of one, as a
family's `hang` names it (`read_piece`). `read_family` reads one file and `families` all of them, in
the gallery's order. `PICTURE_BYTES`, `THUMBNAIL_BYTES`, `DETAIL_BYTES`, `LETTERING_BYTES`,
`FAMILY_BYTES` and `GALLERY_BYTES` are the budgets (ADRs 0115 and 0120), in decimal bytes.

A file that says something else is refused: an unknown key, a missing or empty one, a script given
twice, two titles that would share an address on the page, a hang that names a picture the family
has not. It does not paint, measure or write anything, it does not look for the script
(`tests/docs/test_pictures.py` does), and it does not lay out a room: `support.hang` does.
"""

import re
import sys
import tomllib
from collections import Counter
from pathlib import Path
from typing import Annotated, NamedTuple, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from support import REPO_ROOT

#: Where the pictures' scripts, their helpers and their families' files are.
PICTURES_DIR: Path = REPO_ROOT / "examples" / "pictures"

#: Where the pictures, their thumbnails and the pages that show them are.
GALLERY_DIR: Path = REPO_ROOT / "docs" / "pictures"

#: Where the means of the pictures' blocks are, which the pin compares (`support.block_means`).
MEANS_DIR: Path = REPO_ROOT / "tests" / "golden" / "pictures"

#: The most one picture may weigh.
PICTURE_BYTES = 350_000
#: The most one thumbnail may weigh.
THUMBNAIL_BYTES = 25_000
#: The most one detail may weigh: a piece of a picture's full-size sheet, pixel for pixel.
DETAIL_BYTES = 250_000
#: The most a room's name, lettered in ink, may weigh.
LETTERING_BYTES = 25_000
#: The most one family's pictures, thumbnails and details may weigh together.
FAMILY_BYTES = 4_500_000
#: The most the whole gallery may weigh.
GALLERY_BYTES = 25_000_000

type _Line = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, pattern=r"\A[^\n]*\z")
]
type _Prose = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
type _Script = Annotated[str, StringConstraints(pattern=r"\A[a-z][a-z0-9_]*\z")]

_SHARE = r"(?:0?\.[0-9]+|0|1(?:\.0+)?)"
type _Piece = Annotated[
    str, StringConstraints(pattern=rf"\A[a-z][a-z0-9_]*(?:@{_SHARE},{_SHARE})?\z")
]

#: Names under a family's address that are not pictures, and under the gallery's that are not families.
_NOT_PICTURES = frozenset({"details", "thumbnails"})
_NOT_FAMILIES = frozenset({"by-room", "lettering", "painted-with"})

#: A spot on a sheet, across and down from its top left corner, in shares of its width and height.
type Spot = tuple[float, float]


class Piece(NamedTuple):
    """One thing on a wall: a picture whole, or a detail of it about a spot."""

    script: str
    spot: Spot | None


def read_piece(text: str) -> Piece:
    """Read a piece as a family's `hang` has it: `script`, or `script@x,y` for a detail about that spot.

    The text is one that `Family` has let through; it is not checked again here.
    """
    script, at, spot = text.partition("@")
    if not at:
        return Piece(script, None)
    across, down = map(float, spot.split(","))
    return Piece(script, (across, down))


class _Entry(BaseModel):
    """What both kinds of entry keep to: no key but the ones they name, and no change once read."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


def slug(title: str) -> str:
    """Return a heading's address on its page, as the site and GitHub both make it."""
    return re.sub(r"[\s-]+", "-", re.sub(r"[^\w\s-]", "", title).strip().lower())


class Picture(_Entry):
    """One finished picture: the script that paints it, and what the gallery says of it.

    Attributes:
        script: The script in `examples/pictures/`, without `.py`.
        title: The picture's heading.
        alt: What the picture shows, on one line, for someone who cannot see it.
        how: How it was painted, in Markdown: which functions it leans on, and what is odd about it.
        data: Where its data came from and under what licence, in Markdown; empty when it shows none.
            Nowhere else says it.
        reads: The files of `examples/pictures/data/` it is painted from, by their paths there.
        width: The widest the committed file is, in pixels. A script that paints narrower is not enlarged.
        quality: The WebP quality of the committed file.
        label: What hangs beside it on the site, on one line, as on a museum's wall: means, maker, year.
        beside: Up to three pictures of any family to see beside it, by script, each with what to look for.
    """

    script: _Script
    title: _Line
    alt: _Line
    how: _Prose
    data: Annotated[str, StringConstraints(strip_whitespace=True)] = ""
    reads: list[_Line] = []
    width: int = Field(default=1280, ge=600, le=1400)
    quality: int = Field(default=82, ge=60, le=95)
    label: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"\A[^\n]*\z")] = ""
    beside: Annotated[dict[_Script, _Line], Field(max_length=3)] = {}

    @model_validator(mode="after")
    def _own_name_and_own_data(self) -> Self:
        """Refuse a script whose name is taken, data with no source, and a picture beside itself."""
        if self.script in sys.stdlib_module_names:
            raise ValueError(f"script {self.script!r} has the name of a module of Python's own")
        if self.name in _NOT_PICTURES:
            raise ValueError(f"script {self.script!r} has the name of a folder of the gallery's")
        if self.script in self.beside:
            raise ValueError(f"{self.script} is beside itself")
        if self.reads and not self.data:
            raise ValueError(
                f"{self.script} reads {self.reads}, and has no `data` to say whose they are"
            )
        return self

    @property
    def name(self) -> str:
        """The picture's name in every file made for it: the script's, hyphenated."""
        return self.script.replace("_", "-")

    @property
    def anchor(self) -> str:
        """The heading's address on its page, as the site and GitHub both make it from the title."""
        return slug(self.title)


class Family(_Entry):
    """The pictures of one page, in its order.

    Attributes:
        name: The file's name without `.toml`, and the page's.
        title: The page's heading and its name in the nav, where a colon would end it.
        place: Where the family stands in the gallery, the lowest first; gaps are fine.
        intro: The page's opening, in Markdown.
        pictures: Its pictures; a family with none has no page.
        hang: The walls of its room on the site, in order, each of one to three pieces (`read_piece`). A
            picture it leaves out is hung by rule after them (`support.hang`).
        front: How many of its walls hang on the gallery's first page.
    """

    name: str
    title: Annotated[_Line, StringConstraints(pattern=r"\A[^:]*\z")]
    place: int
    intro: _Prose
    pictures: tuple[Picture, ...] = ()
    hang: list[Annotated[list[_Piece], Field(min_length=1, max_length=3)]] = []
    front: int = Field(default=3, ge=1)

    @model_validator(mode="after")
    def _each_picture_once(self) -> Self:
        """Refuse two entries of one script, or two that share an address."""
        for kind in ("script", "anchor"):
            seen = Counter(getattr(picture, kind) for picture in self.pictures)
            twice = [value for value, times in seen.items() if times > 1]
            if twice:
                raise ValueError(f"more than one picture has the {kind} {twice}")
        return self

    @model_validator(mode="after")
    def _own_address_and_own_walls(self) -> Self:
        """Refuse a name the gallery uses, a stranger on a wall, and a picture hung whole or in detail twice."""
        if self.name in _NOT_FAMILIES:
            raise ValueError(f"a family called {self.name!r} would have another page's address")
        hung = [read_piece(text) for wall in self.hang for text in wall]
        strangers = {piece.script for piece in hung} - {picture.script for picture in self.pictures}
        if strangers:
            raise ValueError(f"hang has {sorted(strangers)}, and the family has no such picture")
        seen = Counter((piece.script, piece.spot is None) for piece in hung)
        twice = [script for (script, _), times in seen.items() if times > 1]
        if twice:
            raise ValueError(f"hang has {twice} more than once, whole or in detail")
        return self


def read_family(path: Path) -> Family:
    """Read one family's file.

    Args:
        path: The file, `<family>.toml`.

    Returns:
        The family, named for the file, its pictures in the file's order.

    Raises:
        ValueError: When the file is not TOML, or its entries are not a family's.
    """
    try:
        held = tomllib.loads(path.read_text(encoding="utf-8"))
        # The file says `[[picture]]`, since each table is one; a family has `pictures`.
        tables = held.pop("picture", [])
        pictures = tuple(Picture.model_validate(table) for table in tables)
        return Family.model_validate({**held, "name": path.stem, "pictures": pictures})
    except ValueError as exc:
        raise ValueError(f"{path.name}: {exc}") from exc


def families(folder: Path = PICTURES_DIR) -> tuple[Family, ...]:
    """Read every family's file in a folder, in the gallery's order.

    Raises:
        ValueError: When one is not a family's, or has a picture beside another that no family has.
    """
    held = sorted(map(read_family, folder.glob("*.toml")), key=lambda each: (each.place, each.name))
    known = {picture.script for family in held for picture in family.pictures}
    for family in held:
        for picture in family.pictures:
            if strangers := sorted(picture.beside.keys() - known):
                raise ValueError(
                    f"{family.name}.toml: {picture.script} has beside it {strangers}, in no family"
                )
    return tuple(held)


def picture_path(family: Family, picture: Picture) -> str:
    """Return a picture's path under the gallery."""
    return f"{family.name}/{picture.name}.webp"


def thumbnail_path(family: Family, picture: Picture) -> str:
    """Return a picture's thumbnail's path under the gallery."""
    return f"{family.name}/thumbnails/{picture.name}.webp"


def detail_path(family: Family, picture: Picture) -> str:
    """Return a picture's detail's path under the gallery; a picture has one at most."""
    return f"{family.name}/details/{picture.name}.webp"


def lettering_path(family: Family) -> str:
    """Return the path under the gallery of a room's name, lettered in ink."""
    return f"lettering/{family.name}.webp"


def means_path(family: Family, picture: Picture) -> str:
    """Return the path of a picture's block means under `MEANS_DIR`."""
    return f"{family.name}/{picture.name}.png"
