"""An alphabet in which every letter is painted a different way.

`Hand.cover` fills a letter as a mask, and a mask is all a wash needs. So each of the twenty-six
is a small demonstration of one thing the library does: a graded wash, a colour charged into
another, salt, wax, masking fluid, hatching, blooms, pigments coming apart as they dry. The word
under each letter says which, and the function that paints it is a few lines long.

Each letter is painted on a sheet of its own, cut from the page. Read `LETTERS` for the order,
then any one function for how it is done.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/alphabet.py out/`; it writes `out/alphabet.png`.
"""

import dataclasses
import math
from collections.abc import Callable
from pathlib import Path

import numpy as np
from painting_kit import Page, depth, layer, paint_from_command

from pyntpot.ink import (
    Blooms,
    Colour,
    Flow,
    Glow,
    PenCasing,
    PigmentLayer,
    Shadow,
    Sheet,
    WashOptions,
    blurred,
    brush_from_id,
    charge,
    glow,
    hatch,
    ink_lines,
    pen_casing,
    ramp,
    resist,
    salt,
    shadow,
    spatter,
    wash,
    wash_cells,
)
from pyntpot.letters import FaceStyle, Hand, HandStyle, Setting

#: The picture's width in pixels, and its height as a share of it.
SIZE, HIGH = 2000, 1.27
SEED = 4
#: How many letters stand in a row, and the margin and a cell's height as shares of the width.
ACROSS, MARGIN, ROW = 5, 0.05, 0.198
#: A letter's type size as a share of a cell, and how far its strokes are fattened.
TYPE, FAT = 1.08, 0.032
#: How much of a pixel a letter covers to have it, and where its outline is.
HAS, INSIDE = 0.5, 0.93
#: The radius of a drop charged into a wash, as a share of a cell.
DROP = 0.020
#: The title's type size, as a share of the width.
TITLE = 0.092


@dataclasses.dataclass(frozen=True)
class Cell:
    """One letter's piece of the page: its paper, its mask and its own coordinates.

    Attributes:
        page: The piece of the page, a page itself.
        mask: The letter, a coverage mask.
        x, y: Each pixel's place in the cell, 0 to 1.
        k: Pixels per pixel of the full-size picture.
        rng: The letter's own random numbers.
    """

    page: Page
    mask: np.ndarray
    x: np.ndarray
    y: np.ndarray
    k: float
    rng: np.random.Generator

    @property
    def sheet(self) -> Sheet:
        """The cell's paper."""
        return self.page.sheet

    def wash(self, body: float | np.ndarray, pool: float = 0.25, **options: object) -> np.ndarray:
        """The letter as a wash, its rim in proportion to the picture."""
        plain = WashOptions(rim_px=9 * self.k, gran=0.22, uneven=0.2)
        return wash(
            self.mask,
            self.sheet,
            body=body,
            pool=pool,
            options=dataclasses.replace(plain, **options),
        )

    def lines(
        self, tone: np.ndarray, angle: float | np.ndarray, *, nib_px: float, seed: int = 0
    ) -> np.ndarray:
        """A tone as strokes of the pen."""
        apart = (3.3 * self.k, 12 * self.k)
        strokes = hatch(tone, angle=angle, spacing_px=apart, length_px=80 * self.k, seed=seed)
        return ink_lines(
            strokes, brush_from_id("MAJ6-e", nib_px * self.k)[0], self.sheet, seed=seed
        )

    def nearest(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """Which of some points each pixel is nearest, from 1."""
        away = np.full(self.x.shape, np.inf)
        which = np.zeros(self.x.shape, int)
        for n, (px, py) in enumerate(zip(x, y, strict=True), 1):
            here = (self.x - px) ** 2 + (self.y - py) ** 2
            which[here < away] = n
            away = np.minimum(away, here)
        return which


def flat(c: Cell) -> Page:
    """One even wash, with the pool at its edge."""
    return c.page.glaze([layer(c.wash(0.62, 0.38), "quinacridone_rose")])


def graded(c: Cell) -> Page:
    """A wash let down with water from the top to the foot."""
    fall = ramp(c.y, 0.10, 0.88)
    return c.page.glaze([layer(c.wash(1.0 - 0.9 * fall, 0.18), "ultramarine")])


def charged(c: Cell) -> Page:
    """Two colours touched into a third while it is wet."""
    drops = np.zeros((2, *c.x.shape), np.float32)
    for n in range(26):
        x, y = c.rng.uniform(0.15, 0.85, 2)
        drops[n % 2] += np.hypot(c.x - x, c.y - y) < DROP
    drops = np.clip(drops, 0, 1)
    blue = charge(drops[0], c.sheet, reach_px=46 * c.k, wet=c.mask, seed=0) * c.mask
    red = charge(drops[1], c.sheet, reach_px=46 * c.k, wet=c.mask, seed=1) * c.mask
    ground = c.wash(0.75, 0.15)
    return c.page.glaze(
        [
            layer(ground, "yellow_ochre"),
            layer(0.9 * blue, "ultramarine"),
            layer(0.8 * red, "quinacridone_rose"),
        ]
    )


def cells(c: Cell) -> Page:
    """A mosaic painted in one pass, each piece with its own pooled edge."""
    labels = c.nearest(*c.rng.uniform(0.0, 1.0, (2, 230))) * (c.mask > HAS)
    body = c.rng.dirichlet((0.35, 0.35, 0.35), 230) * 0.85
    options = WashOptions(wobble=0.8, dry=0.4, rim_px=5 * c.k, gran=0.18, uneven=0.1)
    inks = wash_cells(labels, c.sheet, body=body, pool_share=0.5, gap_px=1.6 * c.k, options=options)
    names = ("cerulean", "yellow_ochre", "perylene_maroon")
    return c.page.glaze([layer(d, n) for d, n in zip(inks, names, strict=True)])


def hatched(c: Cell) -> Page:
    """Pen strokes that follow the letter, closer where it turns from the light."""
    tone = np.clip(0.25 + 0.75 * ramp(c.x + c.y, 0.5, 1.5), 0, 1) * c.mask
    return c.page.glaze([layer(c.lines(tone, -0.9, nib_px=1.7), "indigo")])


def salted(c: Cell) -> Page:
    """Salt dropped on the wash, which drinks it into stars."""
    dens = salt(c.wash(0.85, 0.2), c.sheet, count=46, size_px=15 * c.k, seed=2, lift=0.95)
    return c.page.glaze([layer(dens, "ultramarine"), layer(0.35 * dens, "sap_green")])


def masked(c: Cell) -> Page:
    """Bands kept white by masking fluid, washed over and rubbed off."""
    bands = ramp(np.sin((c.x * 0.6 + c.y) * 2 * math.pi * 8.5), 0.25, 0.45)
    return c.page.glaze([layer(resist(c.wash(0.85, 0.3), bands, c.sheet), "burnt_sienna")])


def waxed(c: Cell) -> Page:
    """A candle rubbed across, which catches only the high places of the paper."""
    bands = ramp(np.sin((c.x - 0.35 * c.y) * 2 * math.pi * 5.5), 0.0, 0.5)
    return c.page.glaze([layer(resist(c.wash(0.95, 0.2), bands, c.sheet, grip=0.56), "sap_green")])


def flicked(c: Cell) -> Page:
    """Paint flicked from the brush over a stencil."""
    h, w = c.x.shape
    page = c.page
    inside = ramp(np.minimum(np.minimum(c.x, 1 - c.x), np.minimum(c.y, 1 - c.y)), 0.06, 0.12)
    for n, ink in enumerate(("quinacridone_rose", "ultramarine", "yellow_ochre")):
        drops = spatter(
            w=w, h=h, count=130, size_px=(1.8 * c.k, 13 * c.k), seed=n, at=c.mask + 0.012 * inside
        )
        page = page.glaze(
            [
                layer(
                    wash(
                        drops,
                        c.sheet,
                        body=0.75,
                        pool=0.3,
                        options=WashOptions(wobble=1, dry=0.5, rim_px=4 * c.k),
                    ),
                    ink,
                )
            ]
        )
    return page


def bloomed(c: Cell) -> Page:
    """Water dropped into a drying wash, which pushes the pigment out to a crimped edge."""
    blooms = Blooms(seed=5, count=9, radius_frac=0.20, lift=0.80, warp=0.30)
    return c.page.glaze([layer(c.wash(0.70, 0.2, blooms=blooms), "perylene_maroon")])


def glowing(c: Cell) -> Page:
    """A dark ground lifted round the letter."""
    ground = _tile(c)
    lit = c.page.glaze([layer(0.95 * ground, "indigo"), layer(0.6 * ground, "ultramarine")])
    effect = Glow(spread_px=4 * c.k, blur_px=26 * c.k, strength=0.95)
    image = glow(lit.image, c.mask, effect, paper=c.page.image)
    share = c.mask[..., None]
    lit = dataclasses.replace(
        c.page, image=(image * (1 - share) + c.page.image * share).astype(np.float32)
    )
    return lit.glaze([layer(c.wash(0.75, 0.2), "yellow_ochre")])


def lifted(c: Cell) -> Page:
    """Strokes of clear water and a rag, which take the colour off again."""
    streaks = np.clip(1.5 * c.sheet.noise(30 * c.k, 2) - 0.30, 0, 1) * ramp(
        np.sin((c.y - 0.2 * c.x) * 2 * math.pi * 4), -0.4, 0.9
    )
    return c.page.glaze([layer(c.wash(np.clip(0.95 - 0.95 * streaks, 0, 1), 0.2), "cerulean")])


def grained(c: Cell) -> Page:
    """A heavy pigment that settles in the hollows of the paper."""
    dens = c.wash(0.70, 0.2, gran=1.0, gran_gamma=1.6, uneven=0.5)
    return c.page.glaze([layer(dens, "burnt_sienna"), layer(0.5 * dens, "ultramarine")])


def negative(c: Cell) -> Page:
    """The letter left alone, and the ground painted round it."""
    ground = _tile(c) * (1 - c.mask)
    options = WashOptions(rim_px=9 * c.k, gran=0.3, uneven=0.5)
    dens = wash(ground, c.sheet, body=0.75, pool=0.3, options=options)
    return c.page.glaze([layer(dens, "sap_green"), layer(0.45 * dens, "cerulean")])


def ringed(c: Cell) -> Page:
    """Bands laid one inside another from the edge in."""
    h, w = c.x.shape
    edge = np.argwhere((c.mask > HAS) & (blurred(c.mask, 1) < INSIDE))[::3, ::-1]
    labels = (depth(edge, w, h) / (6.5 * c.k)).astype(int) % 5 + 1
    body = np.array([[0.9, 0.0], [0.15, 0.15], [0.1, 0.75], [0.0, 0.3], [0.6, 0.3]])
    options = WashOptions(wobble=0.6, dry=0.3, rim_px=3 * c.k, gran=0.18, uneven=0.1)
    inks = wash_cells(labels * (c.mask > HAS), c.sheet, body=body, pool_share=0.3, options=options)
    return c.page.glaze([layer(inks[0], "perylene_maroon"), layer(inks[1], "yellow_ochre")])


def cased(c: Cell) -> Page:
    """The wash knocked back to paper round the letter, between two ink lines."""
    ground = c.page.glaze([layer(0.5 * _tile(c), "yellow_ochre")])
    image, edges = pen_casing(
        ground.image, c.mask, PenCasing(width_px=9 * c.k, edge_px=2.6 * c.k), paper=c.page.image
    )
    ground = dataclasses.replace(ground, image=image)
    return ground.glaze([layer(edges, "indigo"), layer(c.wash(0.75, 0.3), "quinacridone_rose")])


def parted(c: Cell) -> Page:
    """Two pigments that come apart as they dry: one sinks into the tooth, one floats over it."""
    tooth = ramp(0.55 * c.sheet.noise(20 * c.k, 3) + 0.45 * c.sheet.paper, 0.40, 0.62)
    dens = c.wash(0.80, 0.15, gran=0.1)
    return c.page.glaze(
        [layer(dens * tooth, "ultramarine"), layer(0.85 * dens * (1 - tooth), "raw_sienna")]
    )


def rainbow(c: Cell) -> Page:
    """Several colours run into each other along one wash."""
    turn = (c.x + c.y) * math.pi
    names = ("quinacridone_rose", "yellow_ochre", "cerulean", "ultramarine")
    bodies = [0.85 * np.clip(np.cos(turn - n * math.pi / 1.9), 0, 1) for n in range(len(names))]
    return c.page.glaze([layer(c.wash(b, 0.0), n) for b, n in zip(bodies, names, strict=True)])


def dry(c: Cell) -> Page:
    """A nearly dry brush, which skips over the hollows."""
    drag = 0.45 * c.sheet.paper + 0.55 * _streaks(c)
    return c.page.glaze([layer(c.mask * ramp(drag, 0.40, 0.58) * 0.95, "indigo")])


def tiled(c: Cell) -> Page:
    """Diamonds in two colours, each a wash of its own."""
    u, v = np.floor((c.x + c.y) * 11), np.floor((c.x - c.y + 2) * 11)
    labels = ((u * 40 + v).astype(int) + 1) * (c.mask > HAS)
    n = labels.max()
    turn = np.arange(n)
    body = np.where(
        ((turn // 40 + turn % 40) % 2 == 0)[:, None], (0.75, 0.0), (0.0, 0.75)
    ) * c.rng.uniform(0.6, 1.1, (n, 1))
    options = WashOptions(wobble=0.5, dry=0.3, rim_px=5 * c.k, gran=0.18, uneven=0.1)
    inks = wash_cells(labels, c.sheet, body=body, pool_share=0.5, gap_px=1.8 * c.k, options=options)
    return c.page.glaze([layer(inks[0], "quinacridone_rose"), layer(inks[1], "burnt_sienna")])


def pooled(c: Cell) -> Page:
    """A very wet wash that carries nearly all its pigment out to the rim."""
    dens = c.wash(0.16, 1.0, flow=Flow(exp=0.3, ref_frac=0.10, frac=0.55), rim_px=16 * c.k)
    return c.page.glaze([layer(dens, "ultramarine")])


def crossed(c: Cell) -> Page:
    """Two sets of strokes, the second only where it is darkest."""
    tone = (0.20 + 0.80 * ramp(1.2 - c.y + 0.3 * c.x, 0.3, 1.1)) * c.mask
    first = c.lines(tone, 0.78, nib_px=1.7)
    second = c.lines(np.clip(1.5 * tone - 0.5, 0, 1), -0.78, nib_px=1.7, seed=1)
    return c.page.glaze([layer(np.maximum(first, second), "perylene_maroon")])


def bled(c: Cell) -> Page:
    """Paint on damp paper, which creeps out past the edge it was given."""
    halo = wash(np.clip(blurred(c.mask, 11 * c.k) * 1.6, 0, 1), c.sheet, body=0.5, pool=0.0)
    crept = charge(c.mask * (c.sheet.noise(24 * c.k, 2) > HAS), c.sheet, reach_px=34 * c.k, seed=6)
    return c.page.glaze(
        [
            layer(0.35 * halo, "cerulean"),
            layer(0.75 * crept, "cerulean"),
            layer(0.6 * c.mask * crept, "indigo"),
        ]
    )


def stippled(c: Cell) -> Page:
    """Dots of the pen, closer where it is darker."""
    h, w = c.x.shape
    tone = (0.05 + ramp(c.y + 0.25 * np.sin(c.x * 6), 0.15, 1.0) ** 1.6) * c.mask
    dots = spatter(w=w, h=h, count=3600, size_px=(1.3 * c.k, 2.6 * c.k), seed=3, at=tone)
    return c.page.glaze([layer(0.95 * dots, "indigo")])


def glazed(c: Cell) -> Page:
    """Three clear washes, each laid when the last is dry."""
    page, step = c.page, round(15 * c.k)
    for ink, down, over in (
        ("yellow_ochre", -1, -1),
        ("quinacridone_rose", 0, 1),
        ("cerulean", 1, -1),
    ):
        moved = np.roll(c.mask, (down * step, over * step), axis=(0, 1))
        options = WashOptions(rim_px=8 * c.k, gran=0.2)
        page = page.glaze([layer(wash(moved, c.sheet, body=0.62, pool=0.25, options=options), ink)])
    return page


def shadowed(c: Cell) -> Page:
    """The letter standing off the page, with the light from the north-west."""
    effect = Shadow(offset_px=15 * c.k, blur_px=7 * c.k, strength=0.75, colour=Colour("#3b4452"))
    image = shadow(c.page.image, c.mask, effect, azimuth_deg=315)
    return dataclasses.replace(c.page, image=image).glaze([layer(c.wash(0.80, 0.3), "raw_sienna")])


def _tile(c: Cell) -> np.ndarray:
    """A rough-edged square of ground."""
    ragged = 0.012 * (c.sheet.noise(26 * c.k, 2) - 0.5)
    inside = np.minimum(np.minimum(c.x, 1 - c.x), np.minimum(c.y, 1 - c.y)) + ragged
    return ramp(inside, 0.030, 0.038)


def _streaks(c: Cell) -> np.ndarray:
    """The hairs of a brush pulled across the cell, 0 to 1."""
    hairs = c.rng.uniform(0, 1, 120)
    return np.interp((c.y + 0.10 * np.sin(c.x * 3)) * 80, np.arange(120), hairs).astype(np.float32)


#: Every letter, how it is painted, and what that is called.
LETTERS: tuple[tuple[str, Callable[[Cell], Page], str], ...] = (
    ("A", flat, "flat wash"),
    ("B", graded, "graded"),
    ("C", charged, "charged"),
    ("D", cells, "mosaic"),
    ("E", hatched, "hatched"),
    ("F", salted, "salt"),
    ("G", masked, "masking fluid"),
    ("H", waxed, "wax"),
    ("I", flicked, "spatter"),
    ("J", bloomed, "blooms"),
    ("K", glowing, "glow"),
    ("L", lifted, "lifted out"),
    ("M", grained, "granulating"),
    ("N", negative, "negative"),
    ("O", ringed, "banded"),
    ("P", cased, "cased"),
    ("Q", parted, "separating"),
    ("R", rainbow, "variegated"),
    ("S", dry, "dry brush"),
    ("T", tiled, "tiled"),
    ("U", pooled, "pooled"),
    ("V", crossed, "crosshatched"),
    ("W", bled, "wet in wet"),
    ("X", stippled, "stippled"),
    ("Y", glazed, "glazed"),
    ("Z", shadowed, "cast shadow"),
)


def _letter(letter: str, w: int, h: int) -> np.ndarray:
    """One letter filled and fattened, in the middle of its cell."""
    hand = Hand(FaceStyle(), HandStyle())
    px = TYPE * h
    setting = Setting(letter, px, anchor=(w / 2, 0.84 * h), align="middle")
    cover = hand.cover(setting, hand.generator(SEED), w=w, h=h)
    fat = ramp(blurred(cover, FAT * h), 0.06, 0.12)
    rows, columns = np.nonzero(fat > 0)
    middle = (
        h // 2 - (rows.min() + rows.max()) // 2,
        w // 2 - (columns.min() + columns.max()) // 2,
    )
    return np.roll(fat, middle, axis=(0, 1))


def _title(page: Page, left: float) -> list[PigmentLayer]:
    """The title beside the last letter, filled as the letters are."""
    size, sheet = page.sheet.w, page.sheet
    hand = Hand(FaceStyle(), HandStyle())
    rng = hand.generator(SEED)
    cover = np.zeros((sheet.h, sheet.w), np.float32)
    for line, down in (("Twenty-six ways", 1.106), ("to paint a letter", 1.202)):
        setting = Setting(line, TITLE * size, anchor=(left, down * size), tracking=0.02)
        cover = np.maximum(cover, hand.cover(setting, rng, w=sheet.w, h=sheet.h))
    options = WashOptions(wobble=1.0, dry=0.6, rim_px=0.003 * size, gran=0.2)
    return [layer(wash(cover, sheet, body=0.85, pool=0.2, options=options), "indigo")]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the alphabet into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `alphabet.png`.
    """
    k = size / SIZE
    page = Page.blank(size, round(HIGH * size), seed=SEED, wet_share=0.35)
    image = page.image.copy()
    wide = (1 - 2 * MARGIN) / ACROSS * size
    side = round(0.163 * size)
    words = []
    for n, (letter, paint, about) in enumerate(LETTERS):
        left = round(MARGIN * size + (n % ACROSS + 0.5) * wide - side / 2)
        top = round(0.045 * size + n // ACROSS * ROW * size)
        here = np.s_[top : top + side, left : left + side]
        sheet = Sheet(w=side, h=side, gran_px=4.0, seed=SEED + n, fibre=0.25)
        sheet.wet *= 0.4
        y, x = np.mgrid[0:side, 0:side].astype(np.float32) / side
        piece = Page(sheet, page.style, page.image[here])
        cell = Cell(piece, _letter(letter, side, side), x, y, k, np.random.default_rng(n))
        image[here] = paint(cell).image
        words.append(
            Setting(
                about,
                25 * k,
                anchor=(left + side / 2, top + side + 0.019 * size),
                align="middle",
                tracking=0.03,
            )
        )
    page = dataclasses.replace(page, image=image)
    page = page.letter(words, pen_px=1.6 * k).glaze(_title(page, MARGIN * size + 1.18 * wide))
    return page.write(out_dir / "alphabet.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
