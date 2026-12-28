"""What every hung page of the gallery shares: what is at hand to show, addresses, and the page round its pictures.

The site's gallery is a set of whole HTML documents outside the theme (ADR 0120). `Gallery` holds what
they are made from: the families, the size of every image that is there, and the words that MkDocs
rendered of the Markdown pages, which `parts` takes apart. `document` puts a page's body between its bar
and its foot, `link` gives one address as another page has to write it, and `image` an `<img>` with its
size, so that nothing moves as it loads, and with the tone of its sheet to stand there until it comes.

An address is a path from the site's root, `pictures/atlas/`, and a page is written at one. What is not
there is left out: a detail with no file is taken off its wall, and a room with no lettered name has its
title set in type. It does not import MkDocs, write a file or lay out a wall.
"""

import html
import posixpath
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from support.hang import Wall, walls
from support.pictures import (
    GALLERY_DIR,
    Family,
    Picture,
    detail_path,
    picture_path,
    slug,
    thumbnail_path,
)

#: The gallery's first page, and the two orders of its index.
FRONT = "pictures/"
BY_ROOM = "pictures/by-room/"
PAINTED_WITH = "pictures/painted-with/"

#: A picture wider than this many times its height goes from edge to edge of the window.
EDGE_TO_EDGE = 2.2

#: Where a picture's script is read on GitHub.
SCRIPTS_URL = "https://github.com/findlaywebb/pyntpot/blob/main/examples/pictures"

_HEADING = re.compile(r'<h[12] id="(?P<id>[^"]+)">.*?</h[12]>', re.DOTALL)
#: What the Markdown pages say to someone who reads them on GitHub.
_ON_GITHUB = re.compile(
    r'<(?P<tag>\w+)[^>]*\sclass="[^"]*\bon-github\b[^"]*"[^>]*>.*?</(?P=tag)>\s*', re.DOTALL
)
_HERE = ' aria-current="page"'


@dataclass(frozen=True)
class Gallery:
    """What the hung pages are made from.

    Attributes:
        families: The families that have pictures, in the gallery's order.
        sizes: The width and height of every image that is there, by its path under `docs/pictures/`.
        words: The HTML that MkDocs rendered under each heading of the Markdown pages, by page and
            heading: `atlas#africa-in-hachures`, `index#paint-one-yourself`.
        tones: The mean colour of each picture, `#rrggbb`, by its path and those of its thumbnail and its detail.
    """

    families: tuple[Family, ...]
    sizes: Mapping[str, tuple[int, int]]
    words: Mapping[str, str]
    tones: Mapping[str, str] = field(default_factory=dict)

    def ratios(self, family: Family) -> dict[str, float]:
        """Return the width of each of a family's pictures over its height, by script."""
        sizes = {each.script: self.sizes[picture_path(family, each)] for each in family.pictures}
        return {script: wide / high for script, (wide, high) in sizes.items()}

    def walls(self, family: Family) -> tuple[Wall, ...]:
        """Return a room's walls, without the details that have no file."""
        shown = (
            tuple(
                hung
                for hung in wall
                if hung.spot is None or detail_path(family, hung.picture) in self.sizes
            )
            for wall in walls(family, self.ratios(family))
        )
        return tuple(wall for wall in shown if wall)

    def order(self) -> list[tuple[Family, Picture]]:
        """Return every picture with its family, in the order they hang."""
        return [
            (family, hung.picture)
            for family in self.families
            for wall in self.walls(family)
            for hung in wall
            if hung.spot is None
        ]


def read_gallery(
    held: Iterable[Family], words: Mapping[str, str], folder: Path = GALLERY_DIR
) -> Gallery:
    """Return the families that have pictures, with the sizes and the tones of the images under a folder."""
    shown = tuple(family for family in held if family.pictures)
    sizes, tones = {}, {}
    for path in sorted(folder.rglob("*.webp")):
        with Image.open(path) as opened:
            sizes[path.relative_to(folder).as_posix()] = opened.size
    for family in shown:
        for each in family.pictures:
            small = thumbnail_path(family, each)
            if small in sizes:
                paths = (small, picture_path(family, each), detail_path(family, each))
                tones |= dict.fromkeys(paths, _tone(folder / small))
    return Gallery(shown, sizes, words, tones)


def _tone(path: Path) -> str:
    """Return the mean colour of an image, as `#rrggbb`."""
    with Image.open(path) as opened:
        one = opened.convert("RGB").resize((1, 1), Image.Resampling.BOX)
    return "#" + one.tobytes().hex()


def parts(rendered: str) -> dict[str, str]:
    """Return what a rendered page has under each of its first and second level headings, by the heading's id.

    What is for a reader on GitHub, of the class `on-github`, is left out.
    """
    rendered = _ON_GITHUB.sub("", rendered)
    found = list(_HEADING.finditer(rendered))
    ends = [heading.start() for heading in found[1:]] + [len(rendered)]
    return {
        heading["id"]: rendered[heading.end() : end].strip()
        for heading, end in zip(found, ends, strict=True)
    }


def room_address(family: Family) -> str:
    """Return a room's address."""
    return f"{FRONT}{family.name}/"


def picture_address(family: Family, picture: Picture) -> str:
    """Return the address of a picture's own page."""
    return f"{FRONT}{family.name}/{picture.name}/"


def link(target: str, here: str) -> str:
    """Return an address as the page at `here` writes it, with its `#id` when it has one."""
    path, mark, ident = target.partition("#")
    if path == here:
        return f"{mark}{ident}" or "./"
    slash = "/" if path.endswith("/") or not path else ""
    return f"{posixpath.relpath(path or '.', here or '.')}{slash}{mark}{ident}"


def image(gallery: Gallery, path: str, here: str, alt: str, *, first: bool = False) -> str:
    """Return an image of `docs/pictures/` with its size and tone.

    It is asked for when it is near, or before anything else when it is `first`, which is for the first screen.
    """
    wide, high = gallery.sizes[path]
    when = 'fetchpriority="high"' if first else 'loading="lazy"'
    tone = f' style="--tone:{gallery.tones[path]}"' if path in gallery.tones else ""
    return (
        f'<img src="{link(FRONT + path, here)}" width="{wide}" height="{high}" '
        f'alt="{html.escape(alt)}"{tone} {when} decoding="async">'
    )


def _bar(gallery: Gallery, here: str, room: Family | None) -> str:
    """Return the bar: the site's home, the gallery's first page, the rooms and the index."""
    rooms = []
    for family in gallery.families:
        address = room_address(family)
        now = _HERE if address == here else ' aria-current="true"' if family == room else ""
        # On the first page the script marks the room that is in front of the visitor.
        marked = f' data-room="{slug(family.title)}"' if here == FRONT else ""
        rooms.append(
            f'<a href="{link(address, here)}"{now}{marked}>{html.escape(family.title)}</a>'
        )
    index = _HERE if here in (BY_ROOM, PAINTED_WITH) else ""
    return (
        f'<header><a class="mark" href="{link("", here)}">pyntpot</a>'
        f'<nav aria-label="Gallery"><a class="front" href="{link(FRONT, here)}"'
        f"{_HERE if here == FRONT else ''}>Gallery</a>{''.join(rooms)}"
        f'<a class="index" href="{link(BY_ROOM, here)}"{index}>Index</a></nav></header>'
    )


def document(
    gallery: Gallery,
    here: str,
    title: str,
    body: str,
    *,
    about: str,
    room: Family | None = None,
) -> str:
    """Return a whole page.

    Args:
        gallery: The gallery.
        here: The page's address.
        title: Its name in the browser's tab.
        body: The HTML between the bar and the foot.
        about: What it shows, on one line, for a search engine.
        room: The room a picture's page is in, marked in the bar.
    """
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(about)}">
<link rel="icon" href="{link("assets/images/favicon.png", here)}">
<link rel="preload" as="font" type="font/ttf" href="{link("assets/OldStandard-Regular.ttf", here)}" crossorigin>
<link rel="stylesheet" href="{link("stylesheets/hung-gallery.css", here)}">
<script src="{link("javascripts/hung-gallery.js", here)}" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to the pictures</a>
{_bar(gallery, here, room)}
<main id="main">
{body}
</main>
<footer><p>Every picture here was painted by a script in Python, with <a href="{link("", here)}">pyntpot</a>.</p></footer>
</body>
</html>
"""
