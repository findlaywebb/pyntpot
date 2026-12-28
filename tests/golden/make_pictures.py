"""Paint pictures into the gallery, make their thumbnails, and write the gallery's pages.

Run from the repository root as
`PYTHONPATH=tests uv run python tests/golden/make_pictures.py [SCRIPT ...] [--all] [--details] [--out DIR]`.
Each SCRIPT is a picture's `script` in its family's file, `examples/pictures/<family>.toml`. The
picture is painted at its script's own size, brought down to the entry's width and encoded at its quality into
`docs/pictures/<family>/`, with its thumbnail. The means of its blocks before it was encoded go into
`tests/golden/pictures/<family>/`, for the pin (`support.block_means`). Then every page is written again from the entries, and
the nav's lines with them. With no SCRIPT the pages alone are written, which is what a change to
a paragraph needs.

A picture whose family's hang has a spot in it also has its detail cut from the same paint
(`golden.details`). With `--details` only the pictures with a spot are painted, of the SCRIPTs named or
of them all, and only their details are written: no picture, thumbnail or means. Every run letters the
name of a room that has none, or whose title has changed.

With `--out DIR` nothing in the repository changes: the pictures are laid out in DIR as they are here, for
`diff_images.py --before . --after DIR`, and no page is written.

A picture over its budget is written all the same and named in the log, with a non-zero exit: lower its
`quality`, then its `width`. A detail that no quality brings under its budget is the same. `paint_picture` is the painting the pin shares: a `Painted`. This module does not decide which pictures there
are, and it does not judge them.
"""

import argparse
import io
import logging
import tempfile
from pathlib import Path
from typing import NamedTuple

from golden.details import write_detail, write_name
from golden.make_docs_images import downsized, encode
from PIL import Image

from support import REPO_ROOT
from support.block_means import as_png, block_means
from support.examples import run_script
from support.hang import details
from support.picture_pages import write_pages
from support.pictures import (
    GALLERY_DIR,
    MEANS_DIR,
    PICTURE_BYTES,
    PICTURES_DIR,
    THUMBNAIL_BYTES,
    Family,
    Picture,
    detail_path,
    families,
    means_path,
    picture_path,
    thumbnail_path,
)

logger = logging.getLogger("make_pictures")

#: The most a thumbnail is, wide and high, in pixels: a row of them is one height.
THUMBNAIL_PX = (480, 240)
#: The WebP quality of a thumbnail.
THUMBNAIL_QUALITY = 80


class Painted(NamedTuple):
    """A fresh paint: the picture at the width it is shown, its gallery file's bytes, and the whole sheet."""

    shown: Image.Image
    file: bytes
    sheet: Image.Image


def _sheet(picture: Picture, work: Path, scripts: Path) -> Image.Image:
    """Run a picture's script and return what it painted, at the script's own size."""
    with Image.open(run_script(scripts / f"{picture.script}.py", work)) as opened:
        return opened.convert("RGB")


def _cut(sheet: Image.Image, family: Family, picture: Picture, root: Path) -> bool:
    """Write a picture's detail under `root` if the hang has one; return whether it is within budget."""
    detail = details(family).get(picture.script)
    if detail is None:
        return True
    target = root / GALLERY_DIR.relative_to(REPO_ROOT) / detail_path(family, picture)
    return write_detail(sheet, detail, target)


def add_detail(
    family: Family, picture: Picture, root: Path = REPO_ROOT, scripts: Path = PICTURES_DIR
) -> bool:
    """Paint a picture and write its detail alone under `root`, if the hang has one.

    Returns:
        Whether the detail is within its budget.
    """
    with tempfile.TemporaryDirectory() as work:
        sheet = _sheet(picture, Path(work), scripts)
    return _cut(sheet, family, picture, root)


def paint_picture(picture: Picture, work: Path, scripts: Path = PICTURES_DIR) -> Painted:
    """Paint a picture at its script's own size, and return it as it is shown.

    Args:
        picture: The entry.
        work: An empty directory the script writes into.
        scripts: Where the script is.

    Returns:
        The picture, no wider than its entry's width, and a WebP of it at its entry's quality.
    """
    sheet = _sheet(picture, work, scripts)
    shown = downsized(sheet, picture.width)
    return Painted(shown, encode(shown, "webp-lossy", picture.quality), sheet)


def thumbnail(picture: bytes) -> bytes:
    """Return the bytes of the thumbnail of a gallery file, made from the file and not from a paint."""
    with Image.open(io.BytesIO(picture)) as opened:
        small = opened.convert("RGB")
    small.thumbnail(THUMBNAIL_PX, Image.Resampling.LANCZOS)
    return encode(small, "webp-lossy", THUMBNAIL_QUALITY)


def add_picture(
    family: Family, picture: Picture, root: Path = REPO_ROOT, scripts: Path = PICTURES_DIR
) -> bool:
    """Paint a picture and write its file, its thumbnail, its block means and its detail, under `root`.

    Returns:
        Whether the picture, its thumbnail and its detail are within their budgets.
    """
    with tempfile.TemporaryDirectory() as work:
        painted = paint_picture(picture, Path(work), scripts)
    gallery, means = (root / held.relative_to(REPO_ROOT) for held in (GALLERY_DIR, MEANS_DIR))
    small = thumbnail(painted.file)
    for target, data in (
        (gallery / picture_path(family, picture), painted.file),
        (gallery / thumbnail_path(family, picture), small),
        (means / means_path(family, picture), as_png(block_means(painted.shown))),
    ):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        logger.info("%s: %s bytes", target.relative_to(root), len(data))
    over = [
        f"{len(data)} bytes, over the {most} a {kind} may be"
        for kind, data, most in (
            ("picture", painted.file, PICTURE_BYTES),
            ("thumbnail", small, THUMBNAIL_BYTES),
        )
        if len(data) > most
    ]
    for each in over:
        logger.error("%s: %s", picture.name, each)
    return _cut(painted.sheet, family, picture, root) and not over


def main(argv: list[str] | None = None) -> int:
    """Paint what is asked for, letter the rooms' names and write the pages; return 1 when over budget."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="Paint pictures into the gallery.")
    parser.add_argument("scripts", nargs="*", metavar="SCRIPT", help="a picture's script, no .py")
    parser.add_argument("--all", action="store_true", help="paint every picture of the gallery")
    parser.add_argument("--details", action="store_true", help="paint for the details alone")
    parser.add_argument("--out", type=Path, metavar="DIR", help="lay them out in DIR instead")
    args = parser.parse_args(argv)
    held = families()
    known = {picture.script: (family, picture) for family in held for picture in family.pictures}
    unknown = [script for script in args.scripts if script not in known]
    if unknown:
        parser.error(f"in no family's file: {unknown}")
    root = args.out or REPO_ROOT
    if args.details:
        spotted = {script for family in held for script in details(family)}
        named = [script for script in (args.scripts or known) if script in spotted]
        painted = [add_detail(*known[script], root) for script in named]
    else:
        named = known if args.all else args.scripts
        painted = [add_picture(*known[script], root) for script in named]
    painted += [write_name(family, root) for family in held if family.pictures]
    if args.out is None:
        write_pages(held)
    return 0 if all(painted) else 1


if __name__ == "__main__":
    raise SystemExit(main())
