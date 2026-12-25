"""Saying why a map's names went where they did: the placement report and its overlay.

Key names: `placement_report`, which seats a map's names as `letter` does and reports every
seat's cost by term with the card's metrics; `draw_placement`, which draws a report over a
card: each name's box, its runners-up and its leader.

It writes no nib plate and changes no seat: the report is of the lettering `letter` gives
for the same plates, basemap, annotations and style. The overlay is for looking at, not a
map.

Invariants: `placement_report` gives an equal report every time for the same inputs; the
image `draw_placement` is given is not changed.
"""

from PIL import Image, ImageDraw, ImageFont

from pyntpot.maps import lettering_marks
from pyntpot.maps.annotations import Annotations
from pyntpot.maps.basemap import Basemap
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.pipeline import seat_names
from pyntpot.maps.lettering.placement_log import SeatLog, name_reports
from pyntpot.maps.lettering.placement_metrics import measure_placement
from pyntpot.maps.lettering.placement_report import NameReport, PlacementReport, SeatReport
from pyntpot.maps.lettering.placement_water import Water
from pyntpot.maps.plates import Plates
from pyntpot.maps.style import Style

#: The overlay's colours: the seat taken, and the runners-up.
_TAKEN = (20, 60, 200)
_RUNNER_UP = (225, 120, 0)

#: The overlay's line widths and its text's size, in display pixels.
_TAKEN_PX = 1.5
_RUNNER_UP_PX = 0.75
_TEXT_PX = 9.0


def placement_report(
    plates: Plates, basemap: Basemap, annotations: Annotations | None, style: Style
) -> PlacementReport:
    """Report why each name on a map went where it did, without lettering it.

    Every seat is priced to the end, so this takes longer than `letter`.

    Args:
        plates: The painted plates.
        basemap: The basemap they were painted from.
        annotations: The caller's request, as `letter` takes it.
        style: The style the map is lettered in.

    Returns:
        Each name's seat, its cost by term and its runners-up, and the card's metrics. With
        no hand to letter with, a report of no names.

    Raises:
        ValueError: As `letter`.
    """
    card = basemap.card
    width, height = round(card.w), round(card.h)
    hand = lettering_marks.open_hand(style) if style.lettering.labels else None
    log = SeatLog()
    if hand is None:
        nothing = measure_placement([], Water(), [])
        return PlacementReport(width=width, height=height, names=(), metrics=nothing)
    seated = seat_names(plates, basemap, annotations, style, hand, log=log)
    names = _by_rule(seated.labels, log) + name_reports(log)
    metrics = measure_placement(
        seated.labels,
        seated.ground.water,
        seated.ground.route_px,
        dropped=sum(name.seat is None for name in names),
        cost=sum(name.seat.cost for name in names if name.seat is not None),
    )
    return PlacementReport(width=width, height=height, names=names, metrics=metrics)


def _by_rule(labels: list[LabelDraft], log: SeatLog) -> tuple[NameReport, ...]:
    """The names seated by rule and never priced, such as the caller's own places."""
    priced = {id(entry.draft) for entry in log.names}
    return tuple(
        NameReport(
            name=lb.name,
            kind=lb.kind,
            anchor=(lb.px, lb.py),
            seat=SeatReport(box=lb.box, costs={}, lines=tuple(lb.text_lines), leader=lb.leader),
            chosen_by="fixed",
        )
        for lb in labels
        if id(lb) not in priced and lb.box is not None
    )


def draw_placement(image: Image.Image, report: PlacementReport) -> Image.Image:
    """Draw a report over a card: each name's box, its runners-up, its leader and its cost.

    The seat taken is drawn heavy with the seat's cost beside it, and each runner-up light
    with its own.

    Args:
        image: The composed card, at any multiple of its display size.
        report: The card's placement report.

    Returns:
        A new RGB image of the same size.
    """
    out = image.convert("RGB")
    draw = ImageDraw.Draw(out)
    scale = out.width / report.width
    font = ImageFont.load_default(_TEXT_PX * scale)

    def seat(taken: SeatReport, colour: tuple[int, int, int], px: float) -> None:
        """Draw one seat's box, its leader and its cost."""
        x0, y0, x1, y1 = (v * scale for v in taken.box)
        width = max(round(px * scale), 1)
        draw.rectangle((x0, y0, x1, y1), outline=colour, width=width)
        if taken.leader is not None:
            draw.line([(x * scale, y * scale) for x, y in taken.leader], fill=colour, width=width)
        draw.text((x0, y1), f"{taken.cost:.0f}", fill=colour, font=font)

    for name in report.names:
        for other in name.runners_up:
            seat(other, _RUNNER_UP, _RUNNER_UP_PX)
    for name in report.names:
        if name.seat is not None:
            seat(name.seat, _TAKEN, _TAKEN_PX)
    return out
