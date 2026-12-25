"""Write a small SVG drawing to a file and read it, for the SVG reader's tests.

The default box and canvas are both 100 by 100, so a drawing's own coordinates are the
canvas pixels a test pins.
"""

from pathlib import Path

from pyntpot.ink import Shape, read_svg

#: The root's attributes: the SVG namespace and a box of 100 by 100.
ROOT = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"'


def drawing(body: str, root: str = ROOT, before: str = "") -> str:
    """Return an SVG file's text: `before`, then an `svg` element with `root` holding `body`."""
    return f"{before}<svg {root}>{body}</svg>"


def read_text(directory: Path, text: str | bytes, **options: float) -> list[Shape]:
    """Write `text` as an SVG file in `directory` and read it on a 100 by 100 canvas."""
    path = directory / "drawing.svg"
    path.write_bytes(text.encode() if isinstance(text, str) else text)
    return read_svg(path, w=100, h=100, **options)


def read_body(directory: Path, body: str, **options: float) -> list[Shape]:
    """Read a drawing whose `svg` element holds `body`."""
    return read_text(directory, drawing(body), **options)
