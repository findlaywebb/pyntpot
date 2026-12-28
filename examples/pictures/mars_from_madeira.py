"""Mars at the eyepiece on a night of September 1877, in chalk and soft wash, with the whole planet unrolled beneath.

Nathaniel Green took a 13-inch telescope to Madeira that autumn and drew the planet as it turned, and no canals. This
is the disc as it stood at midnight by Greenwich on 12 September: south at the top, Syrtis Major coming down the
middle. Where it is light and dark is a survey's measure of how bright the ground is, loosened to what an eye could
hold. Ochre is washed on cream paper and left to dry; the seas are thin coats of grey-green over it, each edge
let out with a damp brush, and chalk; white is kept for the cap, the haze at the limb and a few clouds.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/mars_from_madeira.py out/`; it writes `out/mars-from-madeira.png`.
"""

from pathlib import Path

import numpy as np
from chalk_kit import body, toned_page
from mars_kit import Chart, Ground, Look, Patch
from mars_lettering import lettered
from moon_kit import sampled
from painting_kit import Page, layer, paint_from_command

from pyntpot.ink import (
    Colour,
    PaperStyle,
    Pen,
    WashOptions,
    blurred,
    ink_lines,
    pastel,
    ramp,
    wash,
)

WIDTH, HEIGHT, PAINTED, SEED = 2600, 3470, 2200, 1877
CREAM = PaperStyle(
    paper_hex=Colour("#f1e6cd"), paper_edge="aged", paper_vignette=0.2, paper_pulp=0.14, paper_tooth=0.085
)  # fmt: skip
#: The disc at 0h by Greenwich on 13 September 1877, from JPL's Horizons, asked for a place in Madeira.
LOOK = Look((1270, 1070), 810, earth=(285.94, -20.69), sun=(279.39, -25.30), pole=341.95)
CHART = Chart((150, 2130), west=120, south=-70, north=60, degree=2300 / 360)
#: The dark round the disc: its left, top, right and foot, and its two coats.
FIELD, NIGHT = (150, 150, 2450, 1985), (("#46544c", 0.88), ("#2a3631", 0.60))
#: The ochres, washed over the disc with no shore of their own: how far each one thickens and thins, its strength and its colour.
OCHRES = ((0.5, 0.30, "#e8ca98"), (1.0, 0.24, "#dda873"))
#: The few places where the ochre is strong: west longitude, latitude, and half their length and breadth in pixels.
RUST, RUSTS = "#cd8048", ((247, 3, 210, 105), (331, 5, 230, 80), (243, -44, 120, 60))
#: The seas, laid when the ochre is dry: one coat with the shores, and one on the darkest places that comes up to the shore here
#: and stands well back there, so that their edges cross and do not run side by side. For each, the ground it stops at and how far
#: that sways, over how many pixels; how far its outline strays and its edge is let out; its strength and its colour.
SEAS = ((0.192, 0.016, 70, 16, 60, 0.40, "#7f9085"), (0.144, 0.12, 180, 75, 75, 0.36, "#54696c"))
#: The most by which the sway may bring a coat forward, as a share of it.
FORWARD = -0.03
#: A small place as dark as its neighbours, which drawn as sharply as they are looks like a blot: west longitude and latitude.
FAINT = (346, -54)
#: How much of what is under it the grey-green hides: there is white in it.
COVERS = 0.4
#: How far the southern cap reaches from its pole, in degrees.
CAP = 10.0
#: A few clouds, put in by eye: west longitude, latitude, and half their length and breadth in pixels.
CLOUDS = ((226, 19, 170, 75), (344, 10, 190, 66), (314, 34, 150, 44))


def night(page: Page) -> Page:
    """The dark field the disc is seen in: one even tint in two coats, ruled straight, its edge a little soft."""
    sheet, scale = page.sheet, page.sheet.scale
    left, top, right, foot = FIELD
    y, x = np.mgrid[0 : sheet.h, 0 : sheet.w].astype(np.float32) / scale
    across, down = x - LOOK.middle[0], y - LOOK.middle[1]
    away = np.hypot(across, down) - LOOK.radius
    round_ = np.arctan2(down, across) + np.pi
    rng = np.random.default_rng([SEED, 6])
    inside = np.minimum(np.minimum(x - left, right - x), np.minimum(y - top, foot - y))
    inside += 1.6 * (sheet.noise(60, 2, rng) - 0.5)
    cover = ramp(inside, -3.0, 3.0) * ramp(away, -1.0, 1.5)
    for colour, thick in NIGHT:
        lots = rng.normal(0, 1, (700, 12)).astype(np.float32)
        near = ramp(away, 150, 50)
        pulled = sampled(lots, x / 240, y / 7) * (1 - near)
        pulled += sampled(lots, round_ * 1.7, np.clip(away / 7, 0, 650)) * near
        film = (
            1 + 0.10 * pulled + 0.4 * (sheet.noise(330, 3, rng) - 0.5) + 0.5 * (sheet.paper - 0.5)
        )
        page = page.glaze([body(cover * thick * np.clip(film, 0, 1.25), colour)])
    return page


def ochres(page: Page, patch: Patch, *, strong: float = 1.0) -> Page:
    """The bare ground: two washes of ochre over all of it, thin toward the limb, and a stronger one in a few places."""
    options = WashOptions(wobble=1.4, dry=0.5, rim_px=9.0, gran=0.45, uneven=0.55)
    haze = ramp(patch.edge + 70 * patch.hand(160, 8), 0, 110)
    for n, (stray, strength, colour) in enumerate(OCHRES):
        thick = np.clip(1 + stray * 1.5 * patch.hand(170, 7, n) + 0.16 * patch.belts, 0.2, 2)
        # The brightest ground is left palest: the paper shows through there.
        thick *= 1 - 0.45 * n * ramp(patch.albedo, 0.22, 0.29)
        laid = wash(
            patch.cover * (0.3 + 0.7 * haze),
            patch.sheet,
            body=strong * strength * thick,
            pool=0.04,
            options=options,
        )
        page = page.glaze([layer(patch.on(page, laid), colour)])
    return page


def rusts(page: Page, patch: Patch, where: Look | Chart, *, strong: float = 1.0) -> Page:
    """The strong ochre, dropped in where it is wanted and let out all round."""
    scale = patch.sheet.scale
    h, w = patch.albedo.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / scale
    share = where.degree / LOOK.degree
    laid = np.zeros((h, w), np.float32)
    for n, (west, latitude, long, broad) in enumerate(RUSTS):
        across, down = where.on_page(np.array([west]), np.array([latitude]))[0] - (
            patch.left,
            patch.top,
        )
        away = np.hypot((x - across) / long, (y - down) / broad) / share
        laid = np.maximum(
            laid, ramp(away + 1.1 * patch.hand(110, 24, n) - 0.10 * patch.belts, 1.15, 0.15)
        )
    laid *= patch.cover * ramp(patch.albedo, 0.17, 0.21) * ramp(patch.edge, 10, 90)
    return page.glaze([layer(patch.on(page, strong * 0.34 * laid * (1 + 0.3 * patch.belts)), RUST)])


def let_out(patch: Patch, cover: np.ndarray, most: float, *key: int) -> np.ndarray:
    """A coat with its edge crisp here and let out with a damp brush there, by 3 pixels to `most`, never the same for long."""
    scale = patch.sheet.scale
    wide = [most * share for share in (0.05, 0.22, 0.52, 1.0)]
    soft = [blurred(cover, far * scale) for far in wide]
    place = 3 * ramp(patch.hand(190, *key), -0.17, 0.17)
    return np.sum(
        [coat * np.clip(1 - np.abs(place - n), 0, 1) for n, coat in enumerate(soft)], axis=0
    )


def lost(patch: Patch, cover: np.ndarray, spot: np.ndarray) -> np.ndarray:
    """A coat with one small spot of it let out so far, with a wet brush, that it has no edge."""
    h, w = cover.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / patch.sheet.scale
    near = ramp(np.hypot(x + patch.left - spot[0], y + patch.top - spot[1]), 200, 120)
    return cover * (1 - near) + blurred(cover, 48 * patch.sheet.scale) * near


def outline(patch: Patch, nth: int, copy: int, share: float) -> np.ndarray:
    """Where one of the seas' coats goes, copied by eye: `copy` is which try at it, and `share` the size of its straying."""
    level, sway, lump, far = SEAS[nth][:4]
    scale = share * patch.sheet.scale
    h, w = patch.albedo.shape
    row, column = np.mgrid[0:h, 0:w].astype(np.float32)
    aside, down = (2 * far * scale * patch.hand(150, 9, nth, copy, side) for side in range(2))
    copied = sampled(patch.albedo, column + aside, row + down)
    # It may stand back as far as it likes, but come forward only a little: no dark place is to be made up.
    back = np.maximum(patch.hand(lump * share, 25, nth, copy), FORWARD)
    swayed = level - copied - sway * back
    keen = np.clip(swayed / 0.012 + 0.5, 0, 1)
    # An eye at the telescope would lose the small dark spots.
    return keen * ramp(blurred(keen, 45 * scale), 0.34, 0.54)


def seas(
    page: Page,
    patch: Patch,
    copies: tuple[int, int],
    *,
    share: float = 1.0,
    strong: float = 1.0,
    faint: np.ndarray | None = None,
) -> Page:
    """The dark ground, over the dry ochre: a coat with the shores, one on the darkest places that keeps to no shore, and chalk.

    A small dark spot at `faint` on the sheet is let out all round, until it is a darker part of what is by it.
    """
    sheet = patch.sheet
    options = WashOptions(wobble=1.6, dry=0.6, rim_px=7.0, gran=0.5, uneven=0.4)
    shore = np.ones_like(patch.albedo)
    for n, (*_, most, strength, colour) in enumerate(SEAS):
        cover = let_out(patch, outline(patch, n, copies[n], share), most * share, 10, n) * shore
        if faint is not None and n:
            cover = lost(patch, cover, faint)
        shore = np.clip(1.6 * cover, 0, 1)
        thick = np.clip(1 + 1.1 * patch.hand(200, 26, n) + 0.16 * patch.belts, 0.3, 1.7)
        cover = cover * patch.cover * (0.3 + 0.7 * ramp(patch.edge, 0, 60))
        laid = wash(cover, sheet, body=strong * strength * thick, pool=0.0, options=options)
        page = page.glaze([layer(patch.on(page, laid), colour, COVERS)])
    dark = ramp(patch.albedo + 0.012 * patch.hand(60, 11), 0.212, 0.112)
    pressed = np.clip(0.23 * dark * (1 + 0.5 * patch.belts), 0, 1)
    chalk = pastel(
        patch.cover * ramp(patch.edge, 4, 40),
        sheet,
        pressure=pressed,
        rub=0.35,
        rub_angle=0.3,
        seed=3,
    )
    return page.glaze([layer(patch.on(page, chalk), "#566862", 0.4)])


def chalked(
    page: Page, ground: Ground, where: Look | Chart, count: int, *, fine: float = 1.0
) -> Page:
    """Short strokes of a chalk point along the parallels, grey-green on the seas and rust on the land, none across a shore."""
    rng = np.random.default_rng([SEED, 17, count])
    scale = page.sheet.scale
    seas_, lands = [], []
    t = np.linspace(-0.5, 0.5, 9)
    while len(seas_) + len(lands) < count:
        west = (rng.uniform(0, 360) + t * rng.uniform(5, 17)) % 360
        latitude = np.degrees(np.arcsin(rng.uniform(-0.96, 0.96))) + t * rng.normal(0, 2.5)
        points = where.on_page(west, np.clip(latitude, -89, 89)) + np.cumsum(
            rng.normal(0, 0.5, (9, 2)), axis=0
        )
        bright = ground.at(west, latitude)
        if not where.shows(west, latitude) or np.ptp(bright) > 0.035:  # noqa: PLR2004 (a shore)
            continue
        if bright.mean() < 0.19:  # noqa: PLR2004 (the seas)
            seas_.append(points * scale)
        else:
            lands.append(points * scale)
    for lines, colour, strong, seed in ((seas_, "#5f706a", 0.26, 21), (lands, "#cc905f", 0.17, 22)):
        widths = [
            fine
            * rng.uniform(3, 8)
            * np.interp(np.linspace(0, 1, len(line)), [0, 0.3, 1], [0.5, 1, 0.4])
            for line in lines
        ]
        page = page.glaze(
            [
                layer(
                    (0.5 + 0.5 * fine)
                    * strong
                    * ink_lines(lines, Pen.pencil(6.5), page.sheet, seed=seed, widths=widths),
                    colour,
                )
            ]
        )
    return page


def evening(page: Page, patch: Patch) -> Page:
    """The side the Sun is leaving: two washes, each let out into the light."""
    options = WashOptions(wobble=1.5, dry=0.3, rim_px=8.0, gran=0.5, uneven=0.5)
    for n, (level, strength, colour) in enumerate(
        ((0.50, 0.30, "#a98a68"), (0.28, 0.40, "#77695a"))
    ):
        light = patch.light + 0.16 * patch.hand(170, 13, n) + 0.02 * patch.belts
        cover = ramp(light, level + 0.12, level - 0.10) * patch.cover
        laid = wash(cover, patch.sheet, body=strength, pool=0.0, options=options)
        page = page.glaze([layer(patch.on(page, laid), colour)])
    return page


def from_cap(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """How far each pixel is outside the southern cap, in degrees of latitude; under 0 in it."""
    _, latitude, _ = LOOK.places(x + LOOK.middle[0], y + LOOK.middle[1])
    return latitude + 90 - CAP


def whites(page: Page, patch: Patch) -> Page:
    """Body colour: the haze along the limb, broken; a few clouds near it; and the cap, laid thick, with a dark shore."""
    sheet, scale = patch.sheet, page.sheet.scale
    h, w = patch.edge.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / scale
    x, y = x + patch.left - LOOK.middle[0], y + patch.top - LOOK.middle[1]
    turn = np.arctan2(y, x)
    toward = np.cos(turn - np.radians(205))
    lots = np.random.default_rng([SEED, 14]).random((3, 40)).astype(np.float32)
    lots[:, -1] = lots[:, 0]
    broken = sampled(lots, (turn / (2 * np.pi) + 0.5) * 39, np.clip(patch.edge / 40, 0, 2))
    deep = 26 + 80 * broken * ramp(toward, -0.4, 0.9)
    haze = np.clip(
        ramp(patch.edge / deep, 1.0, 0.15)
        * (0.20 + 0.42 * ramp(toward, -0.5, 0.9))
        * (0.5 + broken),
        0,
        1,
    )
    page = page.glaze(
        [
            body(
                patch.on(
                    page,
                    patch.cover
                    * pastel(patch.cover, sheet, pressure=haze, rub=0.55, rub_angle=0.9, seed=5),
                ),
                "#f8efd9",
            )
        ]
    )
    for west, latitude, long, broad in CLOUDS:
        at = LOOK.on_page(np.array([west]), np.array([latitude]))[0] - LOOK.middle
        lean = np.arctan2(
            *(LOOK.on_page(np.array([west + 1]), np.array([latitude]))[0] - LOOK.middle - at)[::-1]
        )
        along, aside = (
            (x - at[0]) * np.cos(lean) + (y - at[1]) * np.sin(lean),
            (y - at[1]) * np.cos(lean) - (x - at[0]) * np.sin(lean),
        )
        thin = (
            1
            - np.hypot(along / long, aside / broad)
            + 1.6 * patch.hand(90, 22)
            + 0.9 * patch.hand(26, 23)
        )
        cloud = pastel(
            patch.cover,
            sheet,
            pressure=np.clip(0.42 * thin, 0, 0.55),
            rub=0.8,
            rub_angle=float(lean) % np.pi,
            seed=6,
        )
        page = page.glaze([body(patch.on(page, patch.cover * cloud), "#f8efd9")])
    shore = from_cap(x, y)
    coat = wash(
        ramp(shore + 9 * patch.hand(80, 19), 5.5, 0.5) * ramp(patch.edge, 5, 50) * patch.cover,
        sheet,
        body=0.30,
        pool=0.05,
        options=WashOptions(wobble=1.4, dry=0.6),
    )
    page = page.glaze([layer(patch.on(page, coat), "#5b6962")])
    # Thin blue-grey first, broken, and the white dragged over it with a dry brush.
    ragged = shore + 5.5 * patch.hand(70, 15) + 3.0 * patch.hand(24, 16)
    ice = ramp(ragged, 1.4, -1.6) * patch.cover
    thin = pastel(
        ice,
        sheet,
        pressure=np.clip(0.50 + 0.9 * patch.hand(34, 27), 0, 1),
        rub=0.4,
        rub_angle=0.3,
        seed=33,
    )
    page = page.glaze([body(patch.on(page, thin), "#9fb0b5")])
    lean = np.radians(18)
    hairs = np.random.default_rng([SEED, 28]).normal(0, 1, (240, 24)).astype(np.float32)
    along, aside = x * np.cos(lean) + y * np.sin(lean), y * np.cos(lean) - x * np.sin(lean)
    dragged = sampled(hairs, (along + 400) / 70, (aside + 900) / 5)
    lit = ramp(ragged + 1.5 * dragged + 9 * patch.hand(60, 20), 0.0, -2.6) * patch.cover
    pressed = np.clip(0.86 + 0.12 * dragged + 0.3 * patch.hand(24, 21), 0, 1)
    page = page.glaze(
        [body(patch.on(page, pastel(lit, sheet, pressure=pressed, seed=34)), "titanium_white")]
    )
    return page.glaze(
        [body(patch.on(page, 0.45 * lit * ramp(ragged, -2.0, -7.0)), "titanium_white")]
    )


def main(out_dir: Path, size: int = PAINTED) -> Path:
    """Paint the picture."""
    page = toned_page((WIDTH, HEIGHT), CREAM, seed=SEED, scale=size / WIDTH, damp=0.3)
    scale, ground = page.sheet.scale, Ground.read()
    disc = Patch.of_disc(LOOK, ground, scale, seed=SEED)
    chart = Patch.of_chart(CHART, ground, scale, seed=SEED)
    page = night(page)
    page = seas(rusts(ochres(page, disc), disc, LOOK), disc, (9, 40), faint=LOOK.on_page(*FAINT))
    page = whites(evening(chalked(page, ground, LOOK, 950, fine=0.6), disc), disc)
    page = seas(
        rusts(ochres(page, chart, strong=0.8), chart, CHART, strong=0.8),
        chart,
        (9, 70),
        share=0.5,
        strong=0.85,
    )
    page = lettered(chalked(page, ground, CHART, 560, fine=0.45), LOOK, CHART, seed=SEED)
    return page.write(out_dir / "mars-from-madeira.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", PAINTED)
