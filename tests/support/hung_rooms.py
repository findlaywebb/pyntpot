"""The gallery's first page and its rooms: walls of one picture, two or three, with details between them.

`front_page` has the first few walls of every room, and `room_page` all the walls of one. A wall is laid
out by what is on it: a wide picture from edge to edge, one alone with its label beside it, a pair of
unequal size, three small ones, a picture facing a detail of itself, or a detail as a band across the
page. Every second wall hangs the other way round.

Each heading of the Markdown page that a hung page takes the place of has its id here: the rooms' on the
first page, and on a room's page every picture's, on its figure. It does not choose what hangs together
(`support.hang`).
"""

import html

from support.hang import WIDE, Hung, Wall
from support.hung_frame import (
    BY_ROOM,
    EDGE_TO_EDGE,
    FRONT,
    Gallery,
    document,
    image,
    link,
    picture_address,
    room_address,
)
from support.pictures import Family, Spot, detail_path, lettering_path, picture_path, slug

_COUNTS = [
    "no",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
]


def _figure(
    gallery: Gallery, family: Family, hung: Hung, here: str, *, first: bool, marked: bool
) -> str:
    """Return a picture on a wall with its title and label, all leading to its page."""
    picture, page = hung.picture, link(picture_address(family, hung.picture), here)
    label = f"<span>{html.escape(picture.label)}</span>" if picture.label else ""
    ident = f' id="{picture.anchor}"' if marked else ""
    shown = image(gallery, picture_path(family, picture), here, picture.alt, first=first)
    return (
        f'<figure{ident} style="--r:{gallery.ratios(family)[picture.script]:.4f}"><a href="{page}">{shown}</a>'
        f'<figcaption><a href="{page}"><cite>{html.escape(picture.title)}</cite></a>{label}</figcaption></figure>'
    )


def spot_mark(spot: Spot) -> str:
    """Return the end of an address that opens the close view about a spot, as the script reads it."""
    return "#at-{:.0f}-{:.0f}".format(*(share * 100 for share in spot))


def _detail(gallery: Gallery, family: Family, hung: Hung, spot: Spot, here: str) -> str:
    """Return a detail with its caption, leading to the same spot in the close view."""
    title = html.escape(hung.picture.title)
    page = link(picture_address(family, hung.picture), here) + spot_mark(spot)
    path, alt = (
        detail_path(family, hung.picture),
        f"A detail of {hung.picture.title}, at actual size",
    )
    return (
        f'<figure class="detail"><a href="{page}">{image(gallery, path, here, alt)}</a>'
        f'<figcaption><a href="{page}">Detail at actual size</a> <span>{title}</span></figcaption></figure>'
    )


def _kind(gallery: Gallery, family: Family, wall: Wall) -> str:
    """Return how a wall is laid out, which is the name of its style."""
    whole = [hung.picture for hung in wall if hung.spot is None]
    if not whole:
        return "band" if len(wall) == 1 else "pair"
    if len(whole) < len(wall):
        return "facing" if len(wall) == 2 else "three"
    if len(whole) > 1:
        return "pair" if len(whole) == 2 else "three"
    ratio = gallery.ratios(family)[whole[0].script]
    return "wide" if ratio > EDGE_TO_EDGE else "broad" if ratio > WIDE else "alone"


def _walls(
    gallery: Gallery, family: Family, hung: tuple[Wall, ...], here: str, *, opens: bool
) -> list[str]:
    """Return walls as HTML, the first asked for before anything else in the room that `opens` the page.

    On a room's own page each picture has its id.
    """
    turned = gallery.families.index(family) % 2 == 1
    out = []
    for number, wall in enumerate(hung):
        kind = _kind(gallery, family, wall)
        shown = "".join(
            _detail(gallery, family, each, each.spot, here)
            if each.spot
            else _figure(
                gallery, family, each, here, first=opens and number == 0, marked=here != FRONT
            )
            # A picture stands before the detail that it faces, and the style turns them round.
            for each in (
                sorted(wall, key=lambda hung: bool(hung.spot)) if kind == "facing" else wall
            )
        )
        out.append(f'<div class="wall {kind}{" turned" if turned else ""}">{shown}</div>')
        if kind != "band":
            turned = not turned
    return out


def _head(gallery: Gallery, family: Family, here: str, *, opens: bool) -> str:
    """Return a room's name and its opening words. The name of the room that `opens` the page is on the first screen."""
    title, path = html.escape(family.title), lettering_path(family)
    name = title
    if path in gallery.sizes:
        name = image(gallery, path, here, family.title, first=opens)
    if here == FRONT:
        name = f'<h2><a href="{link(room_address(family), here)}">{name}</a></h2>'
    else:
        name = f'<h1 id="{slug(family.title)}">{name}</h1>'
    intro = gallery.words[f"{family.name}#{slug(family.title)}"]
    return f'<div class="room-head">{name}<div class="intro">{intro}</div></div>'


def _front_room(gallery: Gallery, family: Family, *, opens: bool) -> str:
    """Return a room's part of the first page. In the first room the picture comes before the room's name."""
    hung = gallery.walls(family)[: family.front]
    shown = _walls(gallery, family, hung, FRONT, opens=opens)
    shown.insert(1 if opens else 0, _head(gallery, family, FRONT, opens=opens))
    left = len(family.pictures) - sum(each.spot is None for wall in hung for each in wall)
    title, more = html.escape(family.title), ""
    if left:
        count = _COUNTS[left].capitalize() if left < len(_COUNTS) else str(left)
        page = link(room_address(family), FRONT)
        more = f'<p class="more"><a href="{page}">{count} more in {title}</a></p>'
    kind = "room opening" if opens else "room"
    return (
        f'<section id="{slug(family.title)}" class="{kind}" aria-label="{title}">'
        f"{''.join(shown)}{more}</section>"
    )


def front_page(gallery: Gallery) -> str:
    """Return the gallery's first page: the first walls of each room, then how to paint a picture yourself."""
    rooms = "\n".join(
        _front_room(gallery, family, opens=number == 0)
        for number, family in enumerate(gallery.families)
    )
    body = f"""<h1 id="gallery" class="unseen">Gallery</h1>
{rooms}
<p class="onward"><a href="{link(BY_ROOM, FRONT)}">All of them at one look</a></p>
<section id="paint-one-yourself" class="yourself"><h2>Paint one yourself</h2>
{gallery.words["index#paint-one-yourself"]}
</section>"""
    about = "Finished pictures, all painted by pyntpot, hung in rooms."
    return document(gallery, FRONT, "Gallery | pyntpot", body, about=about)


def room_page(gallery: Gallery, family: Family) -> str:
    """Return a room's page: its name, every wall, and the way to the next room."""
    here = room_address(family)
    shown = _walls(gallery, family, gallery.walls(family), here, opens=True)
    after = gallery.families[(gallery.families.index(family) + 1) % len(gallery.families)]
    title = html.escape(family.title)
    body = f"""<section class="room whole" aria-label="{title}">{_head(gallery, family, here, opens=True)}{"".join(shown)}</section>
<p class="onward"><a href="{link(room_address(after), here)}">Next, {html.escape(after.title)}</a></p>"""
    about = f"{family.title}: {len(family.pictures)} pictures painted by pyntpot."
    return document(gallery, here, f"{family.title} | pyntpot", body, about=about)
