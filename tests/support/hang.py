"""A room's walls: what hangs together, by hand and then by rule, and where a detail is cut.

`walls` lays out a family's room from its `hang`, and hangs by their shape the pictures it leaves out,
so a new picture is on a wall with no edit. `details` says which pictures have a detail, a piece of
the full-size sheet shown pixel for pixel, and `Detail.box` where it is cut.

Key types: `Hung`, a picture on a wall, whole or a detail of it; `Detail`, a spot and whether it has its wall
to itself. Every picture of a family is hung whole once, and the rule hangs no detail.

It does not write a page, read a picture's file or cut anything: the shapes are given to it.
"""

from collections.abc import Mapping
from typing import NamedTuple

from support.pictures import Family, Picture, Spot, read_piece

#: A picture at least this much wider than it is high has a wall to itself.
WIDE = 1.55

#: How large a detail is with a wall to itself, and beside a picture, in pixels of the full-size sheet.
ALONE_PX = (1800, 760)
IN_COMPANY_PX = (1080, 900)


class Hung(NamedTuple):
    """A picture on a wall: whole, or the detail of it about `spot`."""

    picture: Picture
    spot: Spot | None = None


type Wall = tuple[Hung, ...]


class Detail(NamedTuple):
    """A picture's one detail: its spot, and whether it has its wall to itself."""

    spot: Spot
    alone: bool

    def box(self, size: tuple[int, int]) -> tuple[int, int, int, int]:
        """Return where the detail is cut from a sheet of `size` pixels: left, top, right, bottom.

        The spot is at its middle unless an edge of the sheet is nearer, and it is never larger than the sheet.
        """
        most = ALONE_PX if self.alone else IN_COMPANY_PX
        wide, high = (min(length, full) for length, full in zip(most, size, strict=True))
        left, top = (
            min(max(round(share * full - length / 2), 0), full - length)
            for share, full, length in zip(self.spot, size, (wide, high), strict=True)
        )
        return left, top, left + wide, top + high


def _by_hand(family: Family) -> list[Wall]:
    """Return the walls the family's file gives."""
    held = {picture.script: picture for picture in family.pictures}
    pieces = [[read_piece(text) for text in wall] for wall in family.hang]
    return [tuple(Hung(held[piece.script], piece.spot) for piece in wall) for wall in pieces]


def _by_rule(pictures: list[Picture], ratios: Mapping[str, float]) -> list[Wall]:
    """Hang pictures by their shape, each wall from the first that is left."""
    left, hung = list(pictures), list[Wall]()
    while left:
        first = left.pop(0)
        ratio = ratios[first.script]
        tall = [each for each in left if ratios[each.script] < 1]
        narrow = [each for each in left if ratios[each.script] <= WIDE]
        if ratio > WIDE or not narrow:
            company = []
        elif ratio < 1 and len(tall) >= 2:
            company = tall[:2]
        else:
            company = [max(narrow, key=lambda each: abs(ratios[each.script] - ratio))]
        left = [each for each in left if each not in company]
        hung.append(tuple(Hung(each) for each in (first, *company)))
    return hung


def walls(family: Family, ratios: Mapping[str, float]) -> tuple[Wall, ...]:
    """Lay out a family's room.

    Args:
        family: The family.
        ratios: The width of each of its pictures over its height, by script.

    Returns:
        The walls of its `hang`, then those of the pictures it does not hang whole: one wider than
        `WIDE` alone, three taller than they are wide together, and otherwise two of the most unlike shapes.
    """
    given = _by_hand(family)
    whole = {hung.picture.script for wall in given for hung in wall if hung.spot is None}
    rest = [picture for picture in family.pictures if picture.script not in whole]
    return (*given, *_by_rule(rest, ratios))


def details(family: Family) -> dict[str, Detail]:
    """Return a family's details by their pictures' scripts."""
    return {
        hung.picture.script: Detail(hung.spot, alone=len(wall) == 1)
        for wall in _by_hand(family)
        for hung in wall
        if hung.spot is not None
    }
