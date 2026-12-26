"""Comparing two letterings of one card: which names moved, and crops of them side by side.

Key names: `compare_placements`, which pairs the names of two placement reports and returns
a `NameMove` for each that moved, came or went; `draw_comparison`, which crops both cards
round each of them, the earlier on the left.

It reads reports and images and letters nothing. It does not say which card is better.

Invariants: names are paired by their text and their turn, so a river named twice is compared
with itself in order; a name whose box and lines are the same in both reports is not a move,
whatever its cost did.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from pyntpot.ink.polyline import Box, Point
from pyntpot.maps.lettering.placement_report import NameReport, PlacementReport, SeatReport

#: The least a box has to shift before the name counts as moved, in display pixels.
MOVED_PX = 0.5

#: The clear card left round a crop, the gap between crops and the caption's size, in
#: display pixels.
_PAD_PX = 24.0
_GUTTER_PX = 8.0
_CAPTION_PX = 11.0

_PAPER = (255, 255, 255)
_INK = (30, 30, 30)


@dataclass(frozen=True, kw_only=True)
class NameMove:
    """One name that is not where it was: its seat on the earlier card and on the later.

    Attributes:
        name: The name as it is written.
        anchor: The point the name is about, in display pixels.
        before: Its seat on the earlier card, or None when it was not there.
        after: Its seat on the later card, or None when it is not there.
    """

    name: str
    anchor: Point
    before: SeatReport | None
    after: SeatReport | None

    @property
    def shift_px(self) -> float | None:
        """How far the middle of its box moved, or None when it is on one card only."""
        if self.before is None or self.after is None:
            return None
        return math.dist(_middle(self.before.box), _middle(self.after.box))

    def words(self) -> str:
        """The move in one line: what moved, how far, and what its seat costs now."""
        if self.before is None:
            return f"{self.name}: new"
        if self.after is None:
            return f"{self.name}: gone"
        broken = len(self.after.lines) - len(self.before.lines)
        lines = f", on {len(self.after.lines)} lines" if broken > 0 else ""
        lines = ", on one line" if broken < 0 else lines
        cost = f"cost {self.before.cost:.1f} to {self.after.cost:.1f}"
        return f"{self.name}: moved {self.shift_px:.0f} px{lines}, {cost}"


def compare_placements(before: PlacementReport, after: PlacementReport) -> tuple[NameMove, ...]:
    """Pair the names of two reports of one card and return those that moved, came or went.

    Args:
        before: The earlier report.
        after: The later one.

    Returns:
        One move a name, in the later report's order, the names that are gone last.

    Raises:
        ValueError: The reports are of cards of different sizes.
    """
    if (before.width, before.height) != (after.width, after.height):
        raise ValueError(
            f"the cards differ in size: {before.width} by {before.height} "
            f"and {after.width} by {after.height}"
        )
    was, now = _by_turn(before.names), _by_turn(after.names)
    moves: list[NameMove] = []
    for key in [*now, *(key for key in was if key not in now)]:
        old, new = was.get(key), now.get(key)
        one = new or old
        assert one is not None
        move = NameMove(
            name=one.name,
            anchor=one.anchor,
            before=None if old is None else old.seat,
            after=None if new is None else new.seat,
        )
        if not _still(move):
            moves.append(move)
    return tuple(moves)


def _by_turn(names: Sequence[NameReport]) -> dict[tuple[str, int], NameReport]:
    """Each name's report by its text and which of the names with that text it is."""
    out: dict[tuple[str, int], NameReport] = {}
    for report in names:
        turn = sum(name == report.name for name, _turn in out)
        out[(report.name, turn)] = report
    return out


def _still(move: NameMove) -> bool:
    """Whether a name is where it was, or on neither card."""
    if move.before is None or move.after is None:
        return move.before is move.after
    shifts = (abs(a - b) for a, b in zip(move.before.box, move.after.box, strict=True))
    return max(shifts) < MOVED_PX and move.before.lines == move.after.lines


def draw_comparison(
    before: Image.Image, after: Image.Image, moves: Sequence[NameMove], width: int
) -> Image.Image:
    """Crop both cards round each move and lay the crops side by side, the earlier on the left.

    Args:
        before: The earlier card.
        after: The later card, the same size.
        moves: The moves to show, at least one; `compare_placements` gives them.
        width: The card's width in display pixels, which the moves are measured in.

    Returns:
        An RGB sheet, one captioned row a move, at the cards' own scale.

    Raises:
        ValueError: There is no move to show, or the cards differ in size.
    """
    if not moves:
        raise ValueError("no name moved, so there is nothing to show")
    if before.size != after.size:
        raise ValueError(f"the cards differ in size: {before.size} and {after.size}")
    scale = before.width / width
    gutter, caption = round(_GUTTER_PX * scale), round(_CAPTION_PX * scale)
    crops = [_window(move, scale, before.size) for move in moves]
    wide = max(x1 - x0 for x0, _y0, x1, _y1 in crops)
    rows = [y1 - y0 + caption + 2 * gutter for _x0, y0, _x1, y1 in crops]
    sheet = Image.new("RGB", (2 * wide + 3 * gutter, sum(rows) + gutter), _PAPER)
    draw, font = ImageDraw.Draw(sheet), ImageFont.load_default(caption)
    y = gutter
    for move, crop, row in zip(moves, crops, rows, strict=True):
        draw.text((gutter, y), move.words(), fill=_INK, font=font)
        for k, card in enumerate((before, after)):
            at = (gutter + k * (wide + gutter), y + caption + gutter)
            sheet.paste(card.convert("RGB").crop(crop), at)
        y += row
    return sheet


def _window(move: NameMove, scale: float, size: tuple[int, int]) -> tuple[int, int, int, int]:
    """The part of a card that shows a name's pin and both its seats, in the card's own pixels."""
    boxes: list[Box] = [seat.box for seat in (move.before, move.after) if seat is not None]
    x, y = move.anchor
    x0, y0, x1, y1 = zip(*boxes, (x, y, x, y), strict=True)
    return (
        max(math.floor((min(x0) - _PAD_PX) * scale), 0),
        max(math.floor((min(y0) - _PAD_PX) * scale), 0),
        min(math.ceil((max(x1) + _PAD_PX) * scale), size[0]),
        min(math.ceil((max(y1) + _PAD_PX) * scale), size[1]),
    )


def _middle(box: Box) -> Point:
    """The middle of a box."""
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
