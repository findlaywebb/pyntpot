"""What the abstracts share: a sheet with a tooth of its own, noise by share of the picture, and lookup.

`Ground` is a page to paint on that also keeps its paper's relief, the tooth a dry brush skips over and a
pigment settles in. `clouds` and `grain` are the two noises every abstract is roughened with: the first
is measured in shares of the picture, so a proof has the clouds of the print, and the second in pixels.
`sampled` reads a field at places between its pixels, which is how a picture is stirred or blown.

It is a helper, not a picture.
"""

import dataclasses
from typing import Self

import numpy as np
from painting_kit import Page
from PIL import Image, ImageDraw

from pyntpot.ink import Canvas, Colour, PaperStyle, Sheet, paper_plate, resized


@dataclasses.dataclass(frozen=True)
class Ground:
    """A page, the relief of its paper, and the generator its noises are drawn from.

    `scale` is the picture's width over the width it was designed at. `tooth` has a mean of 0 and a
    spread of about 1, and is high where the paper stands up.
    """

    page: Page
    tooth: np.ndarray
    rng: np.random.Generator
    scale: float

    @classmethod
    def of(cls, w: int, h: int, *, seed: int, scale: float, tint: str, rough: float = 1.0) -> Self:
        """Bare paper, `w` by `h` pixels, lit from the upper left. `rough` is the size of its tooth."""
        style = PaperStyle(
            paper_hex=Colour(tint),
            paper_foxing=0.05,
            paper_worn=0.12,
            paper_tooth=0.05,
            paper_vignette=0.0,
        )
        sheet = Sheet(w=w, h=h, gran_px=4.0, seed=seed, fibre=0.25, scale=scale)
        rng = np.random.default_rng(seed)
        k = scale * rough
        tooth = 0.62 * grain(rng, (h, w), 5.2 * k, 1.25) + 0.62 * grain(rng, (h, w), 10.5 * k, 1.5)
        tooth += 0.35 * grain(rng, (h, w), 2.2 * k, 1.0)
        paper = paper_plate(sheet, Canvas.pixels(w=w, h=h), style)
        lit = np.zeros_like(tooth)
        lit[1:, 1:] = tooth[1:, 1:] - tooth[:-1, :-1]
        paper *= (1 + 0.016 * np.clip(lit, -2.5, 2.5))[..., None]
        paper *= _browned(np.random.default_rng(seed + 1), (h, w))
        return cls(Page(sheet, style, np.clip(paper, 0, 1)), tooth, rng, scale)

    @property
    def shape(self) -> tuple[int, int]:
        """The page's height and width."""
        return self.page.sheet.h, self.page.sheet.w

    def clouds(self, across: float, octaves: int = 3) -> np.ndarray:
        """Smooth noise on this page, `across` lumps to its longer side."""
        return clouds(self.rng, self.shape, across, octaves)


def _browned(rng: np.random.Generator, shape: tuple[int, int]) -> np.ndarray:
    """What age leaves of the paper's light, for each of red, green and blue: it browns from the edge, in patches."""
    h, w = shape
    y, x = np.mgrid[:h, :w].astype(np.float32)
    inward = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) / max(shape)
    reach = 0.022 * np.clip(1 + 0.8 * clouds(rng, shape, 5), 0.12, None)
    brown = np.exp(-inward / reach) * np.clip(0.45 + 0.65 * clouds(rng, shape, 3), 0, 1.5)
    brown += 0.10 * np.clip(clouds(rng, shape, 2) - 0.4, 0, None)
    return 1 - brown[..., None] * np.array((0.050, 0.095, 0.165), np.float32)


def clouds(
    rng: np.random.Generator, shape: tuple[int, int], across: float, octaves: int = 3
) -> np.ndarray:
    """Smooth noise with a mean of 0 and a spread of about 1, `across` lumps to the longer side."""
    total = np.zeros(shape, np.float32)
    for nth in range(octaves):
        cell = max(shape) / (across * 2**nth)
        lattice = rng.standard_normal([int(np.ceil(n / cell)) + 3 for n in shape])
        big = [max(round(n * cell), 1) for n in lattice.shape]
        total += resized(lattice, w=big[1], h=big[0])[: shape[0], : shape[1]] * 0.5**nth
    return total / max(float(total.std()), 1e-6)


def grain(
    rng: np.random.Generator, shape: tuple[int, int], px: float, stretch: float = 1.0
) -> np.ndarray:
    """Noise of one size, about `px` pixels a lump and `stretch` times longer than high; mean 0, spread 1."""
    noise = np.fft.rfft2(rng.standard_normal(shape, np.float32))
    up, along = np.fft.fftfreq(shape[0])[:, None], np.fft.rfftfreq(shape[1])[None]
    rate = np.hypot(up, along * stretch) * max(px, 1.0)
    noise *= rate * np.exp(-((rate / 0.62) ** 2))
    lumps = np.fft.irfft2(noise, shape).astype(np.float32)
    return lumps / max(float(lumps.std()), 1e-6)


def eased(field: np.ndarray) -> np.ndarray:
    """A field with the stairs taken off its edges: each pixel mixed a little with its neighbours."""
    out = np.asarray(field, np.float32)
    for axis in (0, 1):
        out = 0.5 * out + 0.25 * (np.roll(out, 1, axis) + np.roll(out, -1, axis))
    return out


def hairs(
    rng: np.random.Generator, shape: tuple[int, int], count: int, long_px: float
) -> np.ndarray:
    """Stray fibres of a handmade paper: `count` thin curling hairs of about a length, 0 to 1."""
    h, w = shape
    board = Image.new("L", (w, h))
    draw = ImageDraw.Draw(board)
    for _ in range(count):
        turn = rng.uniform(0, 2 * np.pi) + np.cumsum(rng.normal(0, 0.16, 24))
        step = long_px * rng.uniform(0.3, 1.4) / 24
        x = rng.uniform(0, w) + np.cumsum(step * np.cos(turn))
        y = rng.uniform(0, h) + np.cumsum(step * np.sin(turn))
        draw.line(list(zip(x, y, strict=True)), fill=int(rng.uniform(60, 255)), width=1)
    return np.asarray(board, np.float32) / 255


def tiled(field: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """A field read at any place at all, turned back at its edges as in a pair of mirrors, so it has no seam."""
    h, w = field.shape
    return sampled(field, np.abs(x % (2 * w - 4) - (w - 2)), np.abs(y % (2 * h - 4) - (h - 2)))


def sampled(field: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """A field read at places between its pixels; past an edge it goes on as it ends."""
    h, w = field.shape
    x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001)
    left, top = x.astype(np.int32), y.astype(np.int32)
    fx, fy = (x - left).astype(np.float32), (y - top).astype(np.float32)
    flat = np.asarray(field, np.float32).ravel()
    at = top * w + left
    upper = flat[at] * (1 - fx) + flat[at + 1] * fx
    lower = flat[at + w] * (1 - fx) + flat[at + w + 1] * fx
    return upper * (1 - fy) + lower * fy
