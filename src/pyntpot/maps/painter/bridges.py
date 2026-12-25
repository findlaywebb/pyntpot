"""Bridges: the water broken where a road mapped as a bridge is drawn across it.

Key names: `lay_bridges`, which lays every bridge of a basemap on the wash between the water's
ink and the roads'; `decks`, the stretches of the drawn roads carried over painted water;
`parapets`, the two pen lines beside a deck.

A hand-drawn map marks a bridge by stopping the water short of the road on each side and
drawing a short line along each edge. So the painted water under a deck, and for
`basemap.bridge_gap_px` beyond the road on each side, is lifted to the paper, and a pen line is
drawn at each edge of that gap, turned outward at its ends. The road's own ink is laid
afterwards, in its own class's colour, over clean paper.

The painted river is wider than the real one and the drawn road is rounded, so neither the
length nor the place of a deck is taken from the mapped piece: the piece says which road is a
bridge and about where, and the deck is the run of that drawn road over painted water there.

It draws no road, and knows no order between two bridges. A bridge over a road, a railway or a
watercourse the map does not draw changes nothing, and nor does one whose road is not drawn or
one too short to show at the card's scale. The
land's washes are not lifted, so a deck's ends lie on the bank as it was painted. It draws no
number from the job's dither generator.

Invariants: with the gap at 0, or no deck on the card, the wash comes back as it was; no pixel
changes further from a deck than its parapets reach.
"""

import numpy as np

from pyntpot.ink.brush import brush_from_id
from pyntpot.ink.compositing import composite
from pyntpot.ink.effect_mask import LINE_THRESHOLD
from pyntpot.ink.noise import F32, blur
from pyntpot.ink.pad import InkPad
from pyntpot.ink.sheet import rgb as ink_rgb
from pyntpot.maps.basemap import Line
from pyntpot.maps.painter.job import PaintJob, PlateStack, drawable
from pyntpot.maps.painter.pen import ROAD_BANDS, PenGroups

#: A drawn road further than this from a mapped bridge, in display pixels, is another road.
_NEAR_PX = 6.0
#: How far past the mapped bridge a deck may follow the painted water, in display pixels.
_REACH_PX = 10.0
#: A mapped bridge shorter than this, in display pixels, is too small to show at the card's scale.
_SMALLEST_PX = 1.0
#: A crossing of less painted water than this, in display pixels, is too short to draw.
_SHORTEST_PX = 3.0
#: How far a deck runs on over each bank, in display pixels.
_ABUTMENT_PX = 2.0
#: The parapets: their nib, its width in display pixels, and how far their ends turn out.
_PARAPET_BRUSH = "LAN6-a"
_PARAPET_PX = 0.9
_SPLAY_PX = 1.6


def _walked(line: np.ndarray) -> np.ndarray:
    """A polyline resampled to a point a render pixel, both its ends kept."""
    along = np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))))
    at = np.linspace(0.0, along[-1], max(int(along[-1]) + 1, 2))
    return np.column_stack([np.interp(at, along, line[:, k]) for k in (0, 1)])


def _runs(marked: np.ndarray) -> np.ndarray:
    """The `(start, stop)` of each run of true values."""
    edges = np.diff(np.concatenate(([0], marked.astype(np.int8), [0])))
    return np.flatnonzero(edges).reshape(-1, 2)


def _apart(road: np.ndarray, piece: np.ndarray) -> np.ndarray:
    """The distance from every point of a road to every point of a mapped piece."""
    return np.hypot(*(road[:, None, :] - piece[None, :, :]).transpose(2, 0, 1))


def decks(
    roads: list[np.ndarray], pieces: list[np.ndarray], wet: np.ndarray, scale: float
) -> list[np.ndarray]:
    """The stretches of the drawn roads that the mapped bridges carry over painted water.

    Each piece takes the one road that keeps nearest it along its whole length, and every run
    of painted water under that road that the piece spans, or the nearest one when the rounding
    has moved the road off it. Pieces that share a run share a deck.

    Args:
        roads: The drawn roads, in render pixels.
        pieces: The mapped bridges, in render pixels.
        wet: Where water is painted, `(rows, columns)`.
        scale: Render pixels per display pixel.

    Returns:
        Each deck's points, a render pixel apart, its ends on the banks.
    """
    h, w = wet.shape
    walked = [_walked(road) for road in roads]
    carried = [np.zeros(len(road), bool) for road in walked]
    for piece in pieces if walked else []:
        if np.hypot(*np.diff(piece, axis=0).T).sum() < _SMALLEST_PX * scale:
            continue
        mapped = _walked(piece)
        far = [float(_apart(road, mapped).min(axis=0).max()) for road in walked]
        i = int(np.argmin(far))
        if far[i] > _NEAR_PX * scale:
            continue
        road = walked[i]
        feet = _apart(road, mapped).argmin(axis=0)
        reach = round(_REACH_PX * scale)
        lo, hi = max(int(feet.min()) - reach, 0), int(feet.max()) + reach + 1
        at = np.rint(road[lo:hi]).astype(int)
        inside = (at >= 0).all(axis=1) & (at[:, 0] < w) & (at[:, 1] < h)
        over = np.zeros(len(at), bool)
        over[inside] = wet[at[inside, 1], at[inside, 0]]
        runs = [(int(a), int(b)) for a, b in _runs(over) if b - a >= _SHORTEST_PX * scale]
        # How far each run lies from the mapped piece along the road: 0 where they overlap.
        first, last = int(feet.min()) - lo, int(feet.max()) - lo
        clear = [max(a - last, first - b, 0) for a, b in runs]
        for (a, b), away in zip(runs, clear, strict=True):
            if away == min(clear):
                carried[i][lo + a : lo + b] = True
    bank = round(_ABUTMENT_PX * scale)
    return [
        road[max(a - bank, 0) : b + bank]
        for road, mark in zip(walked, carried, strict=True)
        for a, b in _runs(mark)
    ]


def parapets(deck: np.ndarray, offset: float, splay: float) -> tuple[np.ndarray, np.ndarray]:
    """The lines beside a deck, `offset` from its middle and `splay` further out at each end."""
    along = np.gradient(deck, axis=0)
    along /= np.maximum(np.hypot(*along.T), 1e-6)[:, None]
    normal = np.column_stack([-along[:, 1], along[:, 0]])
    # Flat along the deck and turned out over its last quarter at each end.
    t = np.abs(np.linspace(-1.0, 1.0, len(deck)))
    out = offset + splay * np.clip((t - 0.5) * 2.0, 0.0, 1.0) ** 2
    return deck + normal * out[:, None], deck - normal * out[:, None]


def _gap(shape: tuple[int, int], deck: np.ndarray, reach: float) -> np.ndarray:
    """The coverage of the strip within `reach` of a deck, cut square at its ends, antialiased."""
    h, w = shape
    margin = reach + 2.0
    x0, y0 = np.clip(np.floor(deck.min(axis=0) - margin), 0, (w, h)).astype(int)
    x1, y1 = np.clip(np.ceil(deck.max(axis=0) + margin) + 1, 0, (w, h)).astype(int)
    out = np.zeros(shape, F32)
    ys, xs = np.mgrid[y0:y1, x0:x1]
    if xs.size:
        away = np.hypot(xs[..., None] - deck[:, 0], ys[..., None] - deck[:, 1])
        nearest = away.argmin(axis=-1)
        box = np.clip(reach + 0.5 - away.min(axis=-1), 0.0, 1.0)
        for end, before in ((0, 1), (len(deck) - 1, -2)):
            tx, ty = deck[end] - deck[before]
            past = (xs - deck[end, 0]) * tx + (ys - deck[end, 1]) * ty
            square = np.clip(0.5 - past / max(np.hypot(tx, ty), 1e-6), 0.0, 1.0)
            box = np.where(nearest == end, box * square, box)
        out[y0:y1, x0:x1] = box
    return out


def _pixels(job: PaintJob, line: Line) -> list[np.ndarray]:
    """A line's points in render pixels, or nothing when it is too short to draw."""
    return [job.canvas.px(points) for points in drawable((line,))]


def _painted_water(stack: PlateStack, groups: PenGroups) -> np.ndarray:
    """Where the plate holds water: the lakes, the sea and every watercourse's ink."""
    wet = stack.water.copy()
    for density, *_ in groups.water.layers:
        if density is not None:
            wet |= density >= LINE_THRESHOLD
    return wet


def lay_bridges(job: PaintJob, rgb: np.ndarray, stack: PlateStack, groups: PenGroups) -> np.ndarray:
    """The wash with the water broken under every bridge, before the road ink is laid.

    Args:
        job: The job, whose style gives the gap and whose layers the roads and the bridges.
        rgb: The wash with the water's ink laid, `(h, w, 3)`, where white is the paper.
        stack: The stack, for the lakes and the sea.
        groups: The pen's groups, for the water's ink and the road classes painted.

    Returns:
        `rgb` itself when no bridge crosses painted water, otherwise a new array.
    """
    gap = job.style.basemap.bridge_gap_px
    if gap <= 0 or not job.layers.bridges:
        return rgb
    wet = _painted_water(stack, groups)
    nib, ink = brush_from_id(_PARAPET_BRUSH, _PARAPET_PX, scale=job.scale, style=job.style.brush)
    pad = InkPad(job.shape, nib, job.style.brush)
    lifted = np.zeros(job.shape, F32)
    for cls, band in ROAD_BANDS.items():
        if cls not in groups.road.masks:
            continue
        roads = [px for r in job.layers.roads if r.band == band for px in _pixels(job, r.line)]
        pieces = [px for b in job.layers.bridges if b.band == band for px in _pixels(job, b.line)]
        half = job.style.brush.brush_width_px[cls] / 2 + gap
        for deck in decks(roads, pieces, wet, job.scale):
            lifted = np.maximum(lifted, _gap(job.shape, deck, half * job.scale))
            lines = parapets(deck, half * job.scale, _SPLAY_PX * job.scale)
            pad.lay([(nib, line) for line in lines], job.style.brush.ink_seed)
    if not lifted.any():
        return rgb
    lifted *= np.clip(blur(wet.astype(F32), job.scale) * 2.0, 0.0, 1.0)
    cleared = rgb + lifted[..., None] * (1.0 - rgb)
    drawn = pad.read(nib, job.sheet)
    laid = composite([(drawn, ink_rgb(ink))], cleared, job.style.paper)
    # A layer of no density still rounds the colour beneath it, so the rest is kept as it was.
    return np.where(((lifted > 0) | (drawn > 0))[..., None], laid, rgb)
