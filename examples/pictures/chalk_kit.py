"""What the pictures in chalk, pastel and gouache on toned paper share.

`toned_page` is a sheet of one of `PAPERS` to work on, at any scale. `body` is a density in a colour that covers,
`gouache` a touch of it laid with a brush: an uneven film with a lip at its edge, the paper's hairs through it.
`dab` is the outline of one such touch, never round. `CHALKED` letters in pale chalk.

It is a helper, not a picture: a picture copied elsewhere needs it beside it. It knows nothing of the sky.
"""

from collections.abc import Sequence

import numpy as np
from painting_kit import Page

from pyntpot.ink import (
    PAPERS,
    Canvas,
    PaperStyle,
    PigmentLayer,
    Sheet,
    blurred,
    edge_distance,
    paper_plate,
    pigment,
    rgb,
)
from pyntpot.letters import InkingStyle

#: A line of writing in a pale pencil: grained by the paper, lighter going up than coming down.
CHALKED = InkingStyle(
    ink=pigment("lead_white").colour,
    strength=0.72,
    wander=0.7,
    grain=0.55,
    upstroke_lift=0.35,
    mottle=0.2,
    soft_px=0.6,
)
#: How much of what is under it a body colour hides when its name in the box does not say.
_COVERS = 0.86
#: How wide a touch of gouache's lip is, in pixels, and how much thicker it lies there.
_LIP_PX, _LIP = 3.5, 0.3


def toned_page(
    size: tuple[int, int],
    paper: str | PaperStyle,
    *,
    seed: int,
    scale: float = 1.0,
    damp: float = 1.0,
) -> Page:
    """A sheet of a toned paper, `size` pixels at full size, brought to a scale; a wash is crisper on it the less damp."""
    w, h = (round(side * scale) for side in size)
    sheet = Sheet(w=w, h=h, gran_px=4.0, seed=seed, fibre=0.3, scale=scale, damp=damp)
    style = PAPERS[paper] if isinstance(paper, str) else paper
    return Page(sheet, style, paper_plate(sheet, Canvas.pixels(w=w, h=h), style))


def body(density: np.ndarray, colour: str) -> PigmentLayer:
    """A density as a layer that hides the paper, in a pigment's name or a mixed colour's hex."""
    paint = pigment(colour)
    covers = _COVERS if paint.transparency is None else paint.transparency
    return np.clip(density, 0, 1).astype(np.float32), rgb(paint.colour), covers


def gouache(cover: np.ndarray, sheet: Sheet, *, thick: float = 0.8, seed: int = 0) -> np.ndarray:
    """A shape filled with body colour from a brush: thin and thick in it, with a lip where it stops."""
    rng = np.random.default_rng([sheet.seed, seed])
    film = sheet.noise(26.0, 3, rng) - 0.5
    lip = np.zeros_like(cover)
    if cover.max(initial=0) > 0.5 > cover.min(initial=1):  # noqa: PLR2004 (the edge of a mask)
        inside = edge_distance(cover) / sheet.scale
        lip = np.exp(-(((inside - _LIP_PX) / _LIP_PX) ** 2))
    drag = 0.35 * (sheet.paper - blurred(sheet.paper, max(6 * sheet.scale, 1)))
    return np.clip(cover * thick * (1 + 0.9 * film + _LIP * lip + drag), 0, 1).astype(np.float32)


def dab(at: Sequence[float] | np.ndarray, breadth: float, rng: np.random.Generator) -> np.ndarray:
    """The outline of one touch of a brush's point, about `breadth` across: near round, and never round."""
    turn = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    lean, long = rng.uniform(0, np.pi), rng.uniform(1.0, 1.22)
    wide = (
        0.5
        * breadth
        * (
            1
            + sum(rng.normal(0, 0.07 / n) * np.cos(n * turn + rng.uniform(0, 6)) for n in (2, 3, 5))
        )
    )
    x, y = wide * np.cos(turn) * long, wide * np.sin(turn) / long
    return np.column_stack(
        [
            at[0] + x * np.cos(lean) - y * np.sin(lean),
            at[1] + x * np.sin(lean) + y * np.cos(lean),
        ]
    )
