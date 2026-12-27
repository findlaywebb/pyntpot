"""The manners ready made: how four kinds of plate were made.

Key values: `COPPER_ENGRAVING`, William Playfair's, cut in copper and coloured by hand; `LITHOGRAPH`, Charles Joseph
Minard's and Florence Nightingale's, drawn on stone and printed in tints; `DRAWING_BOARD`, W. E. B. Du Bois's and his
students', brushed in body colour and lettered with a pen and a set square.

They are settings and nothing else; `dataclasses.replace` changes one.
"""

from dataclasses import replace

from pyntpot.charts.manner import Colouring, Faces, Manner, Pens
from pyntpot.ink import Colour, Looseness, PaperStyle, Pen
from pyntpot.letters import ENGRAVED


def _paper(tint: str, aged: float) -> PaperStyle:
    """An old sheet of one colour: browned in patches and at its edges, and not spotted."""
    return PaperStyle(
        paper_hex=Colour(tint),
        paper_tooth=0.05,
        paper_worn=0.12,
        paper_vignette=aged,
        paper_foxing=0.0,
        paper_edge="aged",
        paper_pulp=0.06,
    )


#: A burin: a clean line that swells where it is pushed deep, and comes out of the copper to a point.
_BURIN = Pen(
    width_px=2.0,
    vary=0.28,
    lift_px=8.0,
    lift_to=0.7,
    ink=0.94,
    skip=0.05,
    ragged_px=0.3,
)

COPPER_ENGRAVING = Manner(
    paper=_paper("#f1e7d0", 0.17),
    black=Colour("#29201a"),
    pots=("#b3243c", "#e0a838", "#4f86a0", "#6f9d6b", "#c9566a", "#8a6aa0"),
    pens=Pens(
        hair=replace(_BURIN, width_px=1.4, ink=0.70, lift_px=24, lift_to=0.45),
        fine=replace(_BURIN, width_px=1.6),
        outline=_BURIN,
        heavy=replace(_BURIN, width_px=3.0),
    ),
    colouring=Colouring(kind="wash", body=0.24, miss_px=5.0),
    shading_px=3.9,
    plate_mark=True,
)
"""A copper plate of about 1800, coloured by hand: bars shaded with ruled lines, four pots of thin colour, and the
dent of the plate in the paper."""

LITHOGRAPH = Manner(
    paper=_paper("#f1e9da", 0.20),
    black=Colour("#231c18"),
    pots=("#cf8a70", "#7ba3b4", "#6d625c", "#c9a75a", "#8fa07a", "#a86459"),
    pens=Pens(
        hair=replace(Pen.ruling(1.5), skip=0.12, dip_px=0.0),
        fine=replace(Pen.ruling(1.8), dip_px=0.0),
        outline=replace(Pen.ruling(2.6), vary=0.2, dip_px=0.0),
        heavy=replace(Pen.ruling(3.8), dip_px=0.0),
    ),
    colouring=Colouring(kind="crayon", body=0.60, miss_px=3.0),
    faces=Faces(between="engraver-italic"),
    inking=ENGRAVED,
    hand=Looseness(sway_px=0.35, sway_cell_px=70),
    slack_px=0.5,
)
"""A chalk lithograph of about 1860: flat tints with the grain of the stone in them, laid a little off their lines."""

_RULING = replace(Pen.ruling(1.7), skip=0.08, dip_px=0.0)

DRAWING_BOARD = Manner(
    paper=_paper("#e4dbcb", 0.12),
    black=Colour("#2b2624"),
    pots=("#b0182f", "#f0c318", "#596aa1", "#2b5946", "#dc9599", "#a58d72", "#d6d0c0"),
    pens=Pens(
        hair=replace(Pen.pencil(1.2), ink=0.5),
        fine=_RULING,
        outline=replace(_RULING, width_px=1.9),
        heavy=replace(_RULING, width_px=3.0),
    ),
    colouring=Colouring(kind="gouache", body=0.89, miss_px=2.4),
    faces=Faces(title="print-hand", between="print-hand", words="print-hand", figures="print-hand"),
    hand=Looseness(sway_px=0.5, sway_cell_px=160, tremor_px=0.15, ends_px=2, corner_px=1),
    slack_px=0.8,
    ruled_capitals=True,
)
"""A drawing board of 1900: opaque colour in streaks that follow each shape, a thin whole line round it, square-cornered
capitals, and the pencil lines it was all set out on."""
