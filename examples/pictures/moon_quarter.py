"""The Moon at first quarter in brown ink and water on cream paper, by the means Galileo used at the end of 1609.

It is the evening of 4 December 1609 over Padua, in the weeks when he first drew it. He laid a few washes, each with
a hard edge, and let the paper be the light. So does this, and nothing is placed by eye: the relief is LOLA's, lit from where the
Sun stood that hour, and the seas are the ground's own darkness. The hills beyond the line are single touches of white.
"""

import dataclasses
from pathlib import Path

import numpy as np
from chalk_kit import body, gouache, toned_page
from moon_kit import DATA, Lit, Relief, lit_moon, sampled
from painting_kit import Page, layer, paint_from_command

from pyntpot.ink import (
    Colour,
    Looseness,
    PaperStyle,
    Pen,
    WashOptions,
    blurred,
    filled,
    ink_lines,
    misfit,
    ramp,
    redraw_line,
    wash,
)
from pyntpot.letters import PENNED, Setting, inscribe, paragraph

WIDTH, HEIGHT, SEED = 2800, 3240, 1609
#: How wide it is painted, which makes it 3,009 high: the lengths here are told on a sheet a little wider.
PAINTED = 2600
#: The disc's middle on the sheet and its radius, in pixels, and the latitude of Padua.
MIDDLE, RADIUS = np.array([1400.0, 1390.0]), 1120.0
LATITUDE = 45.407
#: How many times as steep the slopes are, for how they take the light. The shadows are cast by the true ones.
STEEP = 1.8
CREAM = PaperStyle(
    paper_hex=Colour("#efe4ca"),
    paper_edge="aged",
    paper_vignette=0.25,
    paper_pulp=0.14,
    paper_tooth=0.085,
)
#: The washes on the lit side, palest first: the light under which each is laid, of the brightest there is; how far the
#: drawing under it is simplified, in pixels; its strength, its pooled edge and its colour.
WASHES = (
    (0.36, 5.0, 0.20, 0.12, "#8a6239"),
    (0.20, 2.6, 0.32, 0.16, "#6f4a2a"),
    (0.095, 1.3, 0.55, 0.18, "#4c301c"),
)
#: The light under which all is shadow, of the brightest there is.
SHADOW = 0.030
#: The two dark coats: their strength on the sky and on the night side, how much of that earthlight takes off, and the ink.
COATS = ((0.52, 0.62, 0.42, "#32261d"), (0.54, 0.62, 0.85, "#1c130e"))
#: How far under the horizon the Sun is where the wash of the night side is let out with water, once and again.
LET_OUT = (-30.0, -56.0)
#: How far in over the dark limb the sky's strokes run, in pixels.
OVERLAP = 5.0
#: How many rings of the brush's hairs are told apart round the disc.
RINGS = 60
#: The seas: how dark the ground is under which each coat is laid, and its strength.
SEAS, SEA = ((0.56, 0.17), (0.47, 0.17), (0.40, 0.15)), "#5d5348"
NOTE = "notebook-cursive"
NOTES = (
    "From Padua, at 17h by Greenwich, in the weeks when Galileo first drew the Moon through his glass; the zenith is at the "
    "top. The hills are those since measured, lit from where the Sun stood that hour, and every shadow is as long as it was. "
    "Where the light ends stand, from the top, Plato, the Apennines, Ptolemaeus and Tycho. The faint light on the "
    "dark side is the Earth's."
)


@dataclasses.dataclass(frozen=True)
class Evening:
    """The hour drawn, as the data file has it, and the disc lit by it."""

    lean: float
    earth: tuple[float, float]
    sun: tuple[float, float]
    lit: Lit

    @classmethod
    def read(cls, page: Page) -> "Evening":
        """Light the Moon for a page."""
        data = np.load(DATA / "moon-1609.npz")
        west, east = data["west_east_deg"].tolist()
        fine = Relief(data["height_m"].astype(np.float32), west, east)
        earth, sun = ((float(data[f"{who}_longitude_deg"]), float(data[f"{who}_latitude_deg"]))
                      for who in ("observer", "sun"))  # fmt: skip
        azimuth, height = np.radians([float(data["azimuth_deg"]), float(data["height_deg"])])
        here = np.radians(LATITUDE)
        # How far the zenith stands round from the sky's north, by east; and so how the Moon's own north leans.
        sky_north = np.arctan2(-np.sin(azimuth) * np.cos(here),
                               (np.sin(here) - np.sin(height) * _declination(azimuth, height, here)) / np.cos(height))  # fmt: skip
        lean = float(np.degrees(sky_north)) - float(data["pole_angle_deg"])
        lean = (lean + 180) % 360 - 180
        y, x = np.mgrid[0 : page.sheet.h, 0 : page.sheet.w].astype(np.float32) / page.sheet.scale
        grid = ((x - MIDDLE[0]) / RADIUS, (y - MIDDLE[1]) / RADIUS)
        return cls(
            lean,
            earth,
            sun,
            lit_moon(fine, earth=earth, sun=sun, lean=lean, grid=grid, steep=STEEP),
        )

    def on_page(self, longitude: float, latitude: float) -> np.ndarray:
        """Where a place on the Moon is on the sheet."""
        east, south = np.radians(longitude - self.earth[0]), np.radians(self.earth[1])
        lat = np.radians(latitude)
        x = np.cos(lat) * np.sin(east)
        y = np.cos(south) * np.sin(lat) - np.sin(south) * np.cos(lat) * np.cos(east)
        turn = np.radians(self.lean)
        return MIDDLE + RADIUS * np.array(
            [x * np.cos(turn) + y * np.sin(turn), x * np.sin(turn) - y * np.cos(turn)]
        )


def _declination(azimuth: float, height: float, here: float) -> float:
    """The sine of the declination of a place in the sky."""
    return float(np.sin(here) * np.sin(height) + np.cos(here) * np.cos(height) * np.cos(azimuth))


def seas(page: Page, evening: Evening) -> Page:
    """The seas on the lit side: thin washes, each stopping at an edge."""
    sheet, scale = page.sheet, page.sheet.scale
    lit = evening.lit
    ground = blurred(np.where(lit.disc, lit.ground, 0.75), 5 * scale)
    day = lit.disc * (lit.sun_height > 0)
    options = WashOptions(wobble=1.0, dry=1.0, rim_px=8.0, gran=0.4, uneven=0.45)
    for n, (level, strength) in enumerate(SEAS):
        cover = misfit(ramp(level - ground, -0.012, 0.012) * day, miss_px=3.5, scale=scale, seed=n)
        page = page.glaze(
            [layer(wash(cover, sheet, body=strength, pool=0.15, options=options), SEA)]
        )
    return page


def half_lights(page: Page, evening: Evening, light: np.ndarray) -> Page:
    """The washes between the light and the shadow, each a darker colour on a smaller patch."""
    sheet, scale = page.sheet, page.sheet.scale
    options = WashOptions(wobble=0.8, dry=0.9, rim_px=6.0, gran=0.35, uneven=0.4)
    # They run on under the dark a little way past the line, thinning, and the rest of the night side has none.
    day = evening.lit.disc * ramp(evening.lit.sun_height, -16.0, -3.0)
    for n, (level, simpler, strength, pooled, hue) in enumerate(WASHES):
        # A wash stops where the hand stops it, so its edge is not one shade of the light all along.
        hand = 1.5 * (sheet.noise(170.0, 3, np.random.default_rng([SEED, 9, n])) - 0.5)
        shade = np.log2(level) + hand - np.log2(blurred(light, simpler * scale) + 0.004)
        cover = misfit(ramp(shade, -0.10, 0.10) * day, miss_px=1.4, scale=scale, seed=20 + n)
        page = page.glaze(
            [
                layer(
                    wash(cover, sheet, body=strength * day, pool=pooled * day, options=options), hue
                )
            ]
        )
    # Where the Sun is high a hill has no shadow: a small brush marks the side of it that is turned away.
    turned = blurred(light, 15 * scale) - blurred(light, 1.4 * scale)
    high = evening.lit.disc * ramp(evening.lit.sun_height, 8.0, 20.0)
    for n, (level, strength) in enumerate(((0.035, 0.15), (0.085, 0.22))):
        cover = misfit(
            ramp(turned - level, -0.008, 0.008) * high, miss_px=1.2, scale=scale, seed=30 + n
        )
        page = page.glaze(
            [layer(wash(cover, sheet, body=strength, pool=0.12, options=options), WASHES[n][-1])]
        )
    return page


def sweeps(scale: float, coat: int) -> list[np.ndarray]:
    """The outlines of the strokes of a broad brush taken round the disc: the shape one coat of the sky is laid in."""
    rng = np.random.default_rng([SEED, 1, coat])
    out = []
    start = 0.0
    while start < 2 * np.pi:
        length = rng.uniform(0.45, 1.15)
        t = np.linspace(-1, 1, 40)
        turn = start + length * (t + 1) / 2
        # The brush comes down by the disc, swings out and is lifted by the disc again, each time to another breadth.
        round_end = (1 - np.abs(t) ** rng.uniform(2.2, 5.0)) ** 0.5
        far = (
            RADIUS
            + 20
            + (rng.uniform(95, 205) - 40 * coat)
            * round_end
            * (1 + 0.10 * np.sin(rng.uniform(1, 3) * t + 1))
        )
        ring = np.concatenate([far, np.full(40, RADIUS - 60)])
        around = np.concatenate([turn, turn[::-1]])
        out.append(
            (MIDDLE + ring[:, None] * np.column_stack([np.cos(around), np.sin(around)])) * scale
        )
        start += length * rng.uniform(0.25, 0.6)
    return out


def dark(page: Page, evening: Evening, light: np.ndarray) -> Page:
    """The shadows, the night side and the sky: one ink, laid in two coats and never evenly."""
    sheet, scale = page.sheet, page.sheet.scale
    lit = evening.lit
    y, x = np.mgrid[0 : sheet.h, 0 : sheet.w].astype(np.float32) / scale
    across, down = x - MIDDLE[0], y - MIDDLE[1]
    away = np.hypot(across, down) - RADIUS
    shade = np.log2(SHADOW) - np.log2(blurred(light, 0.8 * scale) + 0.004)
    night = ramp(shade, -0.25, 0.25) * lit.disc
    # Earthlight is a breath and no more: the wash is let out with water twice toward the far limb, and there are the seas in it.
    ground = blurred(lit.ground, 5 * scale)
    stray = 26 * (sheet.noise(150.0, 3, np.random.default_rng(SEED + 6)) - 0.5)
    let_out = [ramp(lit.sun_height + stray, line + 2.5, line - 2.5) for line in LET_OUT]
    earth = (0.20 * ramp(lit.sun_height, -4.0, -70.0) + 0.35 * let_out[0] + 0.45 * let_out[1]) * (
        0.35 + 0.65 * ramp(ground, 0.46, 0.55)
    )
    options = WashOptions(wobble=1.4, dry=2.2, rim_px=9.0, gran=0.2, uneven=0.3, tooth=0.45)
    # The brush goes over the dark limb without a stop: only a change in the wash tells where the disc ends.
    way = np.array([float(across[light > SHADOW].mean()), float(down[light > SHADOW].mean())])
    unlit = (across * way[0] + down * way[1] < 0) & (away > -OVERLAP)
    turns = 7
    for n, (sky_strength, night_strength, breath, hue) in enumerate(COATS):
        rng = np.random.default_rng([SEED, 2, n])
        shape = np.maximum(filled(sweeps(scale, n), w=sheet.w, h=sheet.h), away < 0)
        sky = shape * np.maximum(ramp(away, -1.2, 1.2), unlit)
        # The brush went round, and its hairs left the paint thicker here than there along its way.
        laid = rng.normal(0, 1, (RINGS, turns + 1)).astype(np.float32)
        laid[:, -1] = laid[:, 0]
        along = (np.arctan2(down, across) / (2 * np.pi) + 0.5) * turns
        streak = sampled(laid, along, np.clip(away / 6.0, 0, RINGS - 1)) + 1.4 * sampled(
            laid[::-1], along, np.clip(away / 27.0, 0, RINGS - 1)
        )
        cloud = sheet.noise(260.0, 3, rng) - 0.5
        over = sky_strength * (1 + 0.9 * cloud + 0.09 * streak)
        within = night_strength * (1 - breath * earth) * (1 + 0.45 * cloud)
        strong = np.maximum(np.where(lit.disc, within, over), 0)
        page = page.glaze(
            [
                layer(
                    wash(np.maximum(sky, night), sheet, body=strong, pool=0.10, options=options),
                    hue,
                )
            ]
        )
    return page


def lights(page: Page, evening: Evening, light: np.ndarray) -> Page:
    """The hills that take the Sun with night all round them, a touch of white each, and a few rims this side of the line."""
    sheet, scale = page.sheet, page.sheet.scale
    lit = evening.lit
    peaks = ramp(lit.light, 0.02, 0.06) * ramp(lit.sun_height, 1.2, 0.2) * lit.disc
    near = blurred(light, 1.2 * scale)
    rims = (
        ramp(near - blurred(light, 16 * scale), 0.10, 0.20)
        * ramp(lit.sun_height, 26.0, 12.0)
        * lit.disc
    )
    page = page.glaze([body(0.75 * gouache(rims, sheet, thick=0.8, seed=6), "#fbf4e2")])
    return page.glaze([body(gouache(peaks, sheet, thick=1.0, seed=7), "lead_white")])


def pencil(page: Page) -> Page:
    """The compass's circle, seen where the paint does not hide it."""
    turn = np.linspace(-1.35, 1.75, 200)
    ring = MIDDLE + (RADIUS + 2) * np.column_stack([np.cos(turn), np.sin(turn)])
    drawn = [
        part * page.sheet.scale
        for part in redraw_line(ring, Looseness(sway_px=1.4, sway_cell_px=260), seed=1)
    ]
    return page.glaze(
        [layer(0.5 * ink_lines(drawn, Pen.pencil(2.2), page.sheet, seed=8), "#4a4038")]
    )


def words(scale: float) -> list[Setting]:
    """What stands under the drawing."""
    title = Setting(
        "The Moon at first quarter, 4 December 1609",
        100 * scale,
        anchor=(250 * scale, 2850 * scale),
        face="copperplate",
    )
    note = Setting(NOTES, 38 * scale, anchor=(256 * scale, 2936 * scale), face=NOTE)
    return [title, *paragraph(note, 2290 * scale, leading=1.34)]


def main(out_dir: Path, size: int = PAINTED) -> Path:
    """Paint the drawing."""
    page = toned_page((WIDTH, HEIGHT), CREAM, seed=SEED, scale=size / WIDTH, damp=0.12)
    evening = Evening.read(page)
    disc = evening.lit.disc
    light = evening.lit.light / float(np.quantile(evening.lit.light[disc], 0.985))
    page = half_lights(seas(pencil(page), evening), evening, light)
    page = lights(dark(page, evening, light), evening, light)
    image = inscribe(page.image, words(page.sheet.scale), page.sheet, PENNED, seed=SEED)
    return dataclasses.replace(page, image=image).write(out_dir / "moon-quarter.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", PAINTED)
