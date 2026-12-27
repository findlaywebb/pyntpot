"""How letters are put on paper: engraved, penned, pencilled or crayoned.

Key type: `InkingStyle`, what the hand and the ink do. Key values: `ENGRAVED`, a plate's crisp black
letters; `PENNED`, brown ink from a pen that runs down and is dipped again; `PENCILLED`, graphite on
the paper's tooth; `CRAYONED`, a heavy title in a lithographer's crayon. Make another from one of them with `dataclasses.replace`.

It says nothing of the face, the size or the place, which are a `Setting`'s, and it paints
nothing: `inscribe` does.

Invariants: a style is frozen; its lengths are full-size pixels, which `inscribe` multiplies by the
sheet's `scale`; every other number is a share.
"""

import math
from dataclasses import dataclass, fields

from pyntpot.ink.colour import Colour, normalise_colours


@dataclass(frozen=True, kw_only=True)
class InkingStyle:
    """What the hand and the ink do to a line of letters. The defaults are an engraver's.

    Attributes:
        ink: The colour a setting whose `ink` is `"label"` is laid in.
        strength: How much of the paper the ink hides where it lies thickest, 0 to 1.
        wander: How far the hand strays from the face's own letters: 0 not at all, 1 as quick handwriting.
        weight: How much is put on each side of every stroke, as a share of the type size: 0.02 makes a
            bold of a plain face, and 0.05 fills its counters. The letters are set no further apart, so
            give the setting some `tracking`.
        spread_px: How far ink gains past the edge of a large letter. Small type gains more.
        soft_px: The blur of that edge.
        rough_px: How far the edge strays in and out along a stroke.
        swell: How far a broad stroke is wider here and narrower there, as a share of the type size.
        breaks: How readily the hairlines of large letters give out for a moment, 0 to 1. Each side of
            the gap ends in a point.
        mottle: How uneven the ink is along a line, 0 to 1.
        starve: How far the ink of a large letter fails in places, along a stem and at its edges, 0 to 1.
        dip_em: How far a pen writes on one dip, in type sizes. It is dipped at the start of a word.
        fade: The share of the ink that has gone by the end of a dip, 0 to 1.
        rim: How much darker the edge of a broad stroke dries, 0 to 1.
        hairline_fade: How much paler a thin stroke is than a broad one, 0 to 1.
        grain: How far the paper's tooth gates what is laid, 0 to 1, as it does a pencil's. Over 0 a
            stroke is also darker along one edge.
        upstroke_lift: How much lighter an upstroke is than a downstroke, 0 to 1.

    Raises:
        ValueError: When a number is not finite or is under 0, a share is over 1, or `dip_em` or
            `soft_px` is 0.
    """

    ink: Colour = Colour("#2b211a")
    strength: float = 0.95
    wander: float = 0.22
    weight: float = 0.0
    spread_px: float = 0.21
    soft_px: float = 0.5
    rough_px: float = 0.28
    swell: float = 0.004
    breaks: float = 0.25
    mottle: float = 0.16
    starve: float = 0.24
    dip_em: float = 16.0
    fade: float = 0.0
    rim: float = 0.0
    hairline_fade: float = 0.0
    grain: float = 0.0
    upstroke_lift: float = 0.0

    def __post_init__(self) -> None:
        """Normalise the ink to `Colour`, and refuse a number that means nothing."""
        normalise_colours(self, "ink")
        for item in fields(self):
            if item.name == "ink":
                continue
            value = getattr(self, item.name)
            most = 1.0 if item.name in _SHARES else math.inf
            if not (0 <= value <= most and value < math.inf):
                raise ValueError(f"{item.name} is from 0 to {most:g}, got {value}")
        if not (self.dip_em and self.soft_px):
            raise ValueError("dip_em and soft_px are over 0")


#: The fields that are a share of one.
_SHARES = frozenset(
    {
        "strength",
        "weight",
        "breaks",
        "mottle",
        "starve",
        "fade",
        "rim",
        "hairline_fade",
        "grain",
        "upstroke_lift",
    }
)

ENGRAVED = InkingStyle()
"""A plate's letters: crisp, black, nearly alike."""

PENNED = InkingStyle(
    ink=Colour("#4a2f1a"),
    strength=0.88,
    wander=1.0,
    spread_px=0.3,
    soft_px=0.6,
    rough_px=0.25,
    breaks=0.15,
    mottle=0.14,
    starve=0.0,
    fade=0.42,
    rim=0.35,
    hairline_fade=0.35,
)
"""A quick hand in brown ink that runs down and is dipped again."""

PENCILLED = InkingStyle(
    ink=Colour("#46464a"),
    strength=0.92,
    wander=1.0,
    spread_px=0.28,
    soft_px=0.6,
    rough_px=0.2,
    breaks=0.0,
    mottle=0.10,
    starve=0.0,
    grain=0.8,
    upstroke_lift=0.42,
)
"""A quick hand in pencil."""

CRAYONED = InkingStyle(
    ink=Colour("#2a2624"),
    wander=0.6,
    weight=0.022,
    spread_px=0.3,
    soft_px=0.9,
    rough_px=1.0,
    swell=0.008,
    breaks=0.0,
    mottle=0.18,
    starve=0.0,
    grain=0.95,
)
"""A title in lithographic crayon: heavy, and speckled with the paper all through."""
