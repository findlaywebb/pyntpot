"""How each part of a drawing is painted, said once for every part of a kind.

Key names: `Handling`, how one kind of part is painted; `Recipe`, which kinds a drawing has and how
each is handled; `Grade`, one strength or a pair to run between; `LayFill` and `LayStroke`, a
caller's own way of laying a fill or a stroke. `settled` is what a recipe comes to for one shape.

A recipe is read from the top: an entry applies to every shape its selector picks, by the shape's own
name or by a group it is in, and a later entry changes what it names and leaves the rest. So
`"*"` comes first and the exceptions after it.

It paints nothing: `paint_by_recipe` and `drawing_layers` do.

Invariants: a field left at None says nothing, and the entry before it, or the plain way of
painting, stands; a recipe that names a pigment, a brush, a fill or a selector there is none of, or gives a
setting a number nothing can be painted by, is refused when it is made, not when it is painted.
"""

import dataclasses
import math
from collections.abc import Callable, Iterable, Mapping, Sequence

import numpy as np

from pyntpot.ink.brush import Brush, brush_from_id
from pyntpot.ink.line_redrawing import Looseness, breaks_line
from pyntpot.ink.naming import did_you_mean
from pyntpot.ink.pen import Pen
from pyntpot.ink.pigment_registry import pigment
from pyntpot.ink.selecting import Selector, selector_parts
from pyntpot.ink.shape_moving import Variation, refuse_warp
from pyntpot.ink.shape_redrawing import LineChange
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.tinting import TintKind

Grade = float | tuple[float, float]
"""One strength, or the strength a part starts from and the one it comes to across itself."""

LayFill = Callable[[np.ndarray, Mapping[str, np.ndarray], Sheet, int], Mapping[str, np.ndarray]]
"""A caller's own fill. It is given the part's cover, the strength of each of its pigments at each pixel,
the sheet and a seed, and returns the density it lays in each pigment. It has them all at once, so that
they may run into each other. The arrays and the sheet are a window of the plate, not all of it, and the
sheet's `damp` is the part's."""

LayStroke = Callable[[Sequence[np.ndarray], float, Sheet, int], np.ndarray]
"""A caller's own stroke. It is given a part's lines in render pixels, its width in full-size pixels,
the sheet and a seed, and returns the density it lays."""

#: The fills that are tints, each with its own name for `tint`.
TINTS: dict[str, TintKind] = {kind: kind for kind in ("crayon", "stipple", "ruled", "mezzotint")}
#: The tints that run one way over the whole of a part, and so cannot go by a field with a hole in it.
_ONE_WAY = ("crayon", "ruled")
#: The fills and the strokes that are known by name.
FILLS, STROKES = ("wash", "wet", "hatch", *TINTS, "none"), ("ink", "none")
#: The fields that are a number of 0 or more, and those that are over it, since they multiply a width.
_NEVER_UNDER_0 = ("body_varies", "pool", "grain", "damp", "wait", "length_px", "outline_px")
_OVER_0 = ("width", "open_width")
#: The most that parts may vary by: a part is then nothing or as strong as it can be, by a toss of a coin.
_MOST_VARIED = 10.0
#: The pens that are known by name, each made from a width.
PENS: dict[str, Callable[[float], Pen]] = {
    "pointed": Pen.pointed,
    "ruling": Pen.ruling,
    "pencil": Pen.pencil,
    "crayon": Pen.crayon,
}
_PAIR = 2


@dataclasses.dataclass(frozen=True, kw_only=True, eq=False)
class Handling:
    """How one kind of part is painted. What is left at None stays as an earlier entry has it.

    Lengths are in full-size pixels.

    Attributes:
        pigment: What the fill is laid in: a pigment's name or a `#rrggbb`, or several with the
            strength of each. Until it is set, the shape's own colour, or each colour of its gradient, as a
            thin wash: pink is a little rose, and white is bare paper. A shape with no colours of its
            own is filled only once this is set.
        fill: `"wash"`, with a crisp edge that dries darker; `"wet"`, a wash in one sheet of water
            with every other `"wet"` part of its thing, the innermost group it is in: each is dropped
            into those behind it, so that they mingle, and only the edge of them all is hard;
            `"hatch"`, pen strokes that stand closer where the tone is darker; a printer's
            tint, `"crayon"`, `"stipple"`, `"ruled"` or `"mezzotint"`, as `tint` makes it; or
            `"none"`, which lets what is behind show; or a function that lays the fill. For bare
            paper that hides what is behind, set `body` to 0.
        body: How strong the fill is, 0 to 1, or from one strength to another across the part.
        body_varies: How much stronger or weaker one part comes out than the next, each of its pigments by
            itself, as a share: a standard deviation, so that no two leaves are one green.
        pool: How much pigment gathers at a wash's edge, as a share of its strength there. A `"wet"`
            fill gathers and grains as the water leaves it, and goes by none of this, `grain` or `damp`.
        grain: How much a wash shows the paper's grain, as a share of its strength.
        damp: How wet the paper was under the wash, on the measure of `Sheet.damp`, which a recipe
            does not go by. At 0 its edge is crisp; at 1 it is soft wherever the sheet is wettest,
            and at 3 nearly everywhere.
        wait: How long a thing has been drying when a `"wet"` part is dropped into it, in drying times, as
            `WetWash.wait` has them, from when the first of its parts was laid. At 0.2 the part runs far
            into those behind it and loses its shape, at 0.9 it keeps its shape and has a soft edge, and
            from 1.2 they are dry.
        gap_px: How much dry paper is left between the fill and the fills in front of it. Under 0,
            the fill runs that far in under them, and the two are darker where they meet. Until it
            is set, it runs in by 1, so that not every edge shows a thread of white.
        line_gap_px: How far short of a part in front of it the stroke stops. Under 0, it runs that
            far in under it.
        toward_deg: The way a graded strength runs: 0 is to the right and 90 is down.
        spacing_px: How far apart hatching stands, where the tone is 1 and where it is palest.
            Until it is set, 3 and 9. The first of the two is the pitch of a stipple at its darkest
            and the spacing of rules.
        length_px: About how long a stroke of hatching is.
        angle_deg: The way hatching and rules run, clockwise from level: one angle, or an `(h, w)`
            array of them the size of the plate, as `np.degrees(rise_angle(field))` gives. Until it is
            set, `toward_deg`. Rules run one way over the whole of a part, and so does a crayon. Where
            an array is not finite hatching leaves the paper bare; those two refuse it.
        follow: A selector: hatching runs as the lines it picks do, the nearest line counting most,
            so that a wing's hatching goes with its veins. A part may follow its own outline.
        ink: What the stroke is laid in: a pigment's name or a `#rrggbb`. Until it is set, the
            stroke's own colour as a thin wash; a white line needs a pigment that covers.
        brush: What the stroke and any hatching are drawn with. By name, `"pointed"`, `"ruling"`,
            `"pencil"`, `"crayon"` or a brush id, it is made as wide as the stroke, and one pixel
            wide for hatching. A `Pen` or a `Brush` has a width of its own.
        width: How many times that width it is drawn at. A line that is not wanted is a `stroke` of
            `"none"`, not a width of 0, which is refused.
        open_width: How many times as wide again its open lines are drawn. Under 1, the veins within
            an outline are finer than the outline, which is a closed line.
        stroke: `"ink"`, `"none"`, or a function that lays the stroke.
        outline_px: How wide a line is drawn round a part that has no stroke of its own. 0 is none.
        leave_out: Whether the part is left out: not painted, and hiding nothing.
        loose_line: How loosely the stroke is redrawn, or a function that redraws its lines.
        loose_colour: How loosely the edge of the fill is redrawn.
        vary: How much one thing that the selector picks may differ from the next. `select` says
            what a thing is.
    """

    pigment: str | Mapping[str, Grade] | None = None
    fill: str | LayFill | None = None
    body: Grade | None = None
    body_varies: float | None = None
    pool: float | None = None
    grain: float | None = None
    damp: float | None = None
    wait: float | None = None
    gap_px: float | None = None
    line_gap_px: float | None = None
    toward_deg: float | None = None
    spacing_px: tuple[float, float] | None = None
    length_px: float | None = None
    angle_deg: float | np.ndarray | None = None
    follow: str | None = None
    ink: str | None = None
    brush: str | Brush | Pen | None = None
    width: float | None = None
    open_width: float | None = None
    stroke: str | LayStroke | None = None
    outline_px: float | None = None
    leave_out: bool | None = None
    loose_line: Looseness | LineChange | None = None
    loose_colour: Looseness | None = None
    vary: Variation | None = None

    def __post_init__(self) -> None:
        """Refuse a name that is not known and a number that means nothing."""
        _known("fill", self.fill, FILLS)
        _known("stroke", self.stroke, STROKES)
        mix = _mix(self.pigment)
        for name in (*mix, *_mix(self.ink)):
            pigment(name)
        if isinstance(self.brush, str) and self.brush not in PENS:
            brush_from_id(self.brush, 1.0)
        if self.follow is not None:
            selector_parts(self.follow)
        for name, value in (("body", self.body), *mix.items()):
            _strengths(name, value)
        self._check_numbers()
        if self.loose_colour is not None and breaks_line(self.loose_colour):
            raise ValueError("loose_colour takes no ends_px, pull_px or again: a fill has one edge")

    def _check_numbers(self) -> None:
        """Refuse a length, a share or an angle that nothing can be painted by."""
        for field in _NEVER_UNDER_0:
            _number(field, getattr(self, field), least=0)
        for field in ("gap_px", "line_gap_px"):
            _number(field, getattr(self, field), least=-math.inf)
        for field in _OVER_0:
            value = getattr(self, field)
            if value is not None and not 0 < value < math.inf:
                raise ValueError(f"{field} is a number over 0, got {value}")
        if self.body_varies is not None and self.body_varies > _MOST_VARIED:
            raise ValueError(f"body_varies is a number of 0 to 10, got {self.body_varies}")
        _angle("toward_deg", self.toward_deg)
        _angle("angle_deg", self.angle_deg)
        _one_way(self.fill, self.angle_deg)
        near, far = self.spacing_px or (1.0, 1.0)
        if not 0 < near <= far < math.inf:
            raise ValueError(f"spacing_px is (nearest, farthest), over 0, got {self.spacing_px}")


@dataclasses.dataclass(frozen=True, kw_only=True, eq=False)
class Recipe:
    """How a drawing is painted, part by part.

    Attributes:
        parts: A `Handling` for each selector, in the order they apply: a later one wins, field by
            field. A shape that none of them picks is painted plainly, much as `paint_drawing`
            paints it. A selector that is a function is asked about each shape once, before anything
            is warped or varied, and sees it at full size whatever the size of the proof; its answer
            serves for the varying and for the paint.
        warp_px: How far the whole drawing is moved about by one smooth field, as `warp` moves it.
        warp_cell_px: How wide a patch of it moves as one.
        share_edges: Whether shapes with the same points along a border keep it in common when
            they are redrawn, as `redraw` has it. Only shapes of one looseness do.
    """

    parts: Mapping[Selector, Handling] = dataclasses.field(default_factory=dict)
    warp_px: float = 0.0
    warp_cell_px: float = 300.0
    share_edges: bool = False

    def __post_init__(self) -> None:
        """Refuse a selector that is not one, and a warp that would fold the drawing."""
        for selector in self.parts:
            if isinstance(selector, str):
                selector_parts(selector)
        refuse_warp(self.warp_px, self.warp_cell_px, ("warp_px", "warp_cell_px"))


@dataclasses.dataclass(frozen=True, kw_only=True, eq=False)
class Settled:
    """How one shape is painted, once every entry that picks it has been read.

    Its fields are those of `Handling`, and what they start at is the plain way to paint. One that is
    still None is taken from the shape, or from another field, as `Handling` says.
    """

    pigment: str | Mapping[str, Grade] | None = None
    fill: str | LayFill = "wash"
    body: Grade = 0.85
    body_varies: float = 0.0
    pool: float = 0.4
    grain: float = 0.26
    damp: float = 0.0
    wait: float = 0.9
    gap_px: float = -1.0
    line_gap_px: float = 0.0
    toward_deg: float = 90.0
    spacing_px: tuple[float, float] | None = None
    length_px: float = 34.0
    angle_deg: float | np.ndarray | None = None
    follow: str | None = None
    ink: str | None = None
    brush: str | Brush | Pen = "pointed"
    width: float = 1.0
    open_width: float = 1.0
    stroke: str | LayStroke = "ink"
    outline_px: float = 0.0
    leave_out: bool = False
    loose_line: Looseness | LineChange | None = None
    loose_colour: Looseness | None = None
    vary: Variation | None = None


def settled(said: Iterable[Handling]) -> Settled:
    """What the entries that pick a shape come to: the plain way, changed by each in turn.

    Args:
        said: The entries, in the recipe's order.

    Returns:
        How the shape is painted.

    Raises:
        ValueError: When one entry gives a field of angles that the fill another gives cannot go by.
    """
    plain = Settled()
    for handling in said:
        fields = {one.name: getattr(handling, one.name) for one in dataclasses.fields(handling)}
        new = {name: value for name, value in fields.items() if value is not None}
        plain = dataclasses.replace(plain, **new)
    _one_way(plain.fill, plain.angle_deg)
    return plain


def _mix(pigments: str | Mapping[str, Grade] | None) -> dict[str, Grade]:
    """A pigment, or several, each with its strength."""
    if pigments is None:
        return {}
    return {pigments: 1.0} if isinstance(pigments, str) else dict(pigments)


def _known(field: str, value: object, names: tuple[str, ...]) -> None:
    """Refuse a name that is not one of these."""
    if isinstance(value, str) and value not in names:
        choices = ", ".join(repr(name) for name in names)
        raise ValueError(
            f"{field} is {choices} or a function, got {value!r}{did_you_mean(value, names)}"
        )


def _number(name: str, value: float | None, *, least: float) -> None:
    """Refuse a number that is not finite, or is under the least there can be."""
    if value is not None and not (math.isfinite(value) and value >= least):
        kind = "a finite length" if least < 0 else f"a number of {least} or more"
        raise ValueError(f"{name} is {kind}, got {value}")


def _angle(name: str, value: float | np.ndarray | None) -> None:
    """Refuse an angle that is not finite, or an array of them that is not a plate's."""
    if isinstance(value, np.ndarray):
        # One that is not finite is a place with no stroke, as `hatch` has it.
        if value.ndim != _PAIR:
            raise ValueError(f"{name} is one angle or (h, w) of them, got {value.shape}")
    elif value is not None and not math.isfinite(value):
        raise ValueError(f"{name} is a finite angle, got {value}")


def _one_way(fill: str | LayFill | None, angle: float | np.ndarray | None) -> None:
    """Refuse a field of angles with a hole in it for a tint that takes one way from all of it."""
    if fill in _ONE_WAY and isinstance(angle, np.ndarray) and not np.isfinite(angle).all():
        raise ValueError(f"angle_deg is not finite everywhere, and a {fill!r} fill runs one way")


def _strengths(name: str, value: Grade | None) -> None:
    """Refuse a strength outside 0 to 1, or a grade that is not two of them."""
    if value is None:
        return
    ends = value if isinstance(value, tuple) else (value, value)
    if len(ends) != _PAIR or not all(0 <= end <= 1 for end in ends):
        raise ValueError(f"{name} is a strength of 0 to 1, or a pair of them, got {value}")
