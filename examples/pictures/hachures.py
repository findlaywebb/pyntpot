"""Yr Wyddfa in hachures: a mountain drawn by nothing but the way its ground falls.

Before contours, maps showed hills with hachures: short strokes that run straight downhill,
closer and heavier where the ground is steep. `hatch` takes both from the land. Its tone is how
steep each place is, made darker where it faces away from a light in the north-west, and its
angle is the way the ground falls. `ink_lines` then inks every stroke, thick at the top and thin
at the foot, as an engraver's burin leaves it.

Where a name goes the tone is 0, so the hachures stop short of it, as they do on the old maps.
The lake is the one patch the heights hold dead level.

The heights are NASA's, one every arc second; `showpieces.toml` says where they are from. It takes
`size=`, the picture's width in pixels. Run it with `uv run python examples/pictures/hachures.py out/`; it
writes `out/hachures.png`.
"""

import dataclasses
import math
from pathlib import Path
from typing import Self

import numpy as np
from painting_kit import Page, layer, paint_from_command

from pyntpot.ink import WashOptions, blurred, brush_from_id, hatch, ink_lines, ramp, resized, wash
from pyntpot.letters import FaceStyle, Hand, HandStyle, Setting

#: The picture's width in pixels.
SIZE = 2200
SEED = 5
DATA = Path(__file__).parent / "data" / "yr-wyddfa.npz"
#: The bare margin round the map and the room for the title under it, as shares of the width.
MARGIN, FOOT = 0.045, 0.085
#: Metres in a degree of latitude.
DEGREE_M = 111_320.0
#: The light: from the north-west, some forty degrees up.
LIGHT = np.array([-0.52, -0.58, 0.63])
#: The height of the lake's surface as the radar has it, and how near to it is level, in metres.
LAKE_M, LEVEL_M = 432, 0.5
#: Where a softened mask's edge lies.
HALF = 0.5
#: Ground flatter than this is left bare: four degrees, as a rise over a run.
FLAT = math.tan(math.radians(4))
#: How far apart the letters are set, in em units.
SPACED = 0.04
#: The names, with the latitude and longitude of the middle of each and where the text sits from there, as shares of the width.
NAMES = (
    ("Yr Wyddfa", 53.0683, -4.0767, (0.0, 0.032)),
    ("Garnedd Ugain", 53.0756, -4.0756, (-0.012, -0.018)),
    ("Crib Goch", 53.0761, -4.0550, (0.008, -0.018)),
    ("Llyn Llydaw", 53.0667, -4.0510, (0.032, 0.028)),
    ("Glyder Fawr", 53.1014, -4.0289, (-0.014, 0.024)),
)


@dataclasses.dataclass(frozen=True)
class Land:
    """The ground, one value a pixel of the map, and where the map lies on the page.

    `right` and `down` are how fast the ground rises each way, metre for metre. `metres` is the
    ground a pixel covers, and `edge` the page's margin.
    """

    box: np.ndarray
    height: np.ndarray
    right: np.ndarray
    down: np.ndarray
    metres: float
    edge: int

    @classmethod
    def read(cls, size: int) -> Self:
        """The land as it is drawn on a page `size` pixels wide."""
        with np.load(DATA) as data:
            coarse, box = data["height"].astype(np.float32), data["box"]
        south, west, north, east = box
        edge = round(MARGIN * size)
        w = size - 2 * edge
        shrink = math.cos(math.radians((south + north) / 2))
        h = round(w * (north - south) / ((east - west) * shrink))
        metres = (east - west) * DEGREE_M * shrink / w
        height = resized(coarse, w=w, h=h)
        down, right = np.gradient(blurred(height, 0.0022 * w), metres)
        return cls(box, height, right, down, metres, edge)

    def at(self, lat: float, lon: float) -> tuple[float, float]:
        """A latitude and longitude as x and y on the map."""
        south, west, north, east = self.box
        h, w = self.height.shape
        return float((lon - west) / (east - west) * w), float((north - lat) / (north - south) * h)

    def tone(self) -> np.ndarray:
        """How dark each place is drawn: the steeper the darker, and darker again in the shade."""
        steep = np.hypot(self.right, self.down)
        facing = LIGHT[2] - self.right * LIGHT[0] - self.down * LIGHT[1]
        shade = np.clip(1 - facing / np.sqrt(1 + steep**2) / LIGHT[2], 0, 1)
        dark = 0.34 * np.clip(steep / 0.9, 0, 1) + 0.85 * shade * ramp(steep, 0.05, 0.5)
        return np.clip(dark, 0, 1) * (steep > FLAT)

    def lake(self, k: float) -> np.ndarray:
        """Where the ground is dead level at the lake's height."""
        level = blurred(np.abs(self.height - LAKE_M) < LEVEL_M, max(3 * k, 1)) > HALF
        return level & (blurred(level, 14 * k) > HALF / 2)


def _names(land: Land, tone: np.ndarray, size: int) -> list[Setting]:
    """The names where they stand on the page; the tone is cleared under each."""
    hand = Hand(FaceStyle(), HandStyle())
    y, x = np.mgrid[0 : tone.shape[0], 0 : tone.shape[1]]
    px, room = 0.0143 * size, 0.0043 * size
    words = []
    for text, lat, lon, (right_by, down_by) in NAMES:
        cx, cy = land.at(lat, lon)
        cx, cy = cx + right_by * size, cy + down_by * size
        half = hand.measure(text, px, SPACED)[0] / 2 + room
        across, up = np.abs(x - cx) / half, np.abs(y - cy + 0.34 * px) / (2.2 * room)
        tone[np.maximum(across, up) < 1] = 0
        where = (land.edge + cx, land.edge + cy)
        words.append(Setting(text, px, anchor=where, align="middle", tracking=SPACED))
    return words


def _hachures(page: Page, land: Land, tone: np.ndarray, k: float) -> np.ndarray:
    """The strokes inked, each heavy at its top and heavier where the tone is darker."""
    downhill = np.arctan2(-land.down, -land.right)
    strokes = hatch(tone, angle=downhill, spacing_px=(3.7 * k, 16 * k), length_px=42 * k, seed=SEED)
    if not strokes:
        return np.zeros_like(page.sheet.paper)
    burin = np.array([1.15, 0.80, 0.25])
    middles = np.array([stroke[len(stroke) // 2] for stroke in strokes]).astype(int)
    weight = 0.10 + 1.60 * tone[middles[:, 1], middles[:, 0]]
    lines = [stroke + land.edge for stroke in strokes]
    pen = brush_from_id("MAJ6-e", 1.25 * k)[0]
    return ink_lines(lines, pen, page.sheet, seed=SEED, widths=list(weight[:, None] * burin))


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Draw Yr Wyddfa in hachures into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `hachures.png`.
    """
    k = size / SIZE
    land = Land.read(size)
    h, w = land.height.shape
    edge, foot = land.edge, land.edge + h
    page = Page.blank(size, foot + round(FOOT * size), seed=SEED, tint="#f6efdf", wet_share=0.6)
    tone, lake = land.tone(), land.lake(k)
    tone[lake] = 0
    words = _names(land, tone, size)
    ink = _hachures(page, land, tone, k)

    valley, water, wet = np.zeros((3, page.sheet.h, page.sheet.w), np.float32)
    on_page = np.s_[edge:foot, edge : edge + w]
    valley[on_page] = 1 - ramp(land.height, 150, 950)
    water[on_page] = lake
    # The ink is let down with water on the lit slopes.
    wet[on_page] = 1 - 0.62 * (1 - ramp(blurred(tone, 5 * k), 0.12, 0.6))
    whole = page.panel(edge, edge, edge + w, foot)
    ground = wash(
        whole,
        page.sheet,
        body=0.03 + 0.13 * valley,
        pool=0.03,
        options=WashOptions(rim_px=7 * k, uneven=0.8),
    )
    blue = wash(
        water, page.sheet, body=0.36, pool=0.5, options=WashOptions(rim_px=9 * k, uneven=0.6)
    )
    page = page.glaze(
        [layer(ground, "yellow_ochre"), layer(0.7 * ground, "cerulean"), layer(blue, "cerulean")]
    )
    page = page.glaze([layer(ink * wet, "indigo", 0.2)]).letter(words, pen_px=1.9 * k)

    low, km = foot + 0.047 * size, 1000 / land.metres
    ends = np.array([size - edge - km, size - edge])
    tick = np.array([-1, 1]) * 0.004 * size + low
    rule = [np.c_[ends, [low, low]], *(np.c_[[end, end], tick] for end in ends)]
    scale = ink_lines(rule, brush_from_id("MAJ6-e", 2.6 * k)[0], page.sheet, seed=1)
    title = Setting("Yr Wyddfa", 58 * k, anchor=(edge, low + 0.010 * size), tracking=SPACED)
    far = Setting("1 km", 27 * k, anchor=(float(ends.mean()), low - 0.008 * size), align="middle")
    page = page.glaze([layer(scale, "indigo")]).letter([title, far], pen_px=2.4 * k)
    return page.write(out_dir / "hachures.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
