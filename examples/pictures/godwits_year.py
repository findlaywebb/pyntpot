"""The godwits' year: where eighteen birds went between one summer in New Zealand and the next.

The Pacific is painted wet, as most of the sheet, and the land is what the brush went round. Over it go the flights the
birds' recorders tell of, each the shortest way over the Earth from one stop to the next, in an ink for its season. The
bird is in the corner, from `godwit_study`.

It takes `size=`, the picture's width in pixels; the picture is nearly as high. Run it with
`uv run python examples/pictures/godwits_year.py out/`; it writes `out/godwits-year.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from globe_kit import PRUSSIAN_BLUE
from godwit_study import piece, study
from godwits_words import HAND, birds, places, seasons, text
from painting_kit import paint_from_command

from pyntpot import atlas, charts
from pyntpot.ink import (
    Canvas,
    Colour,
    Looseness,
    PaperStyle,
    Pen,
    PigmentLayer,
    Sheet,
    WetWash,
    blurred,
    composite,
    filled,
    ink_lines,
    paper_plate,
    ramp,
    redraw_line,
    resized,
    rgb,
    save_image,
)
from pyntpot.letters import Setting, inscribe

SIZE, HIGH = 3000, 2960
SEED = 7
TABLE = Path(__file__).parent / "data" / "atlas" / "godwits.npz"
PAPER = PaperStyle(
    paper_hex=Colour("#f3ead6"),
    paper_foxing=0.0,
    paper_edge="aged",
    paper_vignette=0.16,
    paper_worn=0.10,
    paper_pulp=0.05,
    paper_tooth=0.04,
)
SEPIA, GRAPHITE = "#3a2a1f", "#6d6a69"
#: The ink of each season's flight: north in March, on to Alaska in May, home in September.
MARCH, MAY, HOME = "#7c4c06", "#a2341a", "#1f2a55"
#: Where the map is on the sheet.
MAP = (0.0, 70.0, 3000.0, 2450.0)
#: What the map has of other seas, and the brush leaves as paper: beyond Mexico, beyond Canada and beyond Siberia.
OTHERS = (
    ((-127, 85), (-127, 66), (-100, 50), (-99.5, 32), (-99, 19), (-95, 17.2), (-90, 15.5), (-84, 10.5), (-81, 8.6),
     (-77, 8.6), (-60, 5), (-10, 5), (-10, 85)),
    ((50, 66), (150, 68), (150, 85), (50, 85)),
)  # fmt: skip
#: The smallest island that is drawn, and the largest that is drawn with care, across.
_LEAST_PX, _ISLET_PX = 14, 70
#: How near the edge of the sheet nothing is painted, and how far past the end of the sea a coast is still drawn.
_MARGIN_PX, _PAST_PX = 34, 25
_HALF = 0.5
#: Where the bird's piece of the page begins, and how many pixels one of its units is.
BIRD_AT, BIRD_UNIT = (2080.0, 2010.0), 0.70


@dataclasses.dataclass(frozen=True)
class Flights:
    """The flights of the table: where each leaves and lands, its bird, its days and kilometres, and its season."""

    leaves: np.ndarray
    lands: np.ndarray
    bird: np.ndarray
    days: np.ndarray
    km: np.ndarray
    season: np.ndarray

    @classmethod
    def read(cls, table: Path) -> "Flights":
        """The flights between two stops. The season is 0 north to the Yellow Sea, 1 on to Alaska, 2 home, and 3 about Alaska."""
        with np.load(table, allow_pickle=False) as held:
            at, first = held["stop_at"].astype(float), held["flight_from"].astype(int)
            leaves, lands = at[first], at[first + 1]
            east = leaves[:, 0] > 0
            season = np.select([lands[:, 1] < 0, lands[:, 0] > 0, east], [2, 0, 1], 3)
            days, km = held["flight_days"], held["flight_km"]
            return cls(leaves, lands, held["stop_bird"][first], days, km, season)


def the_map() -> atlas.MapPanel:
    """The whole Pacific from the Yellow Sea to Mexico and from the Arctic to the Southern Ocean, every area true."""
    flat = atlas.Azimuthal((188, 12), 150)
    return atlas.MapPanel.between(MAP, lngs=(119, 259), lats=(-48, 69), projection=flat)


def _slow(sheet: Sheet, across: float, seed: int) -> np.ndarray:
    """Smooth noise over the sheet, `across` lumps to its width, with a mean of 0 and a spread of 1."""
    rng = np.random.default_rng(seed)
    out = np.zeros((sheet.h, sheet.w), np.float32)
    for octave in range(3):
        n = max(round(across * 2**octave), 2)
        high = max(round(n * HIGH / SIZE), 2) + 2
        cells = rng.normal(0, 1, (high, n + 2)).astype(np.float32)
        out += resized(cells, w=sheet.w, h=sheet.h) / 1.8**octave
    return (out - out.mean()) / out.std()


def _foot(x: np.ndarray) -> np.ndarray:
    """How far down the sheet the sea comes, which is less on the right, where the bird stands."""
    return 2400 - 330 * ramp(x, 1650, 2300)


def _water(on: atlas.MapPanel, sheet: Sheet) -> tuple[np.ndarray, np.ndarray]:
    """Where the brush lays the sea, and how far each pixel of it is from where it gives out, in full-size pixels.

    It lays the Pacific and the seas that open on it. What the map has of others is left as paper.
    """
    k = sheet.scale
    land = blurred(on.mask((), sheet), 3.2 * k)
    y, x = np.mgrid[: sheet.h, : sheet.w].astype(np.float32) / k
    others = [ring * k for bounds in OTHERS for ring in on.shapes(bounds)]
    # The brush keeps off the edge of the sheet, by more in one place than in another, and off the corner of the bird.
    inside = np.minimum.reduce([x - 125, y - 165, 2905 - x, _foot(x.astype(np.float64)) - y])
    inside = inside + 34 * _slow(sheet, 9, 3) + 9 * _slow(sheet, 46, 4)
    margin = np.minimum(x, y - MAP[1]) < _MARGIN_PX
    inside = np.where(margin | (filled(others, w=sheet.w, h=sheet.h) > 0), -99, inside)
    return ((land < _HALF) & (inside > 0)).astype(np.float32), inside


def sea(on: atlas.MapPanel, sheet: Sheet) -> list[PigmentLayer]:
    """The sea, worked wet: a pale wash all over, colour let into it in clouds, and water run back into it as it dries."""
    cover, inside = _water(on, sheet)
    clouds, small = _slow(sheet, 2.6, 11), _slow(sheet, 12, 12)
    gives_out = 0.25 + 0.75 * ramp(inside, 0, 330)
    wet = WetWash(sheet, tilt=(0.03, 0.08), seed=SEED)
    wet.fill(cover, {PRUSSIAN_BLUE: 0.058 * gives_out, "cerulean": 0.03 * gives_out}, water=1.0)
    wet.wait(0.04)
    deep = np.clip(0.42 + 0.80 * clouds + 0.16 * small, 0, 2.2) * gives_out * cover
    wet.fill(cover, {PRUSSIAN_BLUE: 0.055 * deep, "ultramarine": 0.018 * deep}, water=0.3)
    wet.wait(0.72)
    # Three places where a wet brush was set down too soon.
    y, x = np.mgrid[: sheet.h, : sheet.w].astype(np.float32) / sheet.scale
    lumps = 0.30 * _slow(sheet, 14, 15) + 0.16 * _slow(sheet, 40, 16)
    drops = np.zeros_like(cover)
    for cx, cy, wide, high in ((2560, 1660, 170, 90), (560, 2290, 230, 60), (1080, 660, 60, 26)):
        drops = np.maximum(drops, np.hypot((x - cx) / wide, (y - cy) / high) + lumps < 1)
    wet.fill(drops * cover, {}, water=2.2)
    return wet.dry()


def _inked(page: np.ndarray, density: np.ndarray, colour: str) -> np.ndarray:
    """The page with an ink on it."""
    return page + (rgb(colour) - page) * density[..., None]


def _runs(line: np.ndarray, kept: np.ndarray) -> list[np.ndarray]:
    """The stretches of a line whose points are kept."""
    runs = np.split(np.arange(len(line)), np.flatnonzero(np.diff(kept.astype(int))) + 1)
    return [line[run] for run in runs if kept[run[0]] and len(run) > 1]


def set_out(on: atlas.MapPanel, sheet: Sheet) -> np.ndarray:
    """The pencil the map was set out in, under the wash: every thirtieth degree, and a line for each row of the title."""
    k = sheet.scale
    net = atlas.Graticule(on, every=30, rim=None).drawn(charts.COPPER_ENGRAVING).lines[0].lines
    lines = [part for line in net for part in _runs(line, line[:, 1] < _foot(line[:, 0]) + 60)]
    lines = [*lines, *(np.array([(1940, y), (2890, y)], float) for y in (215, 302, 386))]
    loose = Looseness(sway_px=0.6, sway_cell_px=200, ends_px=16, pull_px=1100, pull_gap_px=8)
    strokes = [part * k for line in lines for part in redraw_line(line, loose, seed=SEED)]
    return ink_lines(strokes, dataclasses.replace(Pen.pencil(1.8), ink=0.34), sheet, seed=SEED)


def coasts(on: atlas.MapPanel, sheet: Sheet) -> np.ndarray:
    """The coasts, drawn again by hand: small bays rounded off, small islands left out, and given up near the edge of the sheet."""
    drawn = atlas.Land(on, borders=None, lakes=False).drawn(charts.COPPER_ENGRAVING).lines[0].lines
    _, inside = _water(on, sheet)
    k, kept = sheet.scale, []
    for line in drawn:
        if np.ptp(line, axis=0).max() < _LEAST_PX:
            continue
        x, y = (np.asarray(line) * k).astype(int).T
        room = inside[np.clip(y, 0, sheet.h - 1), np.clip(x, 0, sheet.w - 1)] > -_PAST_PX
        kept += _runs(line, room)
    loose = Looseness(
        simplify_px=2.6, sway_px=0.9, sway_cell_px=26, tremor_px=0.35, pull_px=300, pull_gap_px=6
    )
    islet = Looseness(simplify_px=0.8, sway_px=0.5, sway_cell_px=18, corner_px=3, ends_px=2)
    strokes = [
        part * k
        for line in kept
        for part in redraw_line(
            line, loose if np.ptp(line, axis=0).max() > _ISLET_PX else islet, seed=SEED
        )
    ]
    pen = dataclasses.replace(
        Pen.pointed(2.1), ink=0.86, vary=0.3, dip_px=900, drain=0.45, skip=0.35
    )
    return ink_lines(strokes, pen, sheet, seed=SEED)


def ways(on: atlas.MapPanel, flights: Flights, season: int) -> list[np.ndarray]:
    """The lines of a season's flights, in full-size pixels."""
    pairs = np.stack([flights.leaves, flights.lands], 1)[flights.season == season]
    return [line for pair in pairs for line in on.lines(pair)]


def flown(page: np.ndarray, on: atlas.MapPanel, sheet: Sheet, flights: Flights) -> np.ndarray:
    """The page with every flight and every stop on it."""
    k = sheet.scale
    loose = Looseness(sway_px=0.9, sway_cell_px=170, tremor_px=0.12, pull_px=900, pull_gap_px=5)
    pencil = dataclasses.replace(Pen.pencil(1.6), ink=0.6)
    fine = dataclasses.replace(
        Pen.pointed(2.7), ink=0.9, dip_px=3200, drain=0.28, vary=0.24, lift_px=40, skip=0.12
    )
    for season, ink, pen in (
        (3, GRAPHITE, pencil),
        (0, MARCH, fine),
        (1, MAY, fine),
        (2, HOME, fine),
    ):
        lines = ways(on, flights, season)
        strokes = [part * k for line in lines for part in redraw_line(line, loose, seed=SEED)]
        page = _inked(page, ink_lines(strokes, pen, sheet, seed=SEED + season), ink)
    places = np.unique(np.concatenate([flights.leaves, flights.lands]).round(1), axis=0)
    dots = [on.at(*place) * k for place in places]
    dot = dataclasses.replace(Pen.pointed(6.2), vary=0.3)
    return _inked(page, ink_lines(dots, dot, sheet, seed=SEED), SEPIA)


def lettered(page: np.ndarray, on: atlas.MapPanel, sheet: Sheet, flights: Flights) -> np.ndarray:
    """The page with its title, its names and its notes."""
    k = sheet.scale
    with np.load(TABLE, allow_pickle=False) as held:
        notes, leaders = birds(on, {name: held[name] for name in held.files})
    page = _inked(
        page, ink_lines([line * k for line in leaders], Pen.pointed(1.5), sheet, seed=SEED), SEPIA
    )
    flown_in = [ways(on, flights, season) for season in range(3)]
    words = [
        *seasons(flown_in, (MARCH, MAY, HOME), on),
        *places(on),
        *notes,
        *text(250, 2496, 1740),
    ]
    return inscribe(page, [_scaled(word, k) for word in words], sheet, HAND, seed=SEED)


def _scaled(word: Setting, k: float) -> Setting:
    """A setting in full-size pixels as render pixels."""
    anchor = None if word.anchor is None else (word.anchor[0] * k, word.anchor[1] * k)
    path = None if word.path is None else np.asarray(word.path) * k
    return dataclasses.replace(word, size=word.size * k, anchor=anchor, path=path)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the godwits' year into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `godwits-year.png`.
    """
    scale = size / SIZE
    sheet = Sheet(w=size, h=round(HIGH * scale), gran_px=4.0, seed=SEED, kind="cold", scale=scale)
    on, flights = the_map(), Flights.read(TABLE)
    page = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), PAPER)
    page = _inked(page, set_out(on, sheet), GRAPHITE)
    page = composite(sea(on, sheet), page, PAPER)
    page = _inked(page, coasts(on, sheet), SEPIA)
    page = flown(page, on, sheet, flights)
    bird = piece(BIRD_UNIT, scale, SEED)
    left, top = (round(at * scale) for at in BIRD_AT)
    spot = slice(top, top + bird.sheet.h), slice(left, left + bird.sheet.w)
    page[spot] = study(page[spot], bird, PAPER, 5)
    page = lettered(page, on, sheet, flights)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "godwits-year.png"
    save_image(np.clip(page, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
