"""Saturn for thirty years: thirty small studies in gouache on blue-grey paper, one a year, from 1996 to 2025.

Each is the planet within a week of the night it was nearest that year: its places are to hand for every tenth night,
and the nearest of those is taken. How far the rings are open, how the globe leans and how large it is are computed for
the date; the belts are the common look of the planet, laid in by eye and never twice alike, and are not a record of
that night.
"""

import dataclasses
from pathlib import Path

import numpy as np
from chalk_kit import body, gouache, toned_page
from painting_kit import Page, layer, paint_from_command
from saturn_kit import FLAT, PITCH, STEP, Places, Study, band, ribbon, studies

from pyntpot.ink import (
    Looseness,
    Pen,
    WashOptions,
    filled,
    ink_lines,
    misfit,
    ramp,
    redraw_line,
    wash,
)
from pyntpot.letters import PENCILLED, PENNED, Setting, inscribe, paragraph

WIDTH, HEIGHT, SEED = 3000, 3150, 30
#: How wide it is painted: the lengths here are told on a sheet a quarter wider.
PAINTED = 2400
#: How far from its middle, in its radii, the globe begins to turn away.
ROUNDS = 0.80
#: The rings' edges in the globe's radii: the dusky ring, the bright one, the dark gap and the outer one.
DUSKY, BRIGHT, OUTER = (1.24, 1.525), (1.525, 1.95), (2.03, 2.27)
#: Tilted less than this, in degrees, the rings are drawn as a line.
CLOSED = 2.0
#: A crossing of the globe with fewer points than this is not drawn.
SHORT = 3
#: The patches that end in a dry brush, by their place in the thirty, and to which side.
DRY = {8: 1, 21: -1}
#: The year of the great white storm that is on the disc, and the latitude it stood at.
STORM_YEAR, STORM_NORTH = 2011, 35.0
#: The belts, two of a kind to each hemisphere: from and to a latitude, how strong, and the colour.
BELTS = (
    (((-90, -58), (60, 90)), 0.42, "#7f7a63"),
    (((-46, -33), (34, 45)), 0.34, "#9a6f45"),
    (((-22, -9), (9, 21)), 0.58, "#8f5a35"),
)
#: The strokes left on a globe by the brush: their number, how strong, and the colour.
STREAKS = ((11, 0.38, "#f6ebcb"), (12, 0.42, "#7a4c2c"))
NOTE = "notebook-cursive"
MONTHS = (
    "Jan.",
    "Feb.",
    "March",
    "April",
    "May",
    "June",
    "July",
    "Aug.",
    "Sept.",
    "Oct.",
    "Nov.",
    "Dec.",
)
NOTES = (
    "Each is within a week of the night the planet was nearest in its year, all to one scale, north at the top. The figures are "
    "the face of the rings that is turned to us, north or south, and by how many degrees, and the breadth of the globe in seconds of "
    "arc; they are computed, and so is the lean. In 1996, 2009 and 2025 the Earth passed through the plane of the rings, "
    "and they closed to a line. The belts are laid in by eye, and the white on the globe of 2011 is the great storm of that winter."
)


@dataclasses.dataclass(frozen=True)
class Table:
    """The page of studies as it is painted, all thirty of them a coat at a time."""

    page: Page
    nights: list[Study]

    def mask(self, shapes: list[np.ndarray], *, miss: float = 1.5, seed: int = 0) -> np.ndarray:
        """Shapes filled as a hand fills them."""
        sheet = self.page.sheet
        cover = filled([shape * sheet.scale for shape in shapes], w=sheet.w, h=sheet.h)
        return misfit(cover, miss_px=miss, scale=sheet.scale, seed=seed)

    def opaque(self, cover: np.ndarray, colour: str, thick: float, seed: int) -> "Table":
        """One coat of body colour."""
        laid = gouache(cover, self.page.sheet, thick=thick, seed=seed)
        return dataclasses.replace(self, page=self.page.glaze([body(laid, colour)]))

    def drawn(
        self, lines: list[np.ndarray], pen: Pen, colour: str, strength: float, seed: int = 0
    ) -> "Table":
        """Strokes of a small brush or a pencil."""
        sheet = self.page.sheet
        laid = strength * ink_lines([line * sheet.scale for line in lines], pen, sheet, seed=seed)
        return dataclasses.replace(self, page=self.page.glaze([body(laid, colour)]))


def run_dry(table: Table, coat: int) -> np.ndarray:
    """Where the brush still had paint: all of the sheet, but for the end of two of the patches, which are left in hairs."""
    sheet, rng = table.page.sheet, np.random.default_rng([SEED, 9, coat])
    y, x = np.mgrid[0 : sheet.h, 0 : sheet.w].astype(np.float32) / sheet.scale
    wet = np.ones((sheet.h, sheet.w), np.float32)
    for n, way in DRY.items():
        beyond = way * (x - table.nights[n].middle[0])
        here = (
            (np.abs(y - table.nights[n].middle[1]) < STEP[1] / 2)
            & (beyond > 0)
            & (beyond < STEP[0] / 2)
        )
        hairs = np.interp(y, np.arange(0, HEIGHT, 5.0), rng.uniform(0, 1, HEIGHT // 5))
        stops = 150 + 125 * hairs**1.5 + 22 * (sheet.noise(16.0, 2, rng) - 0.5)
        wet = np.where(here, ramp(stops - beyond, -5, 5), wet)
    return wet


def night_behind(table: Table) -> Table:
    """A patch of night brushed in behind each, quickly: no two of one shape or strength."""
    sheet, rng = table.page.sheet, np.random.default_rng(SEED)
    page = table.page
    for coat, (grow, strength, colour) in enumerate(
        ((1.0, 0.55, "#2c3346"), (0.93, 0.50, "#1f2230"))
    ):
        patches, strong = [], np.zeros((sheet.h, sheet.w), np.float32)
        for study in table.nights:
            turn = np.linspace(0, 2 * np.pi, 90, endpoint=False)
            square = (np.abs(np.cos(turn)) ** 2.7 + np.abs(np.sin(turn)) ** 2.7) ** (-1 / 2.7)
            swell = sum(
                rng.normal(0, 0.05 / k**0.6) * np.cos(k * turn + rng.uniform(0, 6))
                for k in (1, 2, 3, 5, 8, 13)
            )
            wide = square * (1 + swell) * grow
            # The rings are kept inside it, and the date under it.
            across = rng.uniform(208, 252)
            shape = np.column_stack([across * np.cos(turn), rng.uniform(102, 138) * np.sin(turn)])
            patches.append(study.middle + shape * wide[:, None] + rng.normal(0, 7, 2))
            x, y = (study.middle * sheet.scale).astype(int)
            reach = (STEP / 2 * sheet.scale).astype(int)
            strong[max(y - reach[1], 0) : y + reach[1], max(x - reach[0], 0) : x + reach[0]] = (
                rng.uniform(0.72, 1.12)
            )
        cover = table.mask(patches, miss=5.0, seed=coat) * run_dry(table, coat)
        options = WashOptions(wobble=2.0, dry=4.5, rim_px=8.0, gran=0.3, uneven=0.5, tooth=0.5)
        page = page.glaze(
            [layer(wash(cover, sheet, body=strength * strong, pool=0.12, options=options), colour)]
        )
    return dataclasses.replace(table, page=page)


def rings(table: Table, half: str) -> Table:
    """One half of the rings of every study: grey outside, white within, and the dusky one a mere film."""
    seed = 40 if half == "near" else 60
    outer = [ribbon(study, *OUTER, half) for study in table.nights]
    bright = [ribbon(study, *BRIGHT, half) for study in table.nights]
    dusky = [ribbon(study, *DUSKY, half) for study in table.nights]
    if half == "near":
        table = table.opaque(table.mask(dusky, miss=1.2, seed=seed), "#5b5348", 0.42, seed)
    else:
        table = table.opaque(table.mask(dusky, miss=1.2, seed=seed), "#8b8a85", 0.24, seed)
    table = table.opaque(table.mask(outer, miss=1.4, seed=seed + 1), "#bdb7a4", 0.80, seed + 1)
    table = table.opaque(table.mask(bright, miss=1.4, seed=seed + 2), "#ebe2c9", 0.95, seed + 2)
    # The hairs of the brush, along the ring, in a whiter white and in grey.
    rng = np.random.default_rng([SEED, seed])
    side = (180, 360) if half == "near" else (0, 180)
    whites, greys = [], []
    for study in table.nights:
        for _ in range(7):
            start = rng.uniform(side[0], side[1] - 40)
            stop = min(start + rng.uniform(35, 120), side[1])
            whites.append(study.ellipse(rng.uniform(1.68, 1.93), start, stop))
            greys.append(
                study.ellipse(
                    rng.choice([rng.uniform(1.53, 1.62), rng.uniform(2.05, 2.25)]), start, stop
                )
            )
    table = table.drawn(
        whites, Pen(width_px=3.0, vary=0.5, lift_px=40, lift_to=0.1), "#fbfaf6", 0.6, seed
    )
    return table.drawn(
        greys, Pen(width_px=2.4, vary=0.5, lift_px=40, lift_to=0.1), "#7f7b70", 0.42, seed + 1
    )


def globes(table: Table, places: Places) -> Table:
    """The globes: a flat of ochre, belts with ends that miss, a pale zone, and the turn of the ball in thin wash."""
    sheet = table.page.sheet
    outlines = [study.globe() for study in table.nights]
    inside = table.mask(outlines, miss=1.3, seed=5)
    table = table.opaque(inside, "#d5b679", 0.96, 5)
    zone = [band(study, -8, 8) for study in table.nights]
    table = table.opaque(table.mask(zone, miss=2.2, seed=6) * inside, "#efe0b8", 0.75, 6)
    rng = np.random.default_rng(SEED + 3)
    for n, (pair, strength, colour) in enumerate(BELTS):
        shapes = [
            band(study, south + rng.normal(0, 1.6), north + rng.normal(0, 1.6))
            for study in table.nights
            for south, north in pair
        ]
        table = table.opaque(
            table.mask(shapes, miss=2.8, seed=10 + n) * inside, colour, strength, 10 + n
        )
    # The brush leaves its strokes, along the belts, and stops short of the edge.
    for n, (count, strength, colour) in enumerate(STREAKS):
        lines = []
        for study in table.nights:
            for _ in range(count):
                start = int(rng.integers(6, 34))
                lines.append(
                    study.parallel(rng.uniform(-62, 62))[start : start + int(rng.integers(8, 24))]
                )
        pen = Pen(width_px=3.4, vary=0.6, lift_px=16, lift_to=0.15)
        table = table.drawn(
            [line for line in lines if len(line) > SHORT], pen, colour, strength, 14 + n
        )
    # The turn of the ball is a brown wash round its edge, and a second nearer the edge: two steps and no gradient.
    stray = 0.10 * (sheet.noise(22.0, 2, np.random.default_rng(SEED + 5)) - 0.5)
    options = WashOptions(wobble=1.2, dry=1.6, rim_px=4.0, gran=0.35, uneven=0.4)
    step = 0.30 + 0.38 * ramp(places.rho + stray, 0.925, 0.945)
    shade = wash(
        inside * ramp(places.rho + stray, ROUNDS - 0.01, ROUNDS + 0.01),
        sheet,
        body=step,
        pool=0.06,
        options=options,
    )
    return dataclasses.replace(table, page=table.page.glaze([layer(shade, "#4d3a2c")]))


def storm(table: Table) -> Table:
    """The great storm of the winter of 2010, a white train of cloud round the north of one globe and of no other."""
    rng = np.random.default_rng(SEED + 8)
    touches, breadths = [], []
    for study in (night for night in table.nights if night.day.year == STORM_YEAR):
        for _ in range(26):
            start = rng.uniform(4, 50)
            touches.append(
                study.parallel(STORM_NORTH + rng.normal(0, 2.0))[
                    int(start) : int(start) + rng.integers(4, 9)
                ]
            )
            breadths.append(np.array([0.5, 1.0, 0.7]) * rng.lognormal(0, 0.35))
        # Its head, which is thicker and rounder than what it trails.
        touches.append(study.parallel(STORM_NORTH + 1)[20:26])
        breadths.append(np.array([1.2, 2.6, 1.0]))
    scale = table.page.sheet.scale
    laid = ink_lines(
        [touch * scale for touch in touches],
        Pen(width_px=3.6, vary=0.5),
        table.page.sheet,
        seed=12,
        widths=breadths,
    )
    return dataclasses.replace(table, page=table.page.glaze([body(0.85 * laid, "#fbf6e6")]))


def crossings(table: Table) -> Table:
    """The dark line, fine and sure, where the near side of the rings passes in front of the globe."""
    lines = []
    for study in (night for night in table.nights if abs(night.tilt) > CLOSED):
        for radius in (OUTER[1], BRIGHT[0]):
            reach = np.degrees(np.arccos(min(0.97 / radius, 1)))
            path = study.ellipse(radius * 1.004, 180 + reach, 360 - reach)
            from_middle = path - study.middle
            polar = np.hypot(FLAT * np.cos(np.radians(study.tilt)), np.sin(np.radians(study.tilt)))
            turn = np.radians(study.lean)
            across = from_middle[:, 0] * np.cos(turn) - from_middle[:, 1] * np.sin(turn)
            up = -from_middle[:, 0] * np.sin(turn) - from_middle[:, 1] * np.cos(turn)
            on = np.hypot(across, up / polar) < 0.97 * study.breadth / 2 * PITCH
            if on.sum() > SHORT:
                lines.append(path[on])
    return table.drawn(
        lines, Pen(width_px=2.6, vary=0.5, lift_px=10, lift_to=0.3), "#3b2a20", 0.8, 13
    )


def edges(table: Table) -> Table:
    """The rings when they are a line: a touch of the finest brush from tip to tip, that gives out here and there."""
    rng = np.random.default_rng(SEED + 4)
    thin = [study for study in table.nights if abs(study.tilt) < CLOSED]
    lines = []
    for study in thin:
        for side in (-1, 1):
            stops = np.sort(rng.uniform(1.03, 2.27, 3))
            for a, b in ((1.02, stops[0]), (stops[0] + 0.03, stops[1]), (stops[1] + 0.05, 2.27)):
                x = np.linspace(a, b, 12) * side
                lines.append(study.place(x, rng.normal(0, 0.006, 12)))
    return table.drawn(
        lines, Pen(width_px=3.0, vary=0.6, lift_px=14, lift_to=0.3), "#fbfaf6", 0.9, 7
    )


def pencil(table: Table) -> Table:
    """The lines each was drawn from: along the rings and along the pole, run on past the paint."""
    lines = []
    for n, study in enumerate(table.nights):
        size = study.breadth / 2 * PITCH
        for x, up in (
            ((-3.15, -2.5), (0, 0)),
            ((2.5, 3.1), (0, 0)),
            ((0, 0), (1.35, 1.75)),
            ((0, 0), (-1.75, -1.35)),
        ):
            line = study.place(np.array(x, float), np.array(up, float) * 76 / size)
            lines += redraw_line(line, Looseness(sway_px=0.8, ends_px=9, shift_px=0.8), seed=n)
    return table.drawn(lines, Pen.pencil(2.0), "#4b4f55", 0.75, 9)


def words(nights: list[Study], scale: float) -> tuple[list[Setting], list[Setting]]:
    """The pencilled dates and figures, and the title and the note in ink."""
    rng = np.random.default_rng(SEED + 6)
    dates = []
    for study in nights:
        x, y = study.middle + np.array([-236, 201]) + rng.normal(0, 3, 2)
        face = "S." if study.tilt < 0 else "N."
        day = f"{study.day.year} {MONTHS[study.day.month - 1]} {study.day.day}"
        figures = (
            f"{face} {abs(study.tilt):.1f}\N{DEGREE SIGN}  {study.breadth:.1f}\N{DOUBLE PRIME}"
        )
        dates.append(Setting(day, 40 * scale, anchor=(x * scale, y * scale), face=NOTE))
        dates.append(
            Setting(
                figures,
                35 * scale,
                anchor=((x + 472) * scale, (y + 38) * scale),
                align="end",
                face=NOTE,
            )
        )
    title = Setting(
        "Saturn for thirty years",
        104 * scale,
        anchor=(190 * scale, 2826 * scale),
        face="copperplate",
    )
    note = Setting(NOTES, 37 * scale, anchor=(196 * scale, 2912 * scale), face=NOTE)
    return dates, [title, *paragraph(note, 2600 * scale, leading=1.34)]


def main(out_dir: Path, size: int = PAINTED) -> Path:
    """Paint the page."""
    page = toned_page((WIDTH, HEIGHT), "blue_grey", seed=SEED, scale=size / WIDTH)
    nights = studies()
    table = rings(night_behind(pencil(Table(page, nights))), "far")
    globe = storm(globes(table, Places.of(page.sheet, nights)))
    table = edges(crossings(rings(globe, "near")))
    dates, below = words(nights, page.sheet.scale)
    image = inscribe(table.page.image, dates, page.sheet, PENCILLED, seed=SEED)
    image = inscribe(image, below, page.sheet, PENNED, seed=SEED)
    return dataclasses.replace(page, image=image).write(out_dir / "saturn-years.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", PAINTED)
