"""How a chart's colour goes on the paper: by a colourist's brush, from a stone, or as gouache.

Key functions: `lay_colour`, some shapes as pigment layers; `lay_stripe`, some lines followed with a brush.

Each works over a window of the sheet round its own shapes, so a small shape costs little. It orders nothing: the
painter does.

Invariants: what a colour misses its outline by is at most the manner's `miss_px`; each layer is the size of the
sheet.
"""

from collections.abc import Sequence
from functools import partial

import numpy as np

from pyntpot.charts.brushing import brushed
from pyntpot.charts.drawn import Coloured, Striped
from pyntpot.charts.manner import Colouring
from pyntpot.charts.unevenness import Window, slow_noise, wander
from pyntpot.ink import (
    PigmentLayer,
    Sheet,
    WashOptions,
    blurred,
    filled,
    misfit,
    pigment,
    ramp,
    rgb,
    tint,
    wash,
)
from pyntpot.ink.keyed import keyed_rng

#: How a thin wash dries on a print: a crisp edge, darker there, and the paper's tooth showing through it.
_TINTED = WashOptions(wobble=2.0, dry=1.4, rim_px=4.5, gran=0.30, uneven=0.30, tooth=0.40)
#: The same from a small brush, for a stripe.
_LINED = WashOptions(wobble=1.2, dry=1.1, rim_px=2.4, gran=0.30, uneven=0.40, tooth=0.46)
#: The room left round what is laid in a window, in full-size pixels.
_ROOM_PX = 34.0
#: How far apart the points of a stripe's edge are, in full-size pixels.
_STEP_PX = 3.0
#: How strong a stripe is beside the manner's fills, and the most it can be.
_STRIPE_BODY, _MOST = 2.6, 0.92
#: How clear each kind of colour is: thin wash, printed tint and grain, gouache.
_CLEAR, _TINT_CLEAR, _GRAIN_CLEAR, _COVERS = 0.14, 0.5, 0.35, 0.95
#: Body colour is its own colour this many times over where it is thin and where it is thick, which is deeper and not
#: greyer, and as a whole is the colour it was asked for; how much of the second lies where the brush was neither full nor
#: empty, how much more for each part it is thicker, and how much more where it was full.
_THINNER, _THICKER = 0.60, 1.25
_EVEN, _STREAK, _FULL = 0.20, 0.85, 0.28
#: How many members a layer has that says how clear it is.
_WITH_CLEARNESS = 3
_WHITE, _DEEP = np.ones(3, np.float32), np.array([0.13, 0.11, 0.10], np.float32)


def lay_colour(
    part: Coloured,
    sheet: Sheet,
    how: Colouring,
    onto: Sequence[PigmentLayer] = (),
    *,
    taken: np.ndarray,
    seed: int,
) -> list[PigmentLayer]:
    """Shapes filled with a colour, as the layers to composite, the first undermost.

    Args:
        part: The shapes and their colour.
        sheet: The paper.
        how: How the colour goes on.
        onto: The layers of shapes of the same colour laid just before, which these are added to in place: fifty
            wedges are then as many layers as one.
        taken: Where colour is already spoken for, `(h, w)` in 0 to 1. Nothing is laid there, as a colourist
            leaves the place of a stripe bare; and where solid shapes are laid is added to it.
        seed: The seed.
    """
    for n, shape in enumerate(part.shapes):
        _refuse_gap(f"shape {n} in {part.colour}", shape)
    window = _window(part.shapes, sheet)
    if window is None:
        return list(onto)
    paper = sheet._window(window.rows, window.columns)
    cover = _covered(part.shapes, window, part.holes)
    at = (window.rows, window.columns)
    loose = misfit(cover, miss_px=how.miss_px, scale=sheet.scale, seed=seed) * (1 - taken[at])
    if part.solid:
        taken[at] = np.maximum(taken[at], loose)
    strength = loose * _strengths(part, window)
    colour = rgb(pigment(part.colour).colour)
    match how.kind:
        case "wash":
            body = how.body * _pooled(window, seed)
            laid = wash(loose, paper, body=body, pool=0.8 * body, options=_TINTED)
            layers = [(np.clip(laid * _strengths(part, window), 0, 1), colour, _CLEAR)]
        case "crayon":
            layers = _printed(strength, paper, window, (colour, how), seed)
        case "gouache":
            layers = _gouache(part, strength, window, how.body, seed)
    if not onto:
        return [_on_sheet(layer, window, sheet) for layer in layers]
    for whole, layer in zip(onto, layers, strict=True):
        if whole[0] is not None and layer[0] is not None:
            whole[0][at] = 1 - (1 - whole[0][at]) * (1 - layer[0])
    return list(onto)


def lay_stripe(
    part: Striped, sheet: Sheet, how: Colouring, *, taken: np.ndarray, seed: int
) -> list[PigmentLayer]:
    """Lines followed with a loaded brush, which fattens and starves, with their place added to `taken`."""
    for n, line in enumerate(part.lines):
        name = f"stripe {n} in {part.colour}"
        _refuse_gap(name, line)
        if not len(line) or not np.ptp(line, axis=0).any():
            raise ValueError(f"{name} goes nowhere: a brush follows a line of two points or more")
    edges = [_ribbon(line, part.width_px, seed + n) for n, line in enumerate(part.lines)]
    window = _window(edges, sheet)
    if window is None:
        return []
    paper = sheet._window(window.rows, window.columns)
    at = (window.rows, window.columns)
    cover = _covered(edges, window) * (1 - taken[at])
    taken[at] = np.maximum(taken[at], cover)
    colour = rgb(pigment(part.colour).colour)
    if how.kind == "gouache":
        return [_on_sheet((0.96 * cover, colour, _COVERS), window, sheet)]
    load = 0.7 + 0.6 * slow_noise(window, (60, 90), seed, "load")
    if how.kind == "crayon":
        grain = tint(
            np.clip(0.9 * how.body * cover * load, 0, 1), paper, grain_px=how.grain_px, seed=seed
        )
        return [
            _on_sheet((0.22 * cover, _mixed(colour, _WHITE, 0.4), _TINT_CLEAR), window, sheet),
            _on_sheet((0.85 * grain, colour, _GRAIN_CLEAR), window, sheet),
        ]
    body = min(_STRIPE_BODY * how.body, _MOST)
    laid = wash(cover, paper, body=body * load, pool=0.7 * body, options=_LINED)
    return [_on_sheet((np.clip(laid, 0, 1), colour, 0.1), window, sheet)]


def _refuse_gap(name: str, points: np.ndarray) -> None:
    """Refuse points with a gap among them, for which nothing of the part would be laid."""
    if not np.isfinite(points).all():
        raise ValueError(f"{name} has a missing point: split it there, or leave the point out")


def _window(shapes: Sequence[np.ndarray], sheet: Sheet) -> Window | None:
    """The part of the sheet some shapes lie in, with room round it; None when that is off the sheet."""
    points = [shape for shape in shapes if len(shape)]
    if not points:
        return None
    every = np.concatenate(points)
    low = np.floor((every.min(axis=0) - _ROOM_PX) * sheet.scale).astype(int)
    high = np.ceil((every.max(axis=0) + _ROOM_PX) * sheet.scale).astype(int)
    (left, top), (right, foot) = np.maximum(low, 0), np.minimum(high, (sheet.w, sheet.h))
    if right - left < 1 or foot - top < 1:
        return None
    return Window(int(top), int(left), int(foot - top), int(right - left), sheet.scale)


def _on_sheet(layer: PigmentLayer, window: Window, sheet: Sheet) -> PigmentLayer:
    """A window's layer as one the size of the sheet."""
    out = np.zeros((sheet.h, sheet.w), np.float32)
    out[window.rows, window.columns] = layer[0]
    return (out, layer[1], layer[2]) if len(layer) == _WITH_CLEARNESS else (out, layer[1])


def _in_window(shapes: Sequence[np.ndarray], window: Window) -> list[np.ndarray]:
    """Shapes in full-size pixels of the picture as render pixels of a window."""
    corner = np.array([window.left, window.top])
    return [np.asarray(shape, np.float64) * window.scale - corner for shape in shapes]


def _covered(
    shapes: Sequence[np.ndarray], window: Window, holes: Sequence[np.ndarray] = ()
) -> np.ndarray:
    """The mask of some shapes in a window."""
    return filled(
        _in_window(shapes, window), w=window.w, h=window.h, holes=_in_window(holes, window)
    )


def _strengths(part: Coloured, window: Window) -> np.ndarray | float:
    """How strong the colour is over the window: each shape's own strength, running into the next's."""
    if isinstance(part.strength, int | float):
        return float(part.strength)
    total, weight = (np.full((window.h, window.w), 1e-4, np.float32) for _ in range(2))
    for shape, strength in zip(part.shapes, part.strength, strict=True):
        points = _in_window([shape], window)[0]
        low = np.maximum(np.floor(points.min(axis=0)).astype(int) - 1, 0)
        high = np.minimum(np.ceil(points.max(axis=0)).astype(int) + 1, (window.w, window.h))
        if (high <= low).any():
            continue
        own = filled([points - low], w=int(high[0] - low[0]), h=int(high[1] - low[1]))
        at = (slice(low[1], high[1]), slice(low[0], high[0]))
        total[at] += strength * own
        weight[at] += own
    soft = 7.0 * window.scale
    return blurred(total, soft) / np.maximum(blurred(weight, soft), 1e-4)


def _pooled(window: Window, seed: int) -> np.ndarray:
    """How much colour lies where: thin in one place and pooled in another, with a tide mark or two."""
    pooled = 0.62 + 0.76 * slow_noise(window, (260, 330), seed, "pooled")
    pooled *= 0.84 + 0.32 * slow_noise(window, (40, 90), seed, "brushed")
    # Where one side was left to dry before the next stroke met it: a thin dark line, soft on one side.
    lie = slow_noise(window, (190, 420), seed, "tide")
    lie = lie + 0.10 * slow_noise(window, (22, 30), seed, "ragged")
    slope = np.hypot(*np.gradient(lie)) if min(lie.shape) > 1 else np.zeros_like(lie)
    off = (lie - 0.56) / (slope * window.scale + 1e-5)
    here = ramp(slow_noise(window, (160, 260), seed, "tides"), 0.55, 0.75)
    return pooled * (1 + 0.30 * here * np.exp(-np.maximum(off / 7, -off / 1.2)))


def _printed(
    loose: np.ndarray,
    paper: Sheet,
    window: Window,
    colour: tuple[np.ndarray, Colouring],
    seed: int,
) -> list[PigmentLayer]:
    """A tint printed from its stones: flat and pale, a crayon's grain over it, and a sparser, darker grain."""
    ink, how = colour
    body = how.body
    rng = keyed_rng(seed, "crayon")
    cloud = 0.86 + 0.28 * slow_noise(window, (300, 380), seed, "cloud")
    tone = np.clip(loose * cloud, 0, 1).astype(np.float32)
    grain = partial(tint, sheet=paper, grain_px=how.grain_px, angle=float(rng.uniform(0, 3)))
    first = grain(np.clip(0.93 * body * tone, 0, 1), seed=seed)
    second = grain(np.clip(0.40 * body * tone, 0, 1), seed=seed + 7)
    return [
        (np.clip(0.27 * body * loose * cloud, 0, 1), _mixed(ink, _WHITE, 0.5), _TINT_CLEAR),
        (0.62 * first, ink, _GRAIN_CLEAR),
        (0.55 * second, _mixed(ink, _DEEP, 0.45), 0.3),
    ]


def _gouache(
    part: Coloured, cover: np.ndarray, window: Window, body: float, seed: int
) -> list[PigmentLayer]:
    """Body colour in strokes that follow the shapes: opaque, but darker where it is thick and the brush was full."""
    way = None if part.brushed is None else np.asarray(part.brushed, np.float64)
    ring = np.concatenate([np.asarray(shape, np.float64) for shape in part.shapes])
    thick, full = brushed(ring, way, window, seed)
    colour = rgb(pigment(part.colour).colour)
    puddle = slow_noise(window, (260, 260), seed, "puddle") - 0.5
    deep = np.clip(_EVEN + _STREAK * (thick - 1) + _FULL * full + 0.3 * puddle, 0, 0.9)
    laid = cover * np.clip(body + 0.30 * (thick - 1), 0, 0.98)
    return [
        (laid.astype(np.float32), colour**_THINNER, _COVERS),
        ((cover * deep).astype(np.float32), colour**_THICKER, _COVERS),
    ]


def _mixed(colour: np.ndarray, other: np.ndarray, share: float) -> np.ndarray:
    """A colour with a share of another in it."""
    return (colour * (1 - share) + other * share).astype(np.float32)


def _ribbon(line: np.ndarray, width_px: float, seed: int) -> np.ndarray:
    """The edge of one pull of a small brush along a line: it fattens, starves and wanders, and its ends are round."""
    line = np.asarray(line, np.float64)
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, run[-1], max(round(run[-1] / _STEP_PX), 8))
    path = np.stack([np.interp(at, run, line[:, axis]) for axis in (0, 1)], axis=1)
    way = np.gradient(path, axis=0)
    way /= np.maximum(np.hypot(*way.T)[:, None], 1e-6)
    aside = np.stack([-way[:, 1], way[:, 0]], axis=1)
    rng, count = keyed_rng(seed, "ribbon"), len(path)
    half = width_px * (0.5 + 0.17 * wander(rng, count, 22) + 0.13 * wander(rng, count, 5))
    half *= np.minimum(1, 0.55 + np.minimum(np.arange(count), np.arange(count)[::-1]) / 5)
    half = np.maximum(half, 0.2 * width_px)
    off = width_px * (0.22 * wander(rng, count, 60) + 0.10 * wander(rng, count, 9))
    near, far = path + aside * (off + half)[:, None], path + aside * (off - half)[:, None]
    return np.concatenate([near, far[::-1]])
