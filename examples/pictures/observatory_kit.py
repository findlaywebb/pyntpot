"""What the astronomy plates share: a sheet from an observer's portfolio, and what is done to it.

`Folio` is a page designed in full-size pixels and painted at any scale. `ink` draws with a pen in
an ink that is brown where it is thin and black where it pools; `pencil` rules and sketches; `glaze`
lays washes; `letter` writes; `aged` is what the years do once the ink is dry. `dots` are the marks of a pen
set down and lifted, no two of them round or alike, `bowed` is the line from a note to its subject, and `noise` is
soft noise at a size.

The lettering is behind one method, `Folio.letter`, and `HANDS` is the only place a face is named.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence
from pathlib import Path
from typing import Self

import numpy as np

from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    Pen,
    Sheet,
    composite,
    ink_lines,
    paper_plate,
    ramp,
    resized,
    rgb,
    save_image,
)
from pyntpot.letters import ENGRAVED, PENCILLED, PENNED, InkingStyle, Setting, inscribe

#: An iron-gall ink where it lies thin, and where it pools.
THIN_INK, POOLED_INK = "#7a4a22", "#1d1613"
#: A printer's black, thin and thick: it is warm, and hardly browns.
THIN_PRINT, THICK_PRINT = "#4a3f36", "#1c1815"
#: Sanguine, the red chalk, and graphite.
SANGUINE, GRAPHITE = "#a8452c", "#55514d"
#: What old paper browns to, and what water carries to the edge of a stain, as shares of the light left.
TOAST = np.array([0.80, 0.67, 0.48], np.float32)
TIDE = np.array([0.74, 0.62, 0.45], np.float32)
#: What thumbs leave.
SOIL = np.array([0.62, 0.58, 0.52], np.float32)

type Line = np.ndarray | Sequence[tuple[float, float]]


#: The hands a plate is lettered in: each a face of the package's, and how it is inked.
HANDS: dict[str, tuple[str, InkingStyle]] = {
    "engraved": ("engraver-roman", ENGRAVED),
    "italic": ("engraver-italic", ENGRAVED),
    "copperplate": ("copperplate", dataclasses.replace(PENNED, wander=0.6, fade=0.3)),
    "quick": ("quick-cursive", dataclasses.replace(PENNED, ink=Colour("#3f2917"), fade=0.34)),
    "note": ("notebook-cursive", dataclasses.replace(PENNED, ink=Colour("#3f2917"))),
    "pencil": ("notebook-cursive", dataclasses.replace(PENCILLED, strength=0.96)),
}


def noise(shape: tuple[int, int], cell: tuple[float, float], seed: int) -> np.ndarray:
    """Soft noise from 0 to 1, its lumps about `cell` pixels down and across."""
    rng = np.random.default_rng(seed)
    rows, columns = (max(round(n / c), 1) + 3 for n, c in zip(shape, cell, strict=True))
    small = rng.random((rows, columns)).astype(np.float32)
    tall, wide = (round(n * max(c, 1)) + 1 for n, c in zip(small.shape, cell, strict=True))
    big = resized(small, w=wide, h=tall)
    down, across = (int(rng.integers(max(a - b, 1))) for a, b in zip(big.shape, shape, strict=True))
    return np.clip(big[down : down + shape[0], across : across + shape[1]], 0, 1)


def dots(
    places: np.ndarray, radii: np.ndarray, *, seed: int
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Marks of a pen set down at each place: short strokes, and each one's width, for `Folio.ink`.

    A dot is dragged by up to half its own width as the pen lifts, most of them down and to the
    right, so it is longer one way than the other.
    """
    rng = np.random.default_rng(seed)
    n = len(places)
    way = rng.normal(0.9, 0.9, n)
    drag = np.asarray(radii) * rng.uniform(0.05, 0.75, n)
    step = np.stack([np.cos(way), np.sin(way)], 1) * drag[:, None]
    lines = np.stack([places - step / 2, places + step / 2], 1)
    return list(lines), [
        np.array([2 * r, 2 * r * k]) for r, k in zip(radii, rng.uniform(0.6, 1.05, n), strict=True)
    ]


type Spot = Sequence[float] | np.ndarray


def bowed(start: Spot, by: Spot, end: Spot) -> np.ndarray:
    """A line from a note to what it is about, pulled in one easy bow towards the point `by`."""
    a, b, c = (np.asarray(at, np.float64) for at in (start, by, end))
    t = np.linspace(0, 1, 14)[:, None]
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t**2 * c


@dataclasses.dataclass(frozen=True)
class Folio:
    """A sheet of paper and what is on it so far, every length in full-size pixels."""

    sheet: Sheet
    style: PaperStyle
    image: np.ndarray

    @classmethod
    def blank(
        cls, w: int, h: int, *, scale: float, seed: int, tint: str, laid: float = 0.0
    ) -> Self:
        """Clean paper, `w` by `h` full-size pixels, painted at a scale.

        `laid` over 0 is paper made on a wire mould, before about 1800: it shows its close wires as a fine
        level ribbing and its chains as a pale upright line every inch or so.
        """
        style = PaperStyle(
            paper_hex=Colour(tint),
            paper_tooth=0.085,
            paper_worn=0.0,
            paper_vignette=0.0,
            paper_foxing=0.0,
        )
        sheet = Sheet(
            w=round(w * scale), h=round(h * scale), gran_px=3.0, seed=seed, fibre=0.3, scale=scale
        )
        image = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), style)
        page = cls(sheet, style, image.astype(np.float32))
        if laid:
            page = dataclasses.replace(page, image=page.image * page._mould(laid))
        return page._ragged(w, h)

    @property
    def shape(self) -> tuple[int, int]:
        """Its height and width in render pixels."""
        return self.sheet.h, self.sheet.w

    def grid(self) -> tuple[np.ndarray, np.ndarray]:
        """Each pixel's x and y, in full-size pixels."""
        y, x = np.mgrid[0 : self.sheet.h, 0 : self.sheet.w].astype(np.float32)
        return x / self.sheet.scale, y / self.sheet.scale

    def noise(self, cell: float | tuple[float, float], seed: int) -> np.ndarray:
        """Soft noise over the sheet, its lumps about `cell` full-size pixels down and across."""
        down, across = cell if isinstance(cell, tuple) else (cell, cell)
        k = self.sheet.scale
        return noise(self.shape, (down * k, across * k), seed)

    def rows(self, top: float, foot: float, *, seed: int) -> tuple[Self, int]:
        """A band of the page as a page of its own, to wash without washing the whole, and its first row."""
        k = self.sheet.scale
        first, last = max(round(top * k), 0), min(round(foot * k), self.sheet.h)
        sheet = Sheet(w=self.sheet.w, h=last - first, gran_px=3.0, seed=seed, fibre=0.3, scale=k)
        return dataclasses.replace(self, sheet=sheet, image=self.image[first:last]), first

    def put_back(self, band: Self, first: int) -> Self:
        """The page with a band taken by `rows` laid back where it was."""
        image = self.image.copy()
        image[first : first + band.sheet.h] = band.image
        return dataclasses.replace(self, image=image)

    def density(
        self,
        lines: Sequence[Line],
        pen: Pen,
        *,
        seed: int = 0,
        widths: Sequence[np.ndarray | None] | None = None,
    ) -> np.ndarray:
        """Lines drawn with a pen, as a density for `glaze`."""
        placed = [np.asarray(line, np.float64) * self.sheet.scale for line in lines]
        return ink_lines(placed, pen, self.sheet, seed=seed, widths=widths)

    def glaze(self, layers: Sequence[tuple[np.ndarray, str, float]]) -> Self:
        """The page with colours over it: each a density, a colour, and how far it hides what is under."""
        stack = [
            (np.clip(d, 0, 1).astype(np.float32), rgb(Colour(c)), hides) for d, c, hides in layers
        ]
        return dataclasses.replace(self, image=composite(list(stack), self.image, self.style))

    def inked(
        self, laid: np.ndarray, *, ink: tuple[str, str] = (THIN_INK, POOLED_INK), body: float = 1.0
    ) -> Self:
        """The page with a density of ink on it, brown where it is thin and black where it pools.

        How strong the ink is drifts over the sheet, as the pot is stirred and the pen refilled.
        """
        drift = 0.72 + 0.42 * self.noise((230, 310), 71) + 0.16 * (self.noise(23, 72) - 0.5)
        full = np.clip(laid * body * drift, 0, 1)
        thin, pooled = ink
        return self.glaze(
            [(0.9 * np.sqrt(full) * full**0.25, thin, 0.05), (0.96 * full**2, pooled, 0.3)]
        )

    def ink(
        self,
        lines: Sequence[Line],
        pen: Pen,
        *,
        ink: tuple[str, str] = (THIN_INK, POOLED_INK),
        body: float = 1.0,
        seed: int = 0,
        widths: Sequence[np.ndarray | None] | None = None,
    ) -> Self:
        """The page with lines drawn on it."""
        if not lines:
            return self
        return self.inked(self.density(lines, pen, seed=seed, widths=widths), ink=ink, body=body)

    def pencil(
        self, lines: Sequence[Line], width_px: float = 1.4, *, strength: float = 0.4, seed: int = 0
    ) -> Self:
        """The page with lines drawn on it in pencil, faint and nearly whole, pressed harder here than there."""
        if not lines:
            return self
        firm = dataclasses.replace(Pen.pencil(width_px), ink=1.0, vary=0.3)
        uneven = 0.6 + 0.8 * self.noise((60, 90), seed + 60)
        return self.glaze(
            [(strength * uneven * self.density(lines, firm, seed=seed), GRAPHITE, 0.2)]
        )

    def letter(self, words: Sequence[Setting], hand: str, *, ink: str = "", seed: int = 0) -> Self:
        """The page with words written on it in one of the `HANDS`, placed in full-size pixels."""
        (face, how), k = HANDS[hand], self.sheet.scale
        placed = [
            dataclasses.replace(
                each,
                # The packaged faces have the printer's apostrophe, and an editor's keyboard has not.
                text=each.text.replace("'", "\u2019"),
                face=face,
                size=each.size * k,
                ink=ink or "label",
                anchor=None if each.anchor is None else (each.anchor[0] * k, each.anchor[1] * k),
                path=None if each.path is None else np.asarray(each.path) * k,
            )
            for each in words
        ]
        written = inscribe(self.image, placed, self.sheet, how, seed=seed)
        return dataclasses.replace(self, image=written.astype(np.float32))

    def aged(
        self, *, seed: int, toned: float = 1.0, wet: Sequence[tuple[float, float, float]] = ()
    ) -> Self:
        """The page after its years in a portfolio: toned from the edges, spotted, and stained by water.

        `wet` is the stains: each the middle, as shares of the width and the height, and a radius in pixels.
        """
        x, y = self.grid()
        w, h = self.sheet.w / self.sheet.scale, self.sheet.h / self.sheet.scale
        edge = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
        cloud = 0.6 * self.noise((520, 700), seed) + 0.4 * self.noise((130, 170), seed + 1)
        fine = 0.5 * self.noise(34, seed + 3) + 0.5 * self.noise(9, seed + 4)
        # Air browns the very edge, and gets further in here than there; hands grey it further in.
        reach = 5 + 46 * ramp(cloud, 0.35, 0.95) + 10 * fine
        brown = 0.09 * ramp(cloud, 0.25, 0.9) + 0.05 * (fine - 0.5)
        brown += (0.18 + 0.32 * cloud) * np.exp(-((edge / reach) ** 0.8))
        brown += 0.5 * self._foxing(seed + 2)
        thumbed = 0.10 * ramp(self.noise((170, 230), seed + 5), 0.62, 0.95) * np.exp(-edge / 190)
        image = (
            self.image * _dyed(np.clip(brown, 0, 1) * toned, TOAST) * _dyed(thumbed * toned, SOIL)
        )
        for n, (fx, fy, r) in enumerate(wet):
            ragged = 0.34 * (self.noise(r * 0.5, seed + 10 + n) - 0.5) + 0.05 * (
                self.noise(26, seed + 30 + n) - 0.5
            )
            off = (np.hypot(x - fx * w, (y - fy * h) * 1.15) / r - 1 - ragged) * r
            tide = np.exp(-np.abs(off) / np.where(off > 0, 1.6, 11)) * (
                0.25 + 0.6 * self.noise(90, seed + 50 + n)
            )
            image *= _dyed(0.07 * ramp(-off, 0, 30) + 0.55 * tide, TIDE)
        return dataclasses.replace(self, image=np.clip(image, 0, 1).astype(np.float32))

    def write(self, path: Path) -> Path:
        """Save the page as a picture, and return where."""
        path.parent.mkdir(parents=True, exist_ok=True)
        save_image(np.clip(self.image, 0, 1), path, seed=self.sheet.seed)
        return path

    def _ragged(self, w: int, h: int) -> Self:
        """The page with what was left in the vat: short hairs of rag, a few of them dark, and specks."""
        rng = np.random.default_rng(self.sheet.seed + 5)
        many = round(w * h / 2600)
        middle, turn = rng.random((many, 2)) * (w, h), rng.uniform(0, np.pi, many)
        bow, reach = rng.normal(0, 0.5, many), rng.gamma(2.0, 5.0, many) + 1
        along = np.linspace(-1, 1, 5)
        hairs = []
        for at, a, b, r in zip(middle, turn, bow, reach, strict=True):
            way = a + b * along
            hairs.append(at + r * np.stack([along * np.cos(way), along * np.sin(way)], 1))
        pale, dark = hairs[: many * 5 // 6], hairs[many * 5 // 6 :]
        fine = Pen(width_px=1.0, vary=0.4, ink=0.9)
        light = 0.055 * self.density(pale, fine)[..., None]
        shade = 0.16 * self.density(dark, fine, seed=1) * self.noise(140, self.sheet.seed + 6)
        image = (self.image + (1 - self.image) * light) * _dyed(shade, TIDE * TOAST)
        return dataclasses.replace(self, image=image.astype(np.float32))

    def _mould(self, laid: float) -> np.ndarray:
        """What the wires and chains of a paper mould take from the light, as a share of it left."""
        x, y = self.grid()
        sway = 5 * (self.noise((900, 300), 91) - 0.5)
        wires = 0.5 + 0.5 * np.sin(2 * np.pi * (y + sway) / 9.0)
        chain = (x + 6 * (self.noise((500, 900), 92) - 0.5)) % 206 - 103
        patchy = 0.5 + 0.8 * self.noise(160, 93)
        dark = (
            0.019 * wires * patchy
            - 0.022 * np.exp(-((chain / 2.2) ** 2))
            + 0.016 * np.exp(-((chain / 12) ** 2))
        )
        return (1 - laid * dark)[..., None].astype(np.float32)

    def _foxing(self, seed: int) -> np.ndarray:
        """Small brown spots with a soft edge, in loose company."""
        rng, k = np.random.default_rng(seed), self.sheet.scale
        h, w = self.shape
        out = np.zeros((h, w), np.float32)
        homes = rng.random((6, 2)) * (h, w)
        for _ in range(max(round(h * w / k**2 / 48_000), 4)):
            home = homes[rng.integers(len(homes))]
            cy, cx = rng.random(2) * (h, w) if rng.random() < 0.6 else rng.normal(home, 190 * k)  # noqa: PLR2004
            r, strength = k * (1.1 + 6 * rng.random() ** 5), rng.uniform(0.12, 0.8)
            far = int(r * 4) + 2
            top, left = max(int(cy) - far, 0), max(int(cx) - far, 0)
            foot, right = min(int(cy) + far, h), min(int(cx) + far, w)
            if foot <= top or right <= left:
                continue
            row, column = np.mgrid[top:foot, left:right]
            d = np.hypot(row - cy, column - cx) / r
            spot = strength * (0.7 * np.exp(-((d / 0.8) ** 4)) + 0.3 * np.exp(-((d / 1.9) ** 2)))
            part = out[top:foot, left:right]
            np.maximum(part, spot, out=part)
        return out


def _dyed(amount: np.ndarray, colour: np.ndarray) -> np.ndarray:
    """What to multiply a picture by to stain it, by amount, towards a colour."""
    return 1 - np.clip(amount, 0, 1)[..., None] * (1 - colour)
