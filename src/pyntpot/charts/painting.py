"""A chart and how it is painted: every part's colour, then every part's ink, then the words.

Key types: `Chart`, what a chart is made of; `ChartLayers`, what it comes to before it is composited. Key functions:
`paint_chart`, the picture; `chart_layers`, its layers, for ink or colour of a caller's own.

It knows no data: the parts do. It writes no file: `save_image` does.

Invariants: colour lies under ink and ink under words, whatever the order of the parts; within each, the parts' order
holds. Hairlines stop at bars and round words. A proof at a `scale` has every line and word where the picture has it. What
lies wholly off the page is named in the log, and a shape or a line with a missing point is refused.
"""

import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.charts.colour_laying import lay_colour, lay_stripe
from pyntpot.charts.drawn import ChartPart, Coloured, Drawn, Inked
from pyntpot.charts.giving_way import given_way
from pyntpot.charts.manner import Manner
from pyntpot.charts.off_the_page import told_of_what_is_off
from pyntpot.charts.page_words import credit_rows, note_rows, set_over
from pyntpot.charts.plate_mark import marked
from pyntpot.charts.ready_manners import COPPER_ENGRAVING
from pyntpot.charts.ruled_letters import ruled_words
from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    Pen,
    PigmentLayer,
    Sheet,
    composite,
    dashes,
    engraved_border,
    ink_lines,
    paper_plate,
    redraw_line,
    rgb,
    ruled,
)
from pyntpot.letters import Setting, lettering_density

#: A figure's size as a share of the picture's width, when the manner names none, and the least it is.
_FIGURE_SHARE, _LEAST_TYPE_PX = 1 / 106, 17.0
#: A crayon's grain as a share of the figures' size, and the finest there is, in full-size pixels.
_GRAIN_SHARE, _LEAST_GRAIN_PX = 1 / 14, 1.3
#: The size from which a word is lettered broad where the capitals are ruled, in figures' sizes.
_HEAVY_FROM = 1.7
#: How far a ruled line runs over its end, about, in full-size pixels.
_OVER_PX = 1.5


@dataclass(frozen=True, eq=False)
class Chart:
    """What a chart is made of.

    Attributes:
        size: The picture's width and height, in full-size pixels.
        parts: What it shows: a grid, bars, a note. Colour goes under ink and ink under words whatever their order.
        title: Its title, a row a line: the rows of a `Title`, placed for you in the middle of the space over
            everything else, and smaller where that is small. Put a `Title` among the parts for one that stands
            elsewhere.
        note: What is written in the space under everything else, wrapped to the picture.
        credit: Whose the figures are, small at the foot of the page, as an open licence asks. The note stands over it.
        manner: How it is made.
    """

    size: tuple[int, int]
    parts: Sequence[ChartPart]
    title: str = ""
    note: str = ""
    credit: str = ""
    manner: Manner = COPPER_ENGRAVING

    def drawn(self) -> tuple[Drawn, ...]:
        """What every part wants drawn, the title and the note last, in full-size pixels.

        A part with no colour of its own takes the first of the manner's pots that no part before it took, and a key to
        a part those that its part did.
        """
        manner = fitted(self.manner, self.size)
        out = _in_turn(self.parts, manner)
        if self.title:
            out.append(Drawn(words=set_over(self.title, out, self.size, manner)))
        credit = credit_rows(self.credit, self.size, manner) if self.credit else ()
        if self.note:
            out.append(Drawn(words=note_rows(self.note, out, self.size, manner, credit)))
        if credit:
            out.append(Drawn(words=credit))
        for part in out:
            told_of_what_is_off(part, self.size)
        return tuple(out)


def _in_turn(parts: Sequence[ChartPart], manner: Manner) -> list[Drawn]:
    """What each part wants drawn, in the parts' order, each from the pots that are left to it."""
    places = {id(part): n for n, part in enumerate(parts)}
    keyed = [places.get(id(getattr(part, "pots_of", None))) for part in parts]
    # A key that stands before its part is drawn once its part has been.
    after = [n if of is None else max(n, of) for n, of in enumerate(keyed)]
    out, handed, pots = [Drawn()] * len(parts), [manner.pots] * len(parts), manner.pots
    for n in sorted(range(len(parts)), key=lambda n: (after[n], n < after[n])):
        of = keyed[n]
        handed[n] = pots if of is None else handed[of]
        out[n] = parts[n].drawn(dataclasses.replace(manner, pots=handed[n]))
        used = {each.colour for each in (*out[n].colours, *out[n].stripes)}
        pots = tuple(sorted(pots, key=used.__contains__))
    return out


@dataclass(eq=False)
class ChartLayers:
    """A chart as layers, to add to before they are put together.

    Attributes:
        sheet: The paper's noise fields; its `scale` is the proof's.
        style: The paper's style.
        paper: The bare paper, `(h, w, 3)`.
        colour: The colours, glazed over the paper from the first, each as `composite` takes one.
        ink: The inks, a density and a colour each, which cover what is under them.
        words: The letters, in the same way, over everything.
    """

    sheet: Sheet
    style: PaperStyle
    paper: np.ndarray
    colour: list[PigmentLayer]
    ink: list[tuple[np.ndarray, np.ndarray]]
    words: list[tuple[np.ndarray, np.ndarray]]

    def composited(self) -> np.ndarray:
        """The picture, `(h, w, 3)` in 0 to 1: the colours glazed, then the ink and the letters over them."""
        image = composite(self.colour, self.paper, self.style)
        for density, colour in self.ink + self.words:
            image += (colour - image) * density[..., None]
        return np.clip(image, 0, 1)


def paint_chart(chart: Chart, *, scale: float = 1.0, seed: int = 0) -> np.ndarray:
    """Paint a chart.

    Args:
        chart: What to paint.
        scale: How large, 1 for the picture itself; 0.25 is a proof a quarter as wide, in about a sixteenth of the
            time, with every line where the picture has it.
        seed: Which hand, of all that could have drawn it.

    Returns:
        The picture, `(h, w, 3)` float in 0 to 1, for `save_image`.

    Raises:
        ValueError: When the scale is not over 0, a face cannot write a character, or a shape or a line has a missing
            point.
    """
    return chart_layers(chart, scale=scale, seed=seed).composited()


def chart_layers(chart: Chart, *, scale: float = 1.0, seed: int = 0) -> ChartLayers:
    """A chart as its layers: what `paint_chart` paints, before it is put together.

    Add a layer to `colour`, `ink` or `words`, each a density the size of the sheet and a colour, then call `composited`.

    Args:
        chart: What to paint.
        scale: How large, as `paint_chart` takes it.
        seed: Which hand.
    """
    w, h = chart.size
    manner = fitted(chart.manner, chart.size)
    sheet = Sheet(
        w=round(w * scale),
        h=round(h * scale),
        gran_px=3.0,
        seed=seed,
        fibre=0.3,
        scale=scale,
        damp=manner.damp,
    )
    paper = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), manner.paper)
    if manner.plate_mark:
        paper = marked(paper, sheet, seed=seed)
    drawn = chart.drawn()
    return ChartLayers(
        sheet=sheet,
        style=manner.paper,
        paper=paper,
        colour=_colours(drawn, sheet, manner, seed),
        ink=_inks(chart, drawn, sheet, manner, seed),
        words=_letters(drawn, sheet, manner, seed),
    )


def fitted(manner: Manner, size: tuple[int, int]) -> Manner:
    """A manner with a type size and a crayon's grain for a picture, where it names none."""
    type_px = manner.type_px or max(_FIGURE_SHARE * size[0], _LEAST_TYPE_PX)
    how = manner.colouring
    grain_px = how.grain_px or max(_GRAIN_SHARE * type_px, _LEAST_GRAIN_PX)
    return dataclasses.replace(
        manner, type_px=type_px, colouring=dataclasses.replace(how, grain_px=grain_px)
    )


def _colours(drawn: Sequence[Drawn], sheet: Sheet, manner: Manner, seed: int) -> list[PigmentLayer]:
    """Every shape's colour, then every stripe's, none on another where either is solid.

    The place of each is kept from those that lie under it: the stripes' first, then the solid shapes', the last
    of them on top, and then the rest, which may lie on one another as thin colour does. Shapes of one colour that
    follow one another share their layers.
    """
    taken = np.zeros((sheet.h, sheet.w), np.float32)
    shapes = [each for part in drawn for each in part.colours]
    stripes = [each for part in drawn for each in part.stripes]
    over: dict[int, list[PigmentLayer]] = {}
    for n in reversed(range(len(stripes))):
        how, own = manner.colouring, seed + 1009 + 31 * n
        over[n] = lay_stripe(stripes[n], sheet, how, taken=taken, seed=own)
    under: dict[int, list[PigmentLayer]] = {}
    order = sorted(range(len(shapes)), key=lambda n: (not shapes[n].solid, -n))
    for n in order:
        how, own = manner.colouring, seed + 31 * n
        shared = n + 1 in under and _alike(shapes[n + 1], shapes[n])
        onto = under.pop(n + 1) if shared else ()
        under[n] = lay_colour(shapes[n], sheet, how, onto, taken=taken, seed=own)
    return [layer for group in (under, over) for n in sorted(group) for layer in group[n]]


def _alike(one: Coloured, other: Coloured) -> bool:
    """Whether two sets of shapes can be laid as one layer: the same pot, and both solid or neither."""
    return (one.colour, one.solid) == (other.colour, other.solid)


def _inks(
    chart: Chart, drawn: Sequence[Drawn], sheet: Sheet, manner: Manner, seed: int
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Every line, one layer for each colour of ink."""
    solid = [ring for part in drawn for each in part.colours if each.solid for ring in each.shapes]
    solid += [ring for part in drawn for ring in part.clear]
    words = [word for part in drawn for word in part.words]
    free: dict[Colour, np.ndarray] = {}
    lines = [each for part in drawn for each in part.lines]
    for n, each in enumerate(lines):
        _refuse_gaps(each)
        if each.gives_way:
            each = given_way(each, solid, words, chart.size)  # noqa: PLW2901 - the same, shortened
        colour = Colour(each.colour) if each.colour else manner.black
        _add(free, colour, _inked(each, sheet, manner, seed + n))
    for n, box in enumerate(box for part in drawn for box in part.borders):
        left, top, right, bottom = (side * sheet.scale for side in box)
        border = engraved_border((left, top, right, bottom), sheet, seed=seed + n)
        _add(free, manner.black, 0.96 * border)
    return [(density, rgb(colour)) for colour, density in free.items()]


def _refuse_gaps(part: Inked) -> None:
    """Refuse a line with a missing point: a ruler would leave all of it out."""
    for n, line in enumerate(part.lines):
        if not np.isfinite(np.asarray(line, np.float64)).all():
            raise ValueError(
                f"line {n} of some that are inked together has a missing point: split it there, or leave the point out"
            )


def _add(laid: dict[Colour, np.ndarray], colour: Colour, density: np.ndarray) -> None:
    """Lay a density over what is there of its colour."""
    under = laid.get(colour)
    laid[colour] = density if under is None else 1 - (1 - under) * (1 - density)


def _inked(part: Inked, sheet: Sheet, manner: Manner, seed: int) -> np.ndarray:
    """Some lines as a density, drawn by the hand they ask for."""
    pen = part.pen if isinstance(part.pen, Pen) else getattr(manner.pens, part.pen)
    lines = [np.asarray(line, np.float64) for line in part.lines]
    match part.hand:
        case "ruled":
            strokes = ruled(lines, over_px=_OVER_PX, slack_px=manner.slack_px, seed=seed)
        case "free":
            strokes = [s for line in lines for s in redraw_line(line, manner.hand, seed=seed)]
        case "exact":
            strokes = lines
    if part.dash_px:
        strokes = dashes(strokes, pattern_px=part.dash_px, seed=seed)
    if not strokes:
        return np.zeros((sheet.h, sheet.w), np.float32)
    placed = [stroke * sheet.scale for stroke in strokes]
    return ink_lines(placed, pen, sheet, seed=seed, widths=part.widths)


def _letters(
    drawn: Sequence[Drawn], sheet: Sheet, manner: Manner, seed: int
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Every word, one layer for each colour of ink."""
    words = [_told(word, manner) for part in drawn for word in part.words]
    laid: list[tuple[np.ndarray, np.ndarray]] = []
    if manner.ruled_capitals:
        heavy = manner.type_size(_HEAVY_FROM)
        laid, words = ruled_words(words, sheet, heavy_from=heavy, seed=seed)
    by_colour: dict[str, list[Setting]] = {}
    for word in words:
        by_colour.setdefault(word.ink, []).append(_placed(word, sheet.scale))
    return laid + [
        (lettering_density(group, sheet, manner.inking, seed=seed), rgb(Colour(ink)))
        for ink, group in by_colour.items()
    ]


def _told(word: Setting, manner: Manner) -> Setting:
    """A setting with its colour and its face, and with a printer's apostrophe and dash."""
    return dataclasses.replace(
        word,
        text=_printed(word.text),
        lines=tuple(_printed(row) for row in word.lines),
        face=word.face or manner.faces.words,
        ink=str(manner.black) if word.ink == "label" else word.ink,
    )


def _placed(word: Setting, scale: float) -> Setting:
    """A setting in full-size pixels as render pixels."""
    return dataclasses.replace(
        word,
        size=word.size * scale,
        anchor=None if word.anchor is None else (word.anchor[0] * scale, word.anchor[1] * scale),
        path=None if word.path is None else np.asarray(word.path) * scale,
    )


def _printed(text: str) -> str:
    """A text as a printer sets it: a curled apostrophe, and a long dash for two hyphens."""
    return text.replace("'", "\u2019").replace("--", "\u2014")
