"""Five koi turning under lily pads, painted in one wet wash over masked paper.

A koi's markings are not edges but bleeds: the orange has run a little way into the white and
stopped in fingers. `charge` paints them so. Each patch is dropped on a wet fish as a few round
touches of the brush, and runs through the wet paint until the fish's outline or its own thinness
stops it. The weed in the water and the bronze on the pads are charged in the same way.

The white of the fish is bare paper. The pond is washed round them, dark where they and the
pads throw a shadow, and `resist` keeps the rings on the water as wax would: only the high
places of the paper take the candle, so they glitter. `salt` scattered on the wet water makes the
pale stars. The scales are a net drawn in each fish's own coordinates, along it and across it.

It takes `size=`, the picture's width in pixels. Run it with `uv run python examples/pictures/koi.py out/`;
it writes `out/koi.png`.
"""

import dataclasses
import math
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from painting_kit import Page, layer, paint_from_command

from pyntpot.ink import (
    PigmentLayer,
    WashOptions,
    blurred,
    brush_from_id,
    charge,
    filled,
    ink_lines,
    resist,
    salt,
    wash,
    wash_cells,
)

#: The picture's width in pixels, and its height as a share of it.
SIZE, HIGH = 1600, 1.3
SEED = 31
#: The bare margin round the pond, as a share of the width.
MARGIN = 0.035
#: How high the paper's noise must stand for weed to grow in the water and bronze to touch a pad,
#: and how much of a pixel a shape covers to have it.
WEEDY, BRONZED, HAS = 0.68, 0.66, 0.5
#: Half a koi's width along it, from the nose to the root of the tail, as shares of its widest.
ALONG = (0.00, 0.015, 0.05, 0.12, 0.24, 0.36, 0.50, 0.65, 0.80, 0.92, 1.00)
HALF = (0.05, 0.30, 0.54, 0.79, 0.97, 1.00, 0.93, 0.72, 0.46, 0.27, 0.22)
#: The widest a koi is, half across, as a share of its length; and the points its spine is held at.
STOUT, JOINTS = 0.118, 200
#: Where the scales begin and end along a koi, how many rows there are, and how many across.
SCALED, ROWS, ACROSS = (0.20, 0.95), 34, 6
#: The rings on the water: where each starts, and how far it has spread, as shares of the width.
RINGS = ((0.470, 0.330, 0.17), (0.235, 0.960, 0.12), (0.865, 1.120, 0.11))

type Patches = tuple[tuple[float, float, float, float], ...]


@dataclasses.dataclass(frozen=True)
class Koi:
    """One fish: where its nose is, where it is heading, and what colours it is.

    Attributes:
        nose: Its nose, as shares of the width.
        heading: The way it swims, in radians from the horizontal with y down.
        length: From the nose to the root of the tail, as a share of the width.
        bend: How far its body is turned by the tail, in radians.
        red, black: Its patches: how far along it, how far across from -1 to 1, and the reach
            of each along and across it.
        gold: Whether it is gold all over.
    """

    nose: tuple[float, float]
    heading: float
    length: float
    bend: float
    red: Patches = ()
    black: Patches = ()
    gold: bool = False

    def spine(self, size: int) -> np.ndarray:
        """Points from the nose to the root of the tail, in pixels."""
        s = np.linspace(0, 1, JOINTS)
        way = self.heading + self.bend * (s**1.5 - 0.35 * np.sin(np.pi * s))
        step = self.length * size / JOINTS
        back = np.stack([np.cumsum(np.cos(way)), np.cumsum(np.sin(way))], axis=1) * step
        return np.array(self.nose) * size - back

    def half(self, size: int) -> np.ndarray:
        """Half its width at each point of its spine, in pixels."""
        return np.interp(np.linspace(0, 1, JOINTS), ALONG, HALF) * STOUT * self.length * size


#: The shoal.
SHOAL = (
    Koi(
        (0.600, 0.150),
        -2.90,
        0.37,
        1.00,
        red=(
            (0.08, 0, 0.05, 0.6),
            (0.31, 0.1, 0.09, 1.1),
            (0.54, -0.2, 0.08, 1.0),
            (0.78, 0.1, 0.07, 1.2),
        ),
    ),
    Koi(
        (0.175, 0.700),
        1.95,
        0.42,
        0.85,
        red=((0.10, 0.1, 0.07, 0.8), (0.36, -0.1, 0.11, 1.0), (0.68, 0.2, 0.10, 1.1)),
        black=(
            (0.24, 0.6, 0.03, 0.3),
            (0.49, -0.6, 0.04, 0.5),
            (0.58, 0.4, 0.03, 0.3),
            (0.84, -0.2, 0.03, 0.6),
        ),
    ),
    Koi((0.560, 0.640), -0.55, 0.36, -0.75, gold=True),
    Koi(
        (0.835, 0.985),
        -0.95,
        0.40,
        0.95,
        black=(
            (0.05, 0.3, 0.04, 0.7),
            (0.27, -0.5, 0.06, 0.8),
            (0.51, 0.3, 0.06, 1.0),
            (0.74, -0.4, 0.05, 0.9),
            (0.94, 0.0, 0.04, 1.0),
        ),
        red=((0.14, -0.2, 0.05, 0.7), (0.39, 0.2, 0.06, 1.0), (0.63, -0.1, 0.06, 1.0)),
    ),
    Koi((0.395, 1.130), 0.40, 0.30, -0.60, red=((0.09, 0, 0.055, 0.55),)),
)
#: The pads: the middle, the radius, and which way the notch opens in radians.
PADS = (
    (0.180, 0.190, 0.122, 0.6),
    (0.335, 0.125, 0.074, 2.6),
    (0.895, 0.520, 0.092, 3.4),
    (0.835, 0.665, 0.060, 1.2),
    (0.110, 1.165, 0.092, 5.3),
    (0.620, 1.225, 0.082, 1.9),
)
#: The flower: its middle, the length of its outer petals, and the petals in each ring.
FLOWER, PETAL, PETALS = (0.262, 0.205), 0.082, (11, 9, 6)


@dataclasses.dataclass
class Shoal:
    """What the fish are made of, each a field over the whole page."""

    body: np.ndarray
    fins: np.ndarray
    shade: np.ndarray
    scales: np.ndarray
    red: np.ndarray
    black: np.ndarray
    gold: np.ndarray
    eyes: np.ndarray
    rays: list[np.ndarray]


def _fan(
    root: np.ndarray, way: float, long: float, spread: tuple[float, float]
) -> list[np.ndarray]:
    """The rays of a fin from its root: `spread` is how wide it opens and how much each ray curls."""
    opens, curl = spread
    q = np.linspace(0, 1, 9)
    rays = []
    for u in np.linspace(0, 1, 10):
        turn = way + opens * (u - 0.5) + curl * q**2
        reach = long * (0.70 + 0.30 * math.sin(math.pi * min(u * 1.1, 1))) * (1 - 0.28 * u) * q
        rays.append(np.c_[root[0] + reach * np.cos(turn), root[1] + reach * np.sin(turn)])
    return rays


def _fins(fish: Koi, size: int) -> list[list[np.ndarray]]:
    """Every fin's rays: two pairs at the sides, and the two halves of the tail."""
    spine, half, long = fish.spine(size), fish.half(size), fish.length * size
    back = np.gradient(spine, axis=0)
    back /= np.hypot(*back.T)[:, None]
    fans = []
    for side in (1, -1):
        across = np.c_[-back[:, 1], back[:, 0]] * side
        for at, reach, sweep, opens in ((0.25, 0.21, 0.95, 0.80), (0.57, 0.12, 0.70, 0.60)):
            n = round(at * (JOINTS - 1))
            way = math.atan2(back[n, 1], back[n, 0]) + side * sweep
            fans.append(
                _fan(
                    spine[n] + across[n] * half[n] * 0.75,
                    way,
                    reach * long,
                    (side * opens, side * 0.35),
                )
            )
        way = math.atan2(back[-1, 1], back[-1, 0]) + side * 0.20
        fans.append(_fan(spine[-4], way, 0.27 * long, (side * 0.62, side * 0.30)))
    return fans


def _own_place(
    fish: Koi, cover: np.ndarray
) -> tuple[tuple[np.ndarray, np.ndarray], np.ndarray, np.ndarray]:
    """The pixels a fish covers, how far along it each is from 0 to 1, and how far across, -1 to 1."""
    size = cover.shape[1]
    spine, half = fish.spine(size), fish.half(size)
    rows, columns = np.nonzero(cover)
    away = np.stack([columns, rows], axis=1)[:, None].astype(np.float32) - spine[None, ::4].astype(
        np.float32
    )
    n = (away**2).sum(axis=2).argmin(axis=1) * 4
    back = np.gradient(spine, axis=0)
    back /= np.hypot(*back.T)[:, None]
    off = np.stack([columns, rows], axis=1) - spine[n]
    along = (n + (off * back[n]).sum(axis=1) / (fish.length * size / JOINTS)) / (JOINTS - 1)
    across = (off[:, 1] * back[n, 0] - off[:, 0] * back[n, 1]) / half[n]
    return (rows, columns), along, across


def _net(along: np.ndarray, across: np.ndarray) -> np.ndarray:
    """The edges of the scales: rows of arcs, each row half a scale over from the one before it."""
    down = along * ROWS
    row = np.floor(down)
    over = (across * ACROSS / 2 + 0.5 * (row % 2)) % 1 - 0.5
    edge = np.exp(-(((down - row - (1 - 4 * over**2)) / 0.17) ** 2))
    shown = np.clip((along - SCALED[0]) * 20, 0, 1) * np.clip((SCALED[1] - along) * 20, 0, 1)
    return edge * shown * (1 - np.clip(np.abs(across), 0, 1) ** 4)


def _touches(patches: Patches, along: np.ndarray, across: np.ndarray) -> np.ndarray:
    """Where the brush touches a fish: a rough round for each patch."""
    here = np.zeros(along.shape, bool)
    for at, over, reach, wide in patches:
        rough = 1 + 0.25 * np.sin(9 * across + 20 * at)
        here |= ((along - at) / reach) ** 2 + ((across - over) / wide) ** 2 < rough
    return here


def _shoal(page: Page) -> Shoal:
    """Every fish, each worked out in its own coordinates and set down on the page."""
    size, h = page.sheet.w, page.sheet.h
    of = Shoal(*(np.zeros((h, size), np.float32) for _ in range(8)), rays=[])
    x, y = page.grid()
    for fish in SHOAL:
        spine, half = fish.spine(size), fish.half(size)
        back = np.gradient(spine, axis=0)
        across = np.c_[-back[:, 1], back[:, 0]] / np.hypot(*back.T)[:, None] * half[:, None]
        cover = filled([np.r_[spine + across, (spine - across)[::-1]]], w=size, h=h)
        fans = _fins(fish, size)
        fins = filled(
            [np.array([fan[0][0], *(ray[-1] for ray in fan)]) for fan in fans], w=size, h=h
        )
        of.body = np.maximum(of.body, cover)
        of.fins = np.maximum(of.fins, fins * (1 - cover))
        of.rays += [ray for fan in fans for ray in fan]
        at, along, over = _own_place(fish, cover)
        of.shade[at] = np.clip(0.04 + 0.62 * np.abs(over) ** 3, 0, 1)
        of.scales[at] = _net(along, over)
        of.red[at] = _touches(fish.red, along, over)
        of.black[at] = _touches(fish.black, along, over)
        of.gold[at] = float(fish.gold)
        for side in (1, -1):
            eye = spine[14] + across[14] * side * 0.80
            of.eyes = np.maximum(
                of.eyes, np.clip(0.0036 * size - np.hypot(x - eye[0], y - eye[1]) + 0.5, 0, 1)
            )
    return of


def _pads(page: Page) -> tuple[np.ndarray, list[np.ndarray]]:
    """The lily pads as one mask, and their veins."""
    size = page.sheet.w
    edges, veins = [], []
    for n, (x, y, r, notch) in enumerate(PADS):
        turn = np.linspace(notch + 0.17, notch + 2 * math.pi - 0.17, 150)
        out = r * (1 + 0.022 * np.sin(turn * 9 + n))
        middle = np.array([x, y])
        inmost = middle + 0.12 * r * np.array([math.cos(notch), math.sin(notch)])
        rim = middle + out[:, None] * np.c_[np.cos(turn), np.sin(turn)]
        edges.append(np.r_[[inmost], rim] * size)
        q = np.linspace(0.08, 0.90, 9)[:, None]
        for a in np.linspace(notch + 0.36, notch + 2 * math.pi - 0.36, 14):
            bent = a + 0.10 * q**2
            veins.append((middle + q * r * np.c_[np.cos(bent), np.sin(bent)]) * size)
    return filled(edges, w=size, h=page.sheet.h), veins


def _flower(page: Page) -> tuple[np.ndarray, np.ndarray]:
    """The water lily as labels, the outer ring of petals first, and the rose each is painted with."""
    size, h = page.sheet.w, page.sheet.h
    labels, rose = np.zeros((h, size), int), []
    s = np.linspace(0, 1, 24)
    half = 0.19 * np.sin(math.pi * s**0.8) ** 0.8
    for ring, petals in enumerate(PETALS):
        long = PETAL * (1 - 0.24 * ring)
        for turn in np.arange(petals) * 2 * math.pi / petals + 0.4 * ring:
            c, d = math.cos(turn), math.sin(turn)
            u, v = np.r_[s, s[::-1]] * long, np.r_[half, -half[::-1]] * long
            petal = np.c_[u * c - v * d, u * d + v * c] + FLOWER
            rose.append(0.16 + 0.10 * ring + 0.05 * (len(rose) % 2))
            labels[filled([petal * size], w=size, h=h) > HAS] = len(rose)
    return labels, np.array(rose)


def _pond(page: Page, clear: np.ndarray, over: np.ndarray) -> list[PigmentLayer]:
    """The water: washed round what is `clear`, dark in the shadow of what is `over` it."""
    size, sheet = page.sheet.w, page.sheet
    k = size / SIZE
    x, y = page.grid()
    fall = blurred(np.roll(over, (round(0.030 * size), round(0.019 * size)), (0, 1)), 0.009 * size)
    deep = np.clip(0.36 + 0.42 * (sheet.noise(560 * k, 3) - 0.45) + 0.58 * fall, 0, 1)
    rings = np.zeros_like(x)
    for rx, ry, reach in RINGS:
        out = np.hypot(x - rx * size, (y - ry * size) * 1.12) / size
        waves = (
            np.clip(np.sin(out * 2 * math.pi / 0.030 + 1.2 * sheet.noise(120 * k, 2)), 0, 1) ** 5
        )
        rings = np.maximum(rings, waves * np.clip(1 - out / reach, 0, 1) ** 0.7)
    options = WashOptions(rim_px=9 * k, gran=0.22, uneven=0.18)
    weed = charge(
        (sheet.noise(230 * k, 3) > WEEDY) * clear, sheet, reach_px=80 * k, wet=clear, seed=8
    )

    def water(body: np.ndarray, pool: float, seed: int) -> np.ndarray:
        dens = wash(clear, sheet, body=body, pool=pool, options=options)
        dens = salt(dens, sheet, count=110, size_px=15 * k, seed=seed, lift=0.7)
        return resist(dens, rings, sheet, grip=0.55)

    return [
        layer(water(np.clip(1.15 * deep, 0, 1), 0.22, 5), "cerulean"),
        layer(water(np.clip(1.35 * deep - 0.26, 0, 1), 0.20, 5), "indigo"),
        layer(water(0.50 * deep, 0.10, 5), "sap_green"),
        layer(0.40 * weed * clear, "sap_green"),
    ]


def _fish(page: Page, of: Shoal, shown: np.ndarray) -> list[PigmentLayer]:
    """The shoal's colours, where it is `shown`: patches run in wet, then shading, scales and fins."""
    k, sheet = page.sheet.w / SIZE, page.sheet
    red = charge(of.red, sheet, reach_px=16 * k, wet=of.body, seed=3) * of.body * shown
    black = charge(of.black, sheet, reach_px=20 * k, wet=of.body, seed=4) * of.body * shown
    edge = wash(
        np.maximum(of.body, of.fins), sheet, body=0.03, pool=0.26, options=WashOptions(rim_px=7 * k)
    )
    rays = ink_lines(of.rays, brush_from_id("MAJ6-e", 1.5 * k)[0], sheet, seed=SEED)
    round_ = of.shade * shown
    return [
        layer(edge * shown, "paynes_grey"),
        layer(0.50 * round_, "paynes_grey"),
        layer(0.20 * of.fins * shown, "cerulean"),
        layer(0.92 * of.gold * shown, "yellow_ochre"),
        layer((0.10 + 0.9 * of.shade) * of.gold * shown, "raw_sienna"),
        layer(red, "raw_sienna"),
        layer(0.62 * red, "quinacridone_rose"),
        layer(0.80 * red * (0.30 + of.shade), "raw_sienna"),
        layer(0.90 * black, "indigo"),
        layer(0.80 * black, "indigo"),
        layer(0.36 * of.scales * shown, "perylene_maroon"),
        layer(0.50 * rays * shown, "paynes_grey"),
        layer(of.eyes * shown, "indigo"),
    ]


def _leaves(page: Page, pads: np.ndarray, veins: Sequence[np.ndarray]) -> list[PigmentLayer]:
    """The pads: green, bronzed in places while wet, with their veins kept pale by wax."""
    k, sheet = page.sheet.w / SIZE, page.sheet
    lines = ink_lines(
        veins,
        brush_from_id("MAJ6-e", 3.0 * k)[0],
        sheet,
        seed=7,
        widths=[np.array([1.2, 0.25])] * len(veins),
    )
    body = np.clip(0.72 + 0.6 * (sheet.noise(110 * k, 2) - 0.5), 0, 1)
    options = WashOptions(rim_px=8 * k, gran=0.30, uneven=0.3)
    green = wash(pads, sheet, body=body, pool=0.35, options=options)
    bronze = charge(
        (sheet.noise(80 * k, 2) > BRONZED) * pads, sheet, reach_px=42 * k, wet=pads, seed=2
    )
    kept = 0.75 * np.clip(lines, 0, 1)
    return [
        layer(resist(green, kept, sheet), "sap_green"),
        layer(
            resist(0.50 * wash(pads, sheet, body=1.0, pool=0.0, options=options), kept, sheet),
            "yellow_ochre",
        ),
        layer(resist(0.45 * bronze * pads, kept, sheet), "burnt_sienna"),
    ]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the pond into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `koi.png`.
    """
    k = size / SIZE
    h = round(HIGH * size)
    page = Page.blank(size, h, seed=SEED, wet_share=0.35)
    margin = MARGIN * size
    pond = page.panel(margin, margin, size - margin, h - margin)
    of = _shoal(page)
    pads, veins = _pads(page)
    petals, rose = _flower(page)
    flower = (petals > 0).astype(np.float32)
    pads = pads * (1 - flower)
    fish = np.maximum(of.body, of.fins)
    covered = np.maximum(pads, flower)
    layers = _pond(page, pond * (1 - np.maximum(fish, covered)), np.maximum(fish, covered))
    layers += _fish(page, of, pond * (1 - covered))
    layers += _leaves(page, pads * pond, veins)
    options = WashOptions(wobble=0.8, dry=0.5, rim_px=7 * k, gran=0.15, uneven=0.1)
    pink = wash_cells(
        petals, page.sheet, body=rose, pool_share=1.6, gap_px=1.2 * k, options=options
    )[0]
    x, y = page.grid()
    heart = np.exp(-((np.hypot(x - FLOWER[0] * size, y - FLOWER[1] * size) / (0.016 * size)) ** 2))
    layers += [layer(pink, "quinacridone_rose"), layer(0.95 * heart * flower, "yellow_ochre")]
    return page.glaze(layers).write(out_dir / "koi.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
