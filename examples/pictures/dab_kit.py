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
from abstract_kit import Ground, clouds, eased, grain, tiled
from painting_kit import blurred, ramp
from PIL import Image, ImageDraw

#: How many times its size a shape is filled at before it is brought down.
_SMOOTH = 2
#: How much of a pixel a shape covers before the pixel counts as in it.
_INSIDE = 0.5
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
    paint out to a ragged line.
    """

    mix: dict[str, float]
    load: float = 1.0
    wet: float = 0.6
    pull: float = 0.0
    loose: float = 5.0
    about: tuple[float, float] | None = None
    bloom: float = 0.0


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
        cover = _filled(shape - (left, top), right - left, bottom - top)
        y, x = np.mgrid[rows, columns].astype(np.float32)
        tooth = self.ground.tooth[rows, columns]
        body = self._body(cover, x / k, y / k, tooth, brush)
        for name, much in brush.mix.items():
            whole = self.laid.setdefault(name, np.zeros((h, w), np.float32))
            whole[rows, columns] += much * body * (1 - GRAINY.get(name, 0.04) * tooth * brush.wet)

    def _body(
        self, cover: np.ndarray, x: np.ndarray, y: np.ndarray, tooth: np.ndarray, brush: Brush
    ) -> np.ndarray:
        """How much paint the patch leaves at each pixel; `x` and `y` are full-size pixels."""
        k, hand = self.ground.scale, self.hand
        # A big soft step from the shape's edge stands in for the distance to it.
        reach = 9.0
        near = blurred(cover, reach * k) - 0.5
        off = hand.uniform(0, 880, 4)
        slow = tiled(self._waver[0], x * 0.42 + off[0], y * 0.42 + off[1])
        quick = tiled(self._waver[1], x * 0.60 + off[2], y * 0.60 + off[3])
        edge = near + brush.loose / 60 * (0.6 * slow + 0.4 * quick) + 0.012 * tooth
        inside = ramp(edge, -0.030, 0.045)
        along, aside = _pulled(x, y, brush)
        on = cover > _INSIDE
        if not on.any():
            return inside * 0
        first, last = along[on].min(), along[on].max()
        t = np.clip((along - first) / max(last - first, 1), 0, 1)
        hairs = tiled(self._hairs, along * 0.5 + off[0], aside * 0.9 + off[1])
        # The brush empties as it goes, so the paper is skipped most at the far end and the sides.
        full = brush.load * (1.45 - 0.75 * t**1.5) - 0.22 * ramp(edge, 0.30, 0.0)
        took = ramp(
            full * 2.6 - 1.55 + 0.42 * tooth + 0.34 * hairs * (1.25 - brush.wet), -0.12, 0.38
        )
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


def pencilled(ground: Ground, hand: np.random.Generator, lines: Sequence[np.ndarray]) -> np.ndarray:
    """Lines drawn lightly in pencil, each `(n, 2)` in pixels: a density, broken by the paper's tooth."""
    k = ground.scale
    board = Image.new("L", ground.shape[::-1])
    draw = ImageDraw.Draw(board)
    for line in lines:
        run = np.cumsum([0, *np.hypot(*np.diff(line, axis=0).T)])
        t = np.linspace(0, run[-1], max(int(run[-1] / (9 * k)), 2))
        path = np.stack([np.interp(t, run, line[:, axis]) for axis in (0, 1)], axis=1)
        path += 0.4 * k * np.cumsum(hand.normal(0, 1, path.shape), axis=0)
        press = np.interp(t, np.linspace(0, run[-1], 9), hand.uniform(45, 185, 9))
        for start, end, shade in zip(path[:-1], path[1:], press, strict=False):
            draw.line([*start, *end], fill=int(shade), width=max(round(3.4 * k), 1))
    # Graphite rubs off on the high places of the paper only.
    return 0.62 * eased(np.asarray(board, np.float32) / 255 * ramp(ground.tooth, -1.6, 1.6))


def _filled(shape: np.ndarray, w: int, h: int) -> np.ndarray:
    """A coverage mask of one shape in its window."""
    big = Image.new("L", (int(w) * _SMOOTH, int(h) * _SMOOTH))
    ImageDraw.Draw(big).polygon([(float(x), float(y)) for x, y in shape * _SMOOTH], fill=255)
    return np.asarray(big.resize((int(w), int(h)), Image.Resampling.BOX), np.float32) / 255
