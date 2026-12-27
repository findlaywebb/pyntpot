"""A patch of watercolour laid by hand: loaded brush, wandering edge, pooled rim, and paper skipped over.

`Dabs` keeps one density for each pigment and lays patches on them, each in a window of its own, so two
hundred patches cost little more than one. A patch is a shape and a brush: how much paint is in
it, how wet it is, and the way it is pulled. A wet patch has a dark thin rim and settles into the paper's
hollows; a dry one skips them, most where the brush is lifted.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np
from abstract_kit import Ground, clouds, grain, tiled
from painting_kit import blurred, ramp
from PIL import Image, ImageDraw

from pyntpot.ink import Pen, ink_lines

#: How many times its size a shape is filled at before it is brought down.
_SMOOTH = 2
#: How much of a pixel a shape covers before the pixel counts as in it.
_INSIDE = 0.5
#: How far an outline turns at a corner, in radians.
_TURN = 0.75
#: How a corner is left where the brush lands and where it lifts: how often blunt, and how often sharp.
_LANDS, _LIFTS = (0.62, 0.14), (0.12, 0.50)
#: The pigments that are heavy enough to settle in the paper's hollows, and how much they do.
GRAINY = {
    "ultramarine": 0.20,
    "cerulean": 0.17,
    "burnt_sienna": 0.13,
    "viridian": 0.18,
    "indigo": 0.10,
}


@dataclasses.dataclass(frozen=True)
class Brush:
    """How one patch is laid.

    `mix` is the pigments in it and how much of each. `load` is the paint in the brush: at 1 the patch is
    filled, at 0.3 it is mostly skipped paper. `wet` is how much the paint pools at the rim and runs to one end.
    `pull` is the way the brush is drawn, in radians, and `loose` how far the edge strays, in full-size
    pixels. With `about`, a place in full-size pixels, the brush is swept round it instead, clockwise.
    `bloom` is the size of a backrun as a share of the patch: water let fall in it as it dried, which pushed the
    paint out to a ragged line. `streaks` is how far a dry brush parts into long hairs rather than skipping in specks.
    """

    mix: dict[str, float]
    load: float = 1.0
    wet: float = 0.6
    pull: float = 0.0
    loose: float = 5.0
    about: tuple[float, float] | None = None
    bloom: float = 0.0
    streaks: float = 0.0


class Dabs:
    """The patches laid on a page so far, as one density for each pigment."""

    def __init__(self, ground: Ground, hand: np.random.Generator) -> None:
        """Start with nothing on the page. `hand` is what every patch's own waver is drawn from."""
        self.ground = ground
        self.hand = hand
        self.laid: dict[str, np.ndarray] = {}
        h, w = ground.shape
        self._waver = [clouds(hand, (900, 900), across) for across in (9, 34)]
        self._hairs = grain(hand, (800, 800), 5.0, 26.0)
        self._size = (w, h)

    def lay(self, shape: np.ndarray, brush: Brush) -> None:
        """Lay one patch: `shape` is its corners in pixels, `(n, 2)`."""
        k, (w, h) = self.ground.scale, self._size
        room = round(24 * k) + 3
        left, top = np.maximum(np.floor(shape.min(axis=0)).astype(int) - room, 0)
        right, bottom = np.minimum(np.ceil(shape.max(axis=0)).astype(int) + room, (w, h))
        if right <= left or bottom <= top:
            return
        rows, columns = slice(top, bottom), slice(left, right)
        shape, keen = self._cornered(shape, brush)
        cover = _filled(shape - (left, top), right - left, bottom - top)
        y, x = np.mgrid[rows, columns].astype(np.float32)
        tooth = self.ground.tooth[rows, columns]
        sharp = np.zeros_like(x)
        for cx, cy in keen:
            sharp = np.maximum(sharp, ramp(np.hypot(x - cx, y - cy), 44 * k, 14 * k))
        body = self._body((cover, sharp), x / k, y / k, tooth, brush)
        for name, much in brush.mix.items():
            whole = self.laid.setdefault(name, np.zeros((h, w), np.float32))
            whole[rows, columns] += much * body * (1 - GRAINY.get(name, 0.04) * tooth * brush.wet)

    def _cornered(self, shape: np.ndarray, brush: Brush) -> tuple[np.ndarray, list[np.ndarray]]:
        """The shape with each corner as a brush leaves it, and the places of the sharp ones.

        A brush lands blunt. Where it lifts, the tip is often turned to a point, and may run out past the corner.
        """
        hand, step = self.hand, 2.0 * self.ground.scale
        outline = _outlined(shape, step)
        keen = []
        along, _ = _pulled(*(outline / self.ground.scale).T, brush)
        middle = np.median(along)
        for nth in _corners(outline, 6):
            blunt, sharp = _LANDS if along[nth] < middle else _LIFTS
            lot = hand.random()
            wide = int(min(hand.uniform(9, 26), len(outline) / 11))
            beside = np.arange(nth - wide, nth + wide + 1) % len(outline)
            first, corner, last = outline[beside[0]], outline[nth].copy(), outline[beside[-1]]
            if lot < blunt:
                t = np.linspace(0, 1, len(beside))[:, None]
                outline[beside] = (1 - t) ** 2 * first + 2 * t * (1 - t) * corner + t**2 * last
            elif lot > 1 - sharp:
                away = corner - (first + last) / 2
                corner = corner + away / max(np.hypot(*away), 1e-6) * hand.uniform(-1, 8) * step / 2
                t = np.linspace(0, 1, wide + 1)[:, None]
                outline[beside[: wide + 1]] = (1 - t) * first + t * corner
                outline[beside[wide:]] = (1 - t) * corner + t * last
                keen.append(corner)
        return outline, keen

    def _body(
        self,
        shape: tuple[np.ndarray, np.ndarray],
        x: np.ndarray,
        y: np.ndarray,
        tooth: np.ndarray,
        brush: Brush,
    ) -> np.ndarray:
        """How much paint the patch leaves at each pixel; `x` and `y` are full-size pixels."""
        k, hand = self.ground.scale, self.hand
        cover, sharp = shape
        # A big soft step from the shape's edge stands in for the distance to it.
        reach = 9.0
        near = blurred(cover, reach * k) - 0.5
        # A corner the tip was turned at keeps its point, which so soft a step would round off.
        near += sharp * (0.26 * (blurred(cover, 2.2 * k) - 0.5) - near)
        off = hand.uniform(0, 880, 4)
        slow = tiled(self._waver[0], x * 0.42 + off[0], y * 0.42 + off[1])
        quick = tiled(self._waver[1], x * 0.60 + off[2], y * 0.60 + off[3])
        along, aside = _pulled(x, y, brush)
        on = cover > _INSIDE
        if not on.any():
            return np.zeros_like(cover)
        first, last = along[on].min(), along[on].max()
        t = np.clip((along - first) / max(last - first, 1), 0, 1)
        hairs = tiled(self._hairs, along * 0.5 + off[0], aside * 0.9 + off[1])
        long = tiled(self._hairs, along * 0.09 + off[2], aside * 0.62 + off[3])
        edge = (
            near + brush.loose / 60 * (0.6 * slow + 0.4 * quick) * (1 - 0.8 * sharp) + 0.012 * tooth
        )
        # At the lift the hairs come off the paper one by one, a little short of the line or a little past it.
        lift = np.clip(long, -1.8, 1.3) * ramp(t, 0.78, 1.0) * ramp(near, -0.485, -0.30)
        edge += (0.10 + 0.16 * brush.streaks) * lift * (1 - sharp)
        inside = ramp(edge, -0.030, 0.045)
        # The brush empties as it goes, so the paper is skipped most at the far end and the sides.
        full = brush.load * (1.45 - 0.75 * t**1.5) - 0.22 * ramp(edge, 0.30, 0.0)
        specks = 0.42 * tooth + 0.34 * hairs * (1.25 - brush.wet) + hand.uniform(0, 0.4) * quick
        gaps = specks + brush.streaks * (0.95 * long + 0.10 * tooth - specks)
        took = ramp(full * 2.6 - 1.55 + gaps, -0.12, 0.38)
        rim = np.exp(-(((edge - 0.035) / 0.035) ** 2)) * (0.6 + 0.4 * quick)
        ran = 0.80 + 0.40 * brush.wet * (t - 0.4) + 0.16 * slow + 0.07 * quick
        ran += 0.05 * hairs * (1 - brush.wet) + 0.42 * brush.wet * rim
        if brush.bloom:
            ran = ran * self._backrun(x, y, on, brush.bloom)
        return inside * took * np.clip(ran, 0, None)

    def _backrun(self, x: np.ndarray, y: np.ndarray, on: np.ndarray, size: float) -> np.ndarray:
        """What a drop of clear water does to a patch that is nearly dry: thins it, and leaves a frilled dark line."""
        rows, columns = np.nonzero(on)
        nth = self.hand.integers(0, len(rows))
        cx, cy = x[rows[nth], columns[nth]], y[rows[nth], columns[nth]]
        wide = size * np.sqrt(on.sum()) / self.ground.scale
        off = self.hand.uniform(0, 880, 4)
        frill = 0.15 * tiled(self._waver[0], x * 1.1 + off[0], y * 1.1 + off[1])
        frill += 0.055 * tiled(self._waver[1], x * 1.9 + off[2], y * 1.9 + off[3])
        away = np.hypot(x - cx, y - cy) / wide + frill
        line = np.where(away < 1, np.exp((away - 1) / 0.13), np.exp((1 - away) / 0.022))
        return 1 - 0.42 * ramp(away, 1.02, 0.55) + 0.34 * line


def _pulled(x: np.ndarray, y: np.ndarray, brush: Brush) -> tuple[np.ndarray, np.ndarray]:
    """How far along the brush's way each pixel is, and how far to the side of it."""
    dx, dy = (x, y) if brush.about is None else (x - brush.about[0], y - brush.about[1])
    c, s = np.cos(brush.pull), np.sin(brush.pull)
    along, aside = dx * c + dy * s, dy * c - dx * s
    if brush.about is None:
        return along, aside
    away = np.hypot(dx, dy)
    return np.arctan2(aside, along) * float(away.mean()), away


def _outlined(shape: np.ndarray, step: float) -> np.ndarray:
    """A closed shape's outline, a point every `step` pixels."""
    ring = np.array([*shape, shape[0]])
    run = np.cumsum([0, *np.hypot(*np.diff(ring, axis=0).T)])
    at = np.linspace(0, run[-1], max(int(run[-1] / step), 12), endpoint=False)
    return np.stack([np.interp(at, run, ring[:, axis]) for axis in (0, 1)], axis=1)


def _corners(outline: np.ndarray, reach: int) -> list[int]:
    """Where an outline turns sharply: the numbers of its points, no two within `reach` of each other."""
    before = outline - np.roll(outline, reach, axis=0)
    after = np.roll(outline, -reach, axis=0) - outline
    cross = before[:, 0] * after[:, 1] - before[:, 1] * after[:, 0]
    turn = np.abs(np.arctan2(cross, (before * after).sum(axis=1)))
    found: list[int] = []
    for nth in np.argsort(-turn):
        apart = [min(abs(nth - n), len(outline) - abs(nth - n)) for n in found]
        if turn[nth] < _TURN:
            break
        if min(apart, default=2 * reach) >= 2 * reach:
            found.append(int(nth))
    return found


def pencilled(
    ground: Ground, hand: np.random.Generator, lines: Sequence[np.ndarray], dark: float
) -> np.ndarray:
    """Lines drawn in pencil, each `(n, 2)` in pixels, leaned on more in some places than in others.

    `dark` is how hard the pencil is pressed: about 0.5 for a line meant to be seen, 0.2 for one to measure by.
    """
    pen = dataclasses.replace(Pen.pencil(3.3), ink=dark, vary=0.3)
    drawn, widths = [], []
    for line in lines:
        run = np.cumsum([0, *np.hypot(*np.diff(line, axis=0).T)])
        knots = max(int(run[-1] / (90 * ground.scale)), 3)
        at = np.linspace(0, run[-1], 6 * knots)
        path = np.stack([np.interp(at, run, line[:, axis]) for axis in (0, 1)], axis=1)
        stray = hand.normal(0, 1.5 * ground.scale, (2, knots))
        for axis in (0, 1):
            path[:, axis] += np.interp(at, np.linspace(0, run[-1], knots), stray[axis])
        drawn.append(path)
        widths.append(
            np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, 7), hand.uniform(0.6, 1.5, 7))
        )
    return ink_lines(drawn, pen, ground.page.sheet, seed=int(hand.integers(1 << 30)), widths=widths)


def _filled(shape: np.ndarray, w: int, h: int) -> np.ndarray:
    """A coverage mask of one shape in its window."""
    big = Image.new("L", (int(w) * _SMOOTH, int(h) * _SMOOTH))
    ImageDraw.Draw(big).polygon([(float(x), float(y)) for x, y in shape * _SMOOTH], fill=255)
    return np.asarray(big.resize((int(w), int(h)), Image.Resampling.BOX), np.float32) / 255
