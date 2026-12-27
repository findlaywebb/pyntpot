"""Antarctica in white body colour on blue paper.

The paper is the middle tone and the sea. A thin film of white says where the ice is, and then the brush goes the way the ice goes:
every stroke starts high on the ice sheet and runs down it towards the coast. It is loaded where the light falls and dry where the
ground turns from it, so that the far slopes are nearly paper, with a little blue let into them while they are damp. The floating
shelves are a flatter, greyer white. The mountains that come through the ice are black chalk on their dark sides.

The light is on slopes made far steeper than they are: `STEEPER` says how much.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/antarctica_ice.py out/`; it writes `out/antarctica-ice.png`.
"""

import dataclasses
from pathlib import Path
from typing import Self

import numpy as np
from chalk_kit import CHALKED, body, gouache
from globe_kit import DATA, Earth, eased, lettered
from painting_kit import paint_from_command
from wet_kit import Easel, Paper

from pyntpot.atlas import MapPanel
from pyntpot.ink import (
    PAPERS,
    BrushStroke,
    Colour,
    Dip,
    Tuft,
    blurred,
    lay_strokes,
    pastel,
    pigment,
    resized,
    rgb,
)
from pyntpot.letters import Setting

#: The picture's width in pixels.
SIZE = 2700
PAPER = Paper(full=2700, tall=0.80, kind="rough", tint="#6d8698")
SEED = 1820
#: The circle of the map, in shares of the picture's width: its middle, and how far 30 degrees from the pole is.
MIDDLE, REACH = (0.545, 0.395), 0.53
#: Which way the light comes from over the sheet, right and down.
LIGHT = np.array([-0.70, -0.71])
#: The white of the film, the loaded one, the greyer one of the shelves, and the black chalk of the rock.
THIN, LOADED, SHELF, ROCK = "chinese_white", "titanium_white", "#c9d2d5", "#262a31"

#: The Earth's radius in metres, and how many times steeper than they are the slopes are made for the light: the small swells of the ice,
#: its great domes, and the mountains. Inland the ice falls a few metres in a kilometre, and lit as it is it would be one flat white.
EARTH_M, STEEPER = 6_371_000, (240, 520, 67)
#: How much of a cell is ice where the brush starts and stops, and how much is rock where the chalk does.
ASHORE, BARE = 0.45, 0.10


@dataclasses.dataclass(frozen=True)
class Layer:
    """One going over of the ice with one brush.

    Attributes:
        apart: How far from one stroke to the next, in cells of the board.
        long: The shortest and the longest stroke, in cells.
        width: The brush's width in pixels.
        least: The light under which it stays dry, and `full` that in which it is loaded.
        load: How thick the white is then.
    """

    apart: float
    long: tuple[float, float]
    width: float
    least: float
    full: float
    load: float


#: The going over with thin white, and the last touches with thick.
THINNED = (Layer(8, (16, 48), 44, 0.42, 0.90, 0.20), Layer(6, (12, 38), 22, 0.60, 1.0, 0.34))
TOUCHED = (
    Layer(7.5, (12, 46), 21, 0.70, 0.96, 0.30),
    Layer(8, (10, 40), 14, 0.78, 0.98, 0.52),
    Layer(10, (8, 26), 9, 0.87, 1.0, 0.95),
)
#: The same with blue where the light does not reach, told by the want of light.
SHADED = (Layer(9, (14, 44), 62, 0.50, 1.0, 0.055),)


@dataclasses.dataclass(frozen=True)
class Ice:
    """What is under each cell of the board: `high` in metres, and shares from 0 to 1 of the rest."""

    earth: Earth
    high: np.ndarray
    sheet: np.ndarray
    shelf: np.ndarray
    light: np.ndarray
    rock: np.ndarray
    down: np.ndarray
    steep: np.ndarray

    @classmethod
    def under(cls, earth: Earth) -> Self:
        """Read off the survey, and lit from one side."""
        read = {key: _read(earth, key) for key in ("height", "ground", "shelf")}
        thick = np.maximum(read["height"] - read["ground"], 0) * (1 - read["shelf"])
        shelf = eased(blurred(read["shelf"], 0.8), 0.35, 0.65)
        sheet = eased(blurred((thick > 0) & (read["height"] > 0), 0.8), 0.35, 0.65) * (1 - shelf)
        high = np.where(sheet + shelf > BARE / 2, np.maximum(read["height"], 0), 0)
        cell_m = EARTH_M / earth.panel.px_each * PAPER.full / high.shape[1]
        small, large = (times / cell_m for times in STEEPER[:2])
        light = 0.62 * _lit(blurred(high, 1.6), small) + 0.38 * _lit(blurred(high, 5.0), large)
        bare = eased(thick, 520, 60) * eased(read["height"], 250, 700) * (1 - shelf)
        rugged = eased(np.hypot(*np.gradient(blurred(read["ground"], 1.0))), 60, 260)
        fall = np.stack(np.gradient(blurred(high, 4.5))[::-1], axis=-1)
        rock = eased(blurred(bare * rugged, 1.3), 0.04, 0.45)
        steep = np.stack(np.gradient(blurred(read["height"], 1.2))[::-1], axis=-1)
        return cls(earth, high, sheet, shelf, light, rock, -fall, -steep)


def _read(earth: Earth, key: str, *, fine: bool = False) -> np.ndarray:
    """One of the survey's fields under the sheet. It goes round the pole, so its last columns are given again before its first."""
    seen, more = np.load(DATA / "relief-antarctica.npz"), 4
    west, south, east, north = seen["box"]
    field = np.pad(seen[key].astype(np.float32), ((0, 0), (more, more)), mode="wrap")
    wide = more * (east - west) / seen[key].shape[1]
    if fine:
        # Longitude jumps from 180 to -180, so it is not what is carried between the board's cells.
        sheet, turn = earth.easel.sheet, np.radians(earth.lng)
        parts = (np.sin(turn), np.cos(turn), earth.lat)
        sine, cosine, lat = (resized(v.astype(np.float32), w=sheet.w, h=sheet.h) for v in parts)
        earth = dataclasses.replace(earth, lng=np.degrees(np.arctan2(sine, cosine)), lat=lat)
    return earth.read(field, (west - wide, south, east + wide, north))


def _lit(high: np.ndarray, steep: float) -> np.ndarray:
    """How much light each place of a surface has, 0 to 1, when heights are made so many times too steep: level ground has 0.7."""
    down, right = np.gradient(high)
    toward = -(right * LIGHT[0] + down * LIGHT[1]) * steep
    return np.clip(0.70 * (1 + toward) / np.sqrt(1 + steep**2 * (right**2 + down**2)), 0, 1)


def _at(field: np.ndarray, places: np.ndarray) -> np.ndarray:
    """A field of the board at places of the board."""
    row = np.clip(places[:, 1].astype(int), 0, field.shape[0] - 1)
    column = np.clip(places[:, 0].astype(int), 0, field.shape[1] - 1)
    return field[row, column]


def _ways(
    ice: Ice, apart: float, long: tuple[float, float], hand: np.random.Generator
) -> list[np.ndarray]:
    """Ways down the ice from places so many cells apart, each `long` cells or less, before the coast."""
    h, w = ice.high.shape
    rows, columns = np.mgrid[0 : h / apart, 0 : w / apart].reshape(2, -1)
    starts = (np.stack([columns, rows], 1) + hand.uniform(-0.2, 1.2, (rows.size, 2))) * apart
    starts = starts[_at(ice.sheet, starts) > ASHORE]
    ways = []
    for start in hand.permutation(starts):
        steps, place, way = round(hand.uniform(*long) / 2), start, [start]
        heading = np.zeros(2)
        for _ in range(steps):
            fall = _at(ice.down, place[None])[0]
            heading = 0.6 * heading + 0.4 * fall / max(np.hypot(*fall), 1e-3)
            place = place + 2 * heading / max(np.hypot(*heading), 1e-3)
            if _at(ice.sheet, place[None])[0] < ASHORE:
                break
            way.append(place)
        line = np.array(way)
        # The hand does not turn back on itself, or set the brush down for a dot.
        if np.hypot(*(line[-1] - line[0])) > max(1.7 * len(line), long[0] / 2):
            ways.append(line)
    return ways


def _brushed(
    easel: Easel, ice: Ice, light: np.ndarray, layers: tuple[Layer, ...], *, run_px: float = 0.0
) -> np.ndarray:
    """Strokes down the ice, loaded by the light where they go. Over 0, `run_px` is how far wet ones run together."""
    sheet, hand = easel.sheet, easel.hand
    k = sheet.w / light.shape[1]
    density = np.zeros((sheet.h, sheet.w), np.float32)
    for layer in layers:
        strokes = []
        for way in _ways(ice, layer.apart, layer.long, hand):
            much = eased(_at(light, way), layer.least, layer.full)
            if much.mean() < hand.uniform(0.04, 0.30):
                continue
            lifts = np.sin(np.linspace(0.35, np.pi - 0.10, len(way))) ** 0.6
            dip = Dip(
                ink=float(
                    np.clip(layer.load * (0.35 + 0.8 * much.max()) * hand.uniform(0.7, 1.2), 0, 1)
                ),
                wet=float(hand.uniform(0.2, 0.6)),
                carry=float(hand.uniform(5, 13)),
            )
            stroke = BrushStroke(
                points=way * k,
                tuft=Tuft(
                    width_px=float(layer.width * hand.uniform(0.6, 1.3)), split=0.8, grain=0.5
                ),
                dip=dip,
                press=np.clip((0.15 + 1.0 * much) * lifts, 0.02, 1.2),
                lean=float(hand.uniform(-0.6, 0.6)),
                speed=0.6,
                seed=int(hand.integers(1 << 30)),
            )
            strokes.append(stroke)
        density = lay_strokes(density, strokes, sheet, run_px=run_px)
    return density


def _shade(easel: Easel, ice: Ice, light: np.ndarray, on_ice: np.ndarray) -> np.ndarray:
    """Thin blue on damp ice, which comes and goes as the ground turns from the light. Only the coast and the shelves end it."""
    sheet = easel.sheet
    damp = blurred(_brushed(easel, ice, 1 - light, SHADED, run_px=14), 26 * sheet.scale)
    turned = easel.carried(eased(1 - blurred(light, 7), 0.32, 0.78))
    return 1.25 * damp * turned * on_ice * (0.8 + 0.4 * sheet.height)


def _rocks(easel: Easel, ice: Ice) -> tuple[np.ndarray, np.ndarray]:
    """The mountains, their dark sides in black chalk and their light ones in white, each hatched down the slope."""
    sheet, k = easel.sheet, easel.sheet.scale
    rock, pixel_m = easel.carried(ice.rock), EARTH_M / ice.earth.panel.px_each / k
    lit = _lit(blurred(_read(ice.earth, "height", fine=True), 1.6 * k), STEEPER[2] / pixel_m)
    hatched = 0.38 + 0.85 * _hatched(easel, ice)
    dark = rock * eased(lit, 0.72, 0.10) * hatched
    pale = rock * eased(lit, 0.80, 0.98) * hatched
    chalk = pastel(
        np.clip(4 * dark, 0, 1),
        sheet,
        pressure=np.clip(0.70 * dark, 0, 1),
        rub=0.1,
        rub_angle=0.9,
        seed=3,
    )
    under = blurred(rock * eased(lit, 0.78, 0.25), 3 * k)
    chalk = np.maximum(
        chalk, pastel(under, sheet, pressure=0.42 * under, rub=0.9, rub_angle=0.9, seed=5)
    )
    return chalk, pastel(
        np.clip(4 * pale, 0, 1), sheet, pressure=np.clip(0.75 * pale, 0, 1), seed=4
    )


def _hatched(easel: Easel, ice: Ice) -> np.ndarray:
    """Lines of a chalk down the mountains' slopes, close together."""
    sheet, hand = easel.sheet, easel.hand
    k = sheet.w / ice.high.shape[1]
    strokes = []
    for place in _scattered(ice.rock > BARE, 1.9, hand):
        way = _along(ice.steep, place, float(np.clip(hand.lognormal(1.6, 0.45), 3, 14)))
        strokes.append(
            BrushStroke(
                points=(way + hand.normal(0, 0.15, way.shape)) * k,
                tuft=Tuft(width_px=float(hand.uniform(3, 7)), length=0.3, split=0.0),
                dip=Dip(ink=float(hand.uniform(0.4, 1.0)), carry=60.0),
                press=[(0.0, 0.6), (0.3, 1.0), (1.0, 0.1)],
                seed=int(hand.integers(1 << 30)),
            )
        )
    return lay_strokes(np.zeros((sheet.h, sheet.w), np.float32), strokes, sheet)


def _scattered(on: np.ndarray, apart: float, hand: np.random.Generator) -> list[np.ndarray]:
    """Places on a mask of the board, about so many cells from one another."""
    rows, columns = np.nonzero(on)
    taken: list[np.ndarray] = []
    for n in hand.permutation(rows.size):
        place = np.array([columns[n], rows[n]], float) + hand.uniform(-0.5, 0.5, 2)
        near = apart * hand.uniform(0.6, 1.5)
        if not taken or np.hypot(*(np.array(taken) - place).T).min() > near:
            taken.append(place)
    return taken


def _along(down: np.ndarray, place: np.ndarray, long: float) -> np.ndarray:
    """A way from a place so many cells down the fall of the ground."""
    way, heading = [place], np.zeros(2)
    for _ in range(max(round(long), 3)):
        fall = _at(down, way[-1][None])[0]
        heading = 0.5 * heading + 0.5 * fall / max(np.hypot(*fall), 1e-3)
        way.append(way[-1] + heading / max(np.hypot(*heading), 1e-3))
    return np.array(way)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the picture `size` pixels wide and return where it was written."""
    easel = Easel.of(PAPER, size, seed=SEED)
    easel.style = dataclasses.replace(
        PAPERS["blue_grey"], paper_hex=Colour(PAPER.tint), paper_vignette=0.10, paper_worn=0.12
    )
    sheet, w = easel.sheet, PAPER.full
    x, y, r = MIDDLE[0] * w, MIDDLE[1] * w, REACH * w
    earth = Earth.of(easel, MapPanel.about((x - r, y - r, x + r, y + r), (0, -90), 30))
    ice = Ice.under(earth)
    light = np.clip(ice.light + 0.06 * easel.clouds(18), 0, 1)
    on_ice, floating = _edges(earth)
    film = gouache(on_ice, sheet, thick=0.25, seed=1) * easel.carried(
        0.25 + 1.0 * eased(blurred(light, 5), 0.25, 0.85)
    )
    easel.layers.append(body(film, THIN))
    easel.layers.append(body(gouache(floating, sheet, thick=0.42, seed=2), SHELF))
    blue = pigment("indigo")
    easel.layers.append(
        (_shade(easel, ice, light, on_ice), rgb(blue.colour), blue.transparency or 0.0)
    )
    easel.layers.append(body(_brushed(easel, ice, light, THINNED), THIN))
    dark, pale = _rocks(easel, ice)
    easel.layers.append(body(dark, ROCK))
    easel.layers.append(body(pale, LOADED))
    easel.layers.append(body(_brushed(easel, ice, light, TOUCHED), LOADED))
    words = Setting(
        "ANTARCTICA", 40, anchor=(0.09 * w, 0.70 * w), face="engraver-roman", tracking=0.34
    )
    return lettered(easel, out_dir / "antarctica-ice.png", words, CHALKED)


def _edges(earth: Earth) -> tuple[np.ndarray, np.ndarray]:
    """Where the ice sheet stands on the ground and where it floats, on the sheet, each with a cut edge."""
    k = earth.easel.sheet.scale
    height, shelf = (_read(earth, key, fine=True) for key in ("height", "shelf"))
    whole = eased(blurred(eased(height, 2, 24), 2.4 * k), 0.40, 0.60)
    floating = eased(blurred(shelf, 2.4 * k), 0.42, 0.58)
    return whole * (1 - floating), floating


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
