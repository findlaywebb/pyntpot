"""What a painted Earth is made from: a globe set on a wet easel, and the numbers of the ground read off it.

`Earth` puts a `pyntpot.atlas.MapPanel` over an `Easel` of the wet kit, so that every cell of its board knows its
longitude and latitude, and `Earth.read` looks a survey up there. `Ground` turns the colour of the land, seen from space, into how
much a painter would take of each tube, and `sea_depths` says how deep the water is.

It is a helper, not a picture.
"""

import dataclasses
import logging
from collections.abc import Sequence
from functools import cached_property
from pathlib import Path
from typing import Self

import numpy as np
from abstract_kit import grain, sampled
from wet_kit import Easel, Paper

from pyntpot.atlas import Land, MapPanel
from pyntpot.charts import GOUACHE
from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    Pigment,
    PigmentLayer,
    blurred,
    composite,
    edge_distance,
    paper_plate,
    resized,
    save_image,
)
from pyntpot.letters import InkingStyle, Setting, inscribe

logger = logging.getLogger(__name__)

#: The blue of old atlases, which stains the paper where cerulean and ultramarine settle in its hollows.
PRUSSIAN_BLUE = Pigment(
    name="prussian_blue", colour=Colour("#1c4872"), transparency=0.05, colour_index="PB27"
)

#: Where the surveys are.
DATA = Path(__file__).parent / "data" / "atlas"
#: The whole Earth: its west, south, east and north.
EVERYWHERE = (-180, -90, 180, 90)


def eased(value: np.ndarray, low: float, high: float) -> np.ndarray:
    """0 under `low`, 1 over `high`, and an easy curve between; it falls when `high` is the lower."""
    t = np.clip((value - low) / (high - low), 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def studio_sheet(paper: Paper, size: int, *, seed: int) -> Easel:
    """An easel with a clean sheet on it, a little toned at some corners and not all round."""
    easel = Easel.of(paper, size, seed=seed)
    easel.style = PaperStyle(
        paper_hex=easel.style.paper_hex,
        paper_edge="aged",
        paper_vignette=0.07,
        paper_worn=0.1,
        paper_foxing=0.0,
        paper_pulp=0.06,
    )
    return easel


def scaled(layers: list[PigmentLayer], by: np.ndarray) -> list[PigmentLayer]:
    """The dry layers with so much of each left at every pixel."""
    out: list[PigmentLayer] = []
    for layer in layers:
        if layer[0] is None:
            continue
        left = np.clip(layer[0] * by, 0, 1)
        out.append((left, layer[1]) if len(layer) == 2 else (left, layer[1], layer[2]))  # noqa: PLR2004
    return out


def lettered(easel: Easel, path: Path, words: Setting, how: InkingStyle) -> Path:
    """Lay every wash that has dried over the paper, letter it, save the picture and return where.

    The words are set in the paper's own pixels, as a map on it is.
    """
    sheet, k = easel.sheet, easel.sheet.scale
    # The water knows nothing smaller than its own cells. The ground pigment has a grain finer than that.
    speck = 1 + 0.085 * grain(np.random.default_rng(sheet.seed), (sheet.h, sheet.w), 2.6)
    layers = scaled(easel.layers, speck)
    paper = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), easel.style)
    image = np.clip(composite(layers, paper, easel.style), 0, 1)
    if words.anchor is not None:
        anchor = (words.anchor[0] * k, words.anchor[1] * k)
        words = dataclasses.replace(words, size=words.size * k, anchor=anchor)
    path.parent.mkdir(parents=True, exist_ok=True)
    save_image(np.clip(inscribe(image, [words], sheet, how, seed=sheet.seed), 0, 1), path)
    logger.info("wrote %s", path)
    return path


@dataclasses.dataclass(frozen=True)
class Earth:
    """A map on an easel: `lng` and `lat` are each board cell's place, and `on` says which cells have one."""

    easel: Easel
    panel: MapPanel
    lng: np.ndarray
    lat: np.ndarray
    on: np.ndarray

    @classmethod
    def of(cls, easel: Easel, panel: MapPanel, *, stray: float = 0.0) -> Self:
        """The places under the board. `stray` is how far a brush strays from them, as a share of the picture's width."""
        wide = easel.sheet.w / easel.sheet.scale
        x = easel.x + stray * (0.8 * easel.clouds(9) + 0.6 * easel.clouds(34))
        y = easel.y + stray * (0.8 * easel.clouds(9) + 0.6 * easel.clouds(34))
        lng, lat = panel.read(np.stack([x.ravel(), y.ravel()], axis=1) * wide)
        there = np.isfinite(lng).reshape(x.shape)
        return cls(easel, panel, *(np.nan_to_num(v).reshape(x.shape) for v in (lng, lat)), there)

    def read(
        self, survey: np.ndarray, box: Sequence[float] = EVERYWHERE, *, fine: bool = False
    ) -> np.ndarray:
        """A survey, the north first, at each cell of the board, or when `fine` at each pixel of the sheet.

        `box` is the west, south, east and north of the survey, in degrees.
        """
        (h, w), (west, south, east, north) = survey.shape, box
        lng, lat, sheet = self.lng, self.lat, self.easel.sheet
        if fine:
            lng, lat = (resized(v.astype(np.float32), w=sheet.w, h=sheet.h) for v in (lng, lat))
        across = (lng - west) / (east - west) * w - 0.5
        return sampled(survey, across, (north - lat) / (north - south) * h - 0.5)

    @cached_property
    def inland(self) -> np.ndarray:
        """How far each pixel of the sheet is inside the coast, in full-size pixels, and under 0 at sea.

        A brush has no use for the smallest bays: the coast is drawn as a point 6 pixels wide would.
        """
        sheet = self.easel.sheet
        land = self.panel.mask(self.panel.countries, sheet)
        away = edge_distance(blurred(land, 3.2 * sheet.scale)) / sheet.scale
        # The outlines have no lakes in them. The survey has no colour for one, and is two cells of it wide at its shore.
        known = (np.load(DATA / "ground-world.npz")["colour"].sum(axis=2) > 0).astype(np.float32)
        cell_px = np.radians(180 / len(known)) * self.panel.px_each
        shore = (self.read(blurred(known, 0.7)) - 0.42) * 2 * cell_px
        # Near the coast it is not a lake, but a cell that is mostly sea.
        lake = np.where(away > 1.2 * cell_px, resized(shore, w=sheet.w, h=sheet.h), np.inf)
        return np.minimum(away, lake).astype(np.float32)

    def cut(self, inside: np.ndarray, kept_px: float | np.ndarray) -> np.ndarray:
        """Where a brush goes that keeps clear of an edge by so much, on the sheet; both are in the paper's own pixels."""
        sheet = self.easel.sheet
        if isinstance(kept_px, np.ndarray):
            kept_px = resized(kept_px, w=sheet.w, h=sheet.h)
        return np.clip((inside - kept_px) * sheet.scale + 0.5, 0, 1).astype(np.float32)

    def coast(self, least_px: float) -> list[np.ndarray]:
        """The coasts as lines on the sheet, but for islands less than `least_px` across."""
        drawn = Land(self.panel, borders=None, lakes=False).drawn(GOUACHE).lines
        lines = [line for some in drawn for line in some.lines]
        return [line for line in lines if np.ptp(line, axis=0).max() > least_px]


@dataclasses.dataclass(frozen=True)
class Ground:
    """What the ground is like at each cell of a board, each a share from 0 to 1.

    Attributes:
        sand: Bare and bright.
        pale: How bright the sand is: 0 for a stony upland and 1 for a sea of dunes.
        red: Bare, and the colour of rust.
        forest: Dark and green.
        grass: What is between: steppe, savanna and fields.
        ice: White.
    """

    sand: np.ndarray
    pale: np.ndarray
    red: np.ndarray
    forest: np.ndarray
    grass: np.ndarray
    ice: np.ndarray

    @classmethod
    def under(cls, earth: Earth) -> Self:
        """Told by how bright a place is in July and by how much more red than green it gives back."""
        colour = np.load(DATA / "ground-world.npz")["colour"].astype(np.float32)
        colour = _spread_to_sea(colour)
        red, green, blue = (earth.read(colour[..., n]) for n in range(3))
        total = red + green + blue + 1e-3
        bright, ruddy = total / 765, (red - green) / total
        ice = eased(bright, 0.60, 0.80) * eased((red - blue) / total, 0.08, 0.03)
        sand = eased(bright, 0.22, 0.50) * (1 - ice)
        forest = (1 - eased(bright, 0.10, 0.36)) * eased(-ruddy, -0.05, 0.08)
        grass = np.clip(1 - sand - forest, 0, 1) * (1 - ice)
        return cls(
            sand, eased(bright, 0.46, 0.70), eased(ruddy, 0.055, 0.14) * sand, forest, grass, ice
        )


def _spread_to_sea(colour: np.ndarray) -> np.ndarray:
    """The survey with the colour of the nearest land carried a few cells out over the sea, which has none."""
    known = (colour.sum(axis=2) > 0).astype(np.float32)
    out = colour.copy()
    for reach in (0.8, 2.0, 5.0):
        weight = blurred(known, reach)
        near = np.stack([blurred(colour[..., n], reach) for n in range(3)], axis=2)
        near /= np.maximum(weight, 1e-4)[..., None]
        out = np.where(((out.sum(axis=2) == 0) & (100 * weight > 1))[..., None], near, out)
    return out


def heights() -> np.ndarray:
    """The height of the ground and the depth of the sea in metres, a sixth of a degree to a cell."""
    return np.load(DATA / "relief-world.npz")["height"].astype(np.float32)
