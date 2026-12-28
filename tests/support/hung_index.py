"""The gallery's index: every picture small, by room or by what it was painted with.

`by_room_page` and `painted_with_page` are the two orders, each at its own address. A picture is once in
the first, and in the second under each function that its script reaches; one that reaches none is in a
last group, so both orders have them all. Each picture carries the words that typing looks for, and the
box to type in is the script's to add: without it the whole index is there.
"""

import html
from collections.abc import Mapping, Sequence

from support.hung_frame import (
    BY_ROOM,
    PAINTED_WITH,
    Gallery,
    document,
    image,
    link,
    picture_address,
)
from support.painted_with import reference_address
from support.pictures import Family, Picture, slug, thumbnail_path

#: The id and the heading of the group of what no listed function painted.
_THE_REST = "the-rest"


def _entry(
    gallery: Gallery, family: Family, picture: Picture, names: Sequence[str], here: str
) -> str:
    """Return one small picture with its title and label."""
    said = [
        picture.title,
        picture.label,
        family.title,
        *(name.rpartition(".")[2] for name in names),
    ]
    small = image(gallery, thumbnail_path(family, picture), here, "")
    label = f"<span>{html.escape(picture.label)}</span>" if picture.label else ""
    return (
        f'<li data-find="{html.escape(" ".join(said).lower())}"><a href="{link(picture_address(family, picture), here)}">'
        f'<span class="small" style="--r:{gallery.ratios(family)[picture.script]:.4f}">{small}</span><cite>{html.escape(picture.title)}</cite></a>{label}</li>'
    )


def _page(
    gallery: Gallery,
    here: str,
    groups: Sequence[tuple[str, str, Sequence[tuple[Family, Picture]]]],
    painted: Mapping[str, tuple[str, ...]],
) -> str:
    """Return an order of the index: its groups, each an id, a heading and its pictures."""
    ways = "".join(
        f'<a href="{link(address, here)}"{' aria-current="page"' if address == here else ""}>{says}</a>'
        for address, says in ((BY_ROOM, "By room"), (PAINTED_WITH, "By what it was painted with"))
    )
    jump = "".join(f'<li><a href="#{ident}">{_plain(says)}</a></li>' for ident, says, _ in groups)
    listed = "\n".join(
        f'<section id="{ident}" class="group"><h2>{says}</h2><ul class="smalls">'
        + "".join(
            _entry(gallery, family, each, painted[each.script], here) for family, each in shown
        )
        + "</ul></section>"
        for ident, says, shown in groups
    )
    body = f"""<div class="index-head"><h1>Index</h1><p class="ways">{ways}</p><div class="find"></div>
<ul class="jump" aria-label="On this page">{jump}</ul></div>
{listed}"""
    about = f"All {len(gallery.order())} pictures of the gallery, small."
    return document(gallery, here, "Index of the gallery | pyntpot", body, about=about)


def _function(name: str) -> str:
    """Return a function's heading, with the way to where the reference describes it."""
    page = link(reference_address(name), PAINTED_WITH)
    return f'<code>{name.rpartition(".")[2]}</code> <a href="{page}">what it does</a>'


def _plain(heading: str) -> str:
    """Return a group's heading without the link to the reference that follows it."""
    return heading.partition(" <a ")[0]


def by_room_page(gallery: Gallery, painted: Mapping[str, tuple[str, ...]]) -> str:
    """Return the index by room, in the order the pictures hang.

    Args:
        gallery: The gallery.
        painted: What each picture was painted with, by script.
    """
    order = gallery.order()
    groups = [
        (slug(room.title), html.escape(room.title), [held for held in order if held[0] == room])
        for room in gallery.families
    ]
    return _page(gallery, BY_ROOM, groups, painted)


def painted_with_page(gallery: Gallery, painted: Mapping[str, tuple[str, ...]]) -> str:
    """Return the index by what the pictures were painted with: a group a function, by name, and then the rest.

    Args:
        gallery: The gallery.
        painted: What each picture was painted with, by script.
    """
    order = gallery.order()
    names = sorted(
        {name for held in painted.values() for name in held},
        key=lambda name: (name.rpartition(".")[2].lower(), name),
    )
    groups = [
        (
            name,
            _function(name),
            [held for held in order if name in painted[held[1].script]],
        )
        for name in names
    ]
    rest = [held for held in order if not painted[held[1].script]]
    if rest:
        groups.append((_THE_REST, "None of these", rest))
    return _page(gallery, PAINTED_WITH, groups, painted)
