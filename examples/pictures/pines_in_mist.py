"""Pines in mist, after Hasegawa Tohaku's screens of about 1595: a pair of six-fold screens.

The right screen is above and the left one below. The trees come from
`pines_kit.py`, and where they stand is not where his do. The far ones are laid first, on damp paper,
so they are soft; the near ones are dry and fierce over them. Mist is not painted. It is a field that
says how much of each tree is left out, so a trunk stops in the air and a far tree is a few strokes.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/pines_in_mist.py out/`; it writes `out/pines-in-mist.png`.
"""

from pathlib import Path

import numpy as np
from ink_page_kit import InkPage, seal
from painting_kit import blurred, paint_from_command, ramp
from pines_kit import Air, Pine, pine_strokes

from pyntpot.ink import BrushStroke, Dip, Tuft, rgb

#: The picture's width; the two screens on their ground; and one screen; in pixels.
SIZE = 3600
FULL = (3600, 3290)
SCREEN = (3480, 1540)
LEFT, TOP = 60, (60, 1690)
FOLDS = 6
#: The lacquer of the frame, and how wide the strip of gold inside it is.
LACQUER = (0.17, 0.09, 0.08)
STRIP = 26
#: A tree farther than this was painted on damp paper.
SOFT = 0.2
#: Where a bank of mist all but hides a far tree on each screen, and how wide it is.
LOST = ((1960, 960, 300), (2080, 900, 300))
SEED = 95

#: Where the pines stand on each screen: an arrangement of our own.
RIGHT_SCREEN = (
    Pine((520, 1190), (585, 640), 170, 5, 0.03, 70),
    Pine((890, 1340), (840, 330), 270, 7, 0.22, 90),
    Pine((1175, 1290), (1255, 120), 240, 7, 0.06, 86),
    Pine((1395, 1395), (1370, 470), 260, 8, 0.42, 92),
    Pine((1500, 1415), (1500, 700), 200, 6, 0.52, 88),
    Pine((1590, 1440), (1655, 300), 330, 11, 1.00, 100),
    Pine((1690, 1400), (1810, 610), 230, 6, 0.32, 90),
    Pine((1930, 1330), (2010, 500), 260, 6, 0.10, 86),
    Pine((2890, 1040), (2965, 500), 210, 5, 0.02, 74),
)
LEFT_SCREEN = (
    Pine((770, 1040), (690, 610), 190, 5, 0.02, 70),
    Pine((2210, 1250), (2050, 430), 270, 6, 0.08, 86),
    Pine((3070, 1470), (2690, 320), 340, 11, 0.95, 100),
    Pine((3270, 1500), (2985, 720), 280, 8, 0.42, 92),
    Pine((3500, 1330), (3310, 180), 240, 7, 0.07, 86),
)


def screen(pines: tuple[Pine, ...], number: int, scale: float) -> InkPage:
    """One screen: its trees, the far ones first and softest, and the damp air among them."""
    page = InkPage.blank(SCREEN, scale, seed=SEED + number, tint="#e0cfae")
    page.soot = "oil_soot"
    air = Air.over(page, number)
    page.lay(ground(pines, number))
    far = [pine for pine in pines if pine.near < SOFT]
    page.lay([stroke for pine in far for stroke in pine_strokes(pine, air)])
    # The far trees went on while the paper was damp, so their edges have run, and the mist that
    # lies across them takes one all but away.
    page.ink = 0.35 * page.ink + 0.65 * blurred(page.ink, 7 * scale)
    page.ink = 0.78 * page.ink * (1 - 0.85 * bank(page, LOST[number]))
    # The air round the trees is damp too: the thinnest of washes, and none where the mist is.
    near = sorted((pine for pine in pines if pine.near >= SOFT), key=lambda one: one.near)
    under = page.ink
    page.ink = np.zeros_like(under)
    page.lay([stroke for pine in near for stroke in pine_strokes(pine, air)])
    drift = ramp(page.sheet.noise(260.0, 3, np.random.default_rng([SEED, number, 1])), 0.3, 0.75)
    damp = blurred(np.maximum(page.ink, under), 110 * scale) * 0.30 * drift
    damp *= 1 - 0.8 * air.field
    page.ink = 1 - (1 - page.ink) * (1 - under) * (1 - damp)
    return page


def bank(page: InkPage, at: tuple[float, float, float]) -> np.ndarray:
    """A bank of mist about a place, `at`'s x and y, as far across as its third: 1 at its middle."""
    x, y, wide = (value * page.sheet.scale for value in at)
    down, along = np.mgrid[0 : page.sheet.h, 0 : page.sheet.w].astype(np.float32)
    return np.exp(-(((along - x) / wide) ** 2) - ((down - y) / (0.7 * wide)) ** 2)


def ground(pines: tuple[Pine, ...], number: int) -> list[BrushStroke]:
    """The ground under the near trees: a few level pulls of a wide brush with almost no ink in it."""
    rng = np.random.default_rng([SEED, number, 2])
    strokes = []
    for pine in pines:
        for _ in range(9 if pine.near > SOFT else 0):
            x = pine.foot[0] + rng.normal(0, 330)
            y = pine.foot[1] + rng.normal(8, 34)
            long = rng.uniform(260, 760)
            rise = rng.normal(0, 7, 3)
            strokes.append(
                BrushStroke(
                    points=np.array(
                        [(x + long * (t - 0.5), y + rise[k]) for k, t in enumerate((0, 0.5, 1))]
                    ),
                    tuft=Tuft(width_px=rng.uniform(24, 60), length=0.7, split=0.7, grain=0.4),
                    dip=Dip(ink=rng.uniform(0.02, 0.055), wet=rng.uniform(0.4, 0.8), carry=14),
                    press=((0, 0.2), (0.4, 1.0), (1, 0.1)),
                    speed=0.5,
                    seed=int(rng.integers(1 << 30)),
                )
            )
    return strokes


def folded(image: np.ndarray, scale: float, number: int) -> np.ndarray:
    """A painted screen with its folds: each panel takes the light a little otherwise."""
    rng = np.random.default_rng([SEED, number])
    h, w = image.shape[:2]
    x = np.arange(w, dtype=np.float32) / w * FOLDS
    panel, within = np.floor(x).astype(int), x % 1
    leans = np.where(panel % 2 == 0, 1.0, -1.0)
    shade = 1 + 0.016 * leans * (1 - 2 * within) + rng.normal(0, 0.007, FOLDS + 1)[panel]
    near = np.minimum(within, 1 - within) / FOLDS * w / scale
    outer = np.minimum(x, FOLDS - x) < 0.5 / FOLDS
    crease = np.where(outer, 0, np.exp(-((near / 2.4) ** 2)))
    image = image * (shade * (1 - 0.72 * crease))[None, :, None].astype(np.float32)
    # The paper was pasted up in sheets, and their joins show.
    for row in np.linspace(0, h, 6)[1:-1]:
        at = round(float(row) + rng.normal(0, 4 * scale))
        image[at : at + max(round(1.6 * scale), 1)] *= 0.955
    return image


def worn_gold(high: int, wide: int, scale: float, number: int) -> np.ndarray:
    """The strip that goes round a screen inside its lacquer: plain old gold, rubbed in places."""
    rng = np.random.default_rng([SEED, number, 3])
    rubbed = blurred(rng.normal(0, 1, (high, wide)).astype(np.float32), 26 * scale)
    rubbed /= max(float(rubbed.std()), 1e-6)
    light = 1 + 0.014 * rubbed + rng.normal(0, 0.014, (high, wide))
    return np.array(rgb("#a08c66"), np.float32) * light[..., None].astype(np.float32)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint both screens, one over the other, `size` pixels wide; write it and return its path."""
    scale = size / FULL[0]
    ground = InkPage.blank(FULL, scale, seed=SEED, tint="#b9a98a")
    image = ground.painted() * 0.97
    for number, (pines, top) in enumerate(zip((RIGHT_SCREEN, LEFT_SCREEN), TOP, strict=True)):
        page = screen(pines, number, scale)
        paste = seal(page, (3370, 1400), 62, "mountain") if number == 0 else None
        x, y, rim = round(LEFT * scale), round(top * scale), max(round(9 * scale), 1)
        h, w = page.sheet.h, page.sheet.w
        image[y - rim : y + h + rim, x - rim : x + w + rim] = LACQUER
        whole = worn_gold(h, w, scale, number)
        strip = round(STRIP * scale)
        whole[strip : h - strip, strip : w - strip] = page.painted(paste)[
            strip : h - strip, strip : w - strip
        ]
        image[y : y + h, x : x + w] = folded(whole, scale, number)
    return ground.save(image, out_dir / "pines-in-mist.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
