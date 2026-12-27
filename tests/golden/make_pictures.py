"""Paint pictures into the gallery, make their thumbnails, and write the gallery's pages.

Run from the repository root as
`PYTHONPATH=tests uv run python tests/golden/make_pictures.py [SCRIPT ...] [--all] [--out DIR]`.
Each SCRIPT is a picture's `script` in its family's file, `examples/pictures/<family>.toml`. The
picture is painted at its script's own size, brought down to the entry's width and encoded at its quality into
`docs/pictures/<family>/`, with its thumbnail. Then every page is written again from the entries, and
the nav's lines with them. With no SCRIPT the pages alone are written, which is what a change to
a paragraph needs.

With `--out DIR` nothing in the repository changes: the pictures are laid out in DIR as they are here, for
`diff_images.py --before . --after DIR`, and no page is written.

A picture over its budget is written all the same and named in the log, with a non-zero exit: lower its
`quality`, then its `width`. `paint_picture` is the painting the pin shares. This module does not decide which pictures there
are, and it does not judge them.
"""

import argparse
import io
import logging
import tempfile
from pathlib import Path

from golden.make_docs_images import downsized, encode
from PIL import Image

from support import REPO_ROOT
from support.examples import run_script
from support.picture_pages import write_pages
from support.pictures import (
    GALLERY_DIR,
    PICTURE_BYTES,
    PICTURES_DIR,
    THUMBNAIL_BYTES,
    Family,
    Picture,
    families,
    picture_path,
    thumbnail_path,
)

logger = logging.getLogger("make_pictures")

#: The most a thumbnail is, wide and high, in pixels: a row of them is one height.
THUMBNAIL_PX = (480, 240)
#: The WebP quality of a thumbnail.
THUMBNAIL_QUALITY = 80


def paint_picture(picture: Picture, work: Path, scripts: Path = PICTURES_DIR) -> bytes:
    """Paint a picture at its script's own size, and return the bytes of its gallery file.

    Args:
        picture: The entry.
        work: An empty directory the script writes into.
        scripts: Where the script is.

    Returns:
        The WebP: no wider than the entry's width, at its quality.
    """
    written = run_script(scripts / f"{picture.script}.py", work)
    with Image.open(written) as opened:
        shown = downsized(opened.convert("RGB"), picture.width)
    return encode(shown, "webp-lossy", picture.quality)


def thumbnail(picture: bytes) -> bytes:
    """Return the bytes of the thumbnail of a gallery file, made from the file and not from a paint."""
    with Image.open(io.BytesIO(picture)) as opened:
        small = opened.convert("RGB")
    small.thumbnail(THUMBNAIL_PX, Image.Resampling.LANCZOS)
    return encode(small, "webp-lossy", THUMBNAIL_QUALITY)


def add_picture(
    family: Family, picture: Picture, gallery: Path = GALLERY_DIR, scripts: Path = PICTURES_DIR
) -> bool:
    """Paint a picture and write it and its thumbnail into a gallery.

    Returns:
        Whether both files are within their budgets.
    """
    with tempfile.TemporaryDirectory() as work:
        painted = paint_picture(picture, Path(work), scripts)
    within = True
    for path, data, most in (
        (picture_path(family, picture), painted, PICTURE_BYTES),
        (thumbnail_path(family, picture), thumbnail(painted), THUMBNAIL_BYTES),
    ):
        target = gallery / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        logger.info("%s: %s bytes of %s", path, len(data), most)
        if len(data) > most:
            logger.error("%s is over its budget", path)
            within = False
    return within


def main(argv: list[str] | None = None) -> int:
    """Paint the named pictures and write the pages; return 1 when a file is over its budget."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="Paint pictures into the gallery.")
    parser.add_argument("scripts", nargs="*", metavar="SCRIPT", help="a picture's script, no .py")
    parser.add_argument("--all", action="store_true", help="paint every picture of the gallery")
    parser.add_argument("--out", type=Path, metavar="DIR", help="lay them out in DIR instead")
    args = parser.parse_args(argv)
    held = families()
    known = {picture.script: (family, picture) for family in held for picture in family.pictures}
    unknown = [script for script in args.scripts if script not in known]
    if unknown:
        parser.error(f"in no family's file: {unknown}")
    gallery = GALLERY_DIR
    if args.out is not None:
        gallery = args.out / GALLERY_DIR.relative_to(REPO_ROOT)
    painted = [
        add_picture(*known[script], gallery) for script in (known if args.all else args.scripts)
    ]
    if args.out is None:
        write_pages(held)
    return 0 if all(painted) else 1


if __name__ == "__main__":
    raise SystemExit(main())
