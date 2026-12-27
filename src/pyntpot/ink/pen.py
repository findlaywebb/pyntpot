"""The pen: a point that lays a line of ink or graphite, as against a brush's bristles.

Key type: `Pen`, one pointed nib, ruling pen, pencil or crayon. `ink_lines` draws with it. Its
lengths are at full size: `ink_lines` multiplies them by the sheet's `scale`.

It draws nothing and has no colour. It knows nothing of the hand that holds it: a line that
strays is another line, given to `ink_lines` as such.

Invariants: a pen is frozen, and one that says nothing sensible is refused when it is made.
"""

import math
from dataclasses import dataclass, fields
from typing import Self

#: The fields that are a share, from 0 to 1.
_SHARES = ("swell", "vary", "lift_to", "speed", "ink", "drain", "skip")
#: A pointed pen's taper, in its own widths, and the least it is.
_TAPER_WIDTHS, _LEAST_TAPER_PX = 7.0, 8.4


@dataclass(frozen=True, kw_only=True)
class Pen:
    """One pen, its lengths in pixels of a sheet at full size.

    `Pen.pointed`, `Pen.ruling`, `Pen.pencil` and `Pen.crayon` make the usual ones from a width;
    change a field of one with `dataclasses.replace`. The defaults are a plain round point.

    Attributes:
        width_px: The line's width, before anything below changes it.
        swell: The share of its width a line gains when it is pulled, and loses when it is pushed.
        pull_deg: The way the pen is pulled, in degrees from the page's horizontal with y down.
        vary: How far the width strays, slowly, as a share.
        blob: The share of its width a line gains where the pen is set down.
        lift_px: How long the line takes to thin where the pen lifts, at most 0.45 of the stroke.
        lift_to: The share of its width left at the very end.
        speed: The share of its width a line loses in mid-stroke, where the hand runs.
        ink: The density of a full pen's line, 0 to 1.
        dip_px: How far the pen draws before it is dipped again. It is dipped between strokes, and
            starts the next one full. 0 is a pen that is always full.
        drain: The share of its density a line has lost when the pen is dry, and half that of its
            width.
        skip: How readily the pen leaves gaps on the paper's low places.
        ragged_px: How far the paper's tooth pushes the edge of a line of ink.
        dry: A pencil or a crayon: it marks the paper's high places, and a second pass is darker.

    Raises:
        ValueError: When a field is not finite or is under 0, when a share is over 1, or when the
            width is 0.
    """

    width_px: float
    swell: float = 0.0
    pull_deg: float = 65.0
    vary: float = 0.0
    blob: float = 0.0
    lift_px: float = 0.0
    lift_to: float = 1.0
    speed: float = 0.0
    ink: float = 1.0
    dip_px: float = 0.0
    drain: float = 0.0
    skip: float = 0.0
    ragged_px: float = 0.0
    dry: bool = False

    def __post_init__(self) -> None:
        """Refuse a pen that says nothing sensible."""
        for name in (field.name for field in fields(self)):
            value = getattr(self, name)
            if not math.isfinite(value) or (value < 0 and name != "pull_deg"):
                raise ValueError(f"{name} is {value}, and has to be finite and 0 or more")
            if name in _SHARES and value > 1:
                raise ValueError(f"{name} is {value}, and is a share from 0 to 1")
        if self.width_px == 0:
            raise ValueError("width_px has to be over 0")

    @classmethod
    def pointed(cls, width_px: float) -> Self:
        """A flexible steel nib: it swells on the pull, starts with a blob and lifts to a point."""
        return cls(
            width_px=width_px,
            swell=0.45,
            vary=0.14,
            blob=0.35,
            lift_px=max(_TAPER_WIDTHS * width_px, _LEAST_TAPER_PX),
            lift_to=0.25,
            speed=0.18,
            ink=0.92,
            dip_px=1500.0,
            drain=0.25,
            skip=0.25,
            ragged_px=0.35,
        )

    @classmethod
    def ruling(cls, width_px: float) -> Self:
        """A ruling pen, two blades set apart: one width all along, heavy at its start."""
        return cls(
            width_px=width_px,
            vary=0.09,
            blob=0.45,
            lift_px=4.0,
            lift_to=0.7,
            speed=0.06,
            ink=0.92,
            dip_px=1500.0,
            drain=0.25,
            skip=0.3,
            ragged_px=0.35,
        )

    @classmethod
    def pencil(cls, width_px: float) -> Self:
        """A pencil: grey, grained by the paper, darker where it goes over itself."""
        return cls(
            width_px=width_px,
            swell=0.1,
            vary=0.18,
            blob=0.05,
            lift_px=20.0,
            lift_to=0.5,
            speed=0.1,
            ink=0.62,
            dry=True,
        )

    @classmethod
    def crayon(cls, width_px: float) -> Self:
        """A lithographer's or a wax crayon: broad and dark, broken by the paper's tooth."""
        return cls(
            width_px=width_px,
            vary=0.12,
            blob=0.05,
            lift_px=10.0,
            lift_to=0.6,
            speed=0.05,
            ink=0.85,
            dry=True,
        )
