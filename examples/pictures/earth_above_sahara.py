"""The Earth from above the Sahara, in watercolour.

Half of the globe as it would be seen from far over the desert at 15 degrees east and 20 north. It is drawn in pencil
first. The land is laid thin and warm, and the forests are dropped into it while it is wet. The sea goes round it before it is dry,
so that a coast is crisp where the brush left a hair of dry paper and lost where it did not. The deep water is let into the shallow, by the
depth of the real sea. When all that is dry, the side away from the Sun is one wash over everything, and the night is laid behind
the lit side with a rim of paper left bare between them.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/earth_above_sahara.py out/`; it writes `out/earth-above-sahara.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from globe_kit import PRUSSIAN_BLUE, Earth, Ground, eased, heights, lettered, studio_sheet
from painting_kit import paint_from_command
from wet_kit import Easel, Paper

from pyntpot.atlas import MapPanel
from pyntpot.ink import (
    Looseness,
    Pen,
    WetWash,
    blurred,
    ink_lines,
    redraw_line,
    resized,
    rgb,
)
from pyntpot.letters import PENCILLED, Setting

#: The picture's width in pixels, and its paper, which is smaller, so its grain and its edges are 1.4 times as large.
SIZE = 2660
PAPER = Paper(full=1900, tall=0.92, kind="rough", tint="#f5eedd")
SEED = 1520
#: The place the Earth is seen from over, and where the globe stands: its middle and its radius, in shares of the width.
OVER = (15.0, 20.0)
MIDDLE, RADIUS = (0.545, 0.468), 0.372
#: The way to the Sun, to the right, down and out of the sheet.
SUN = np.array((-0.62, -0.42, 0.66)) / np.linalg.norm((-0.62, -0.42, 0.66))
#: The deepest sea there is a colour for, in metres.
DEEP = 6500
#: Where a coast is lost, and how far round, in degrees: at the mouths of the Niger, the Congo and the Amazon, off
#: Senegal and along Norway, where the wet land ran into the sea.
LOST = (
    (6.5, 3.5, 5),
    (11.0, -6.5, 6),
    (-48.0, 1.0, 7),
    (-16.5, 13.0, 4),
    (8.0, 62.0, 4),
    (45.0, 11.5, 3),
)
#: Drops of clean water let into the sea when it was nearly dry: where, how large in shares of the width, and how full the brush.
DROPS = ((-24, -1, 0.034, 5.0), (-33, 37, 0.022, 4.0), (-7, -31, 0.020, 4.0), (66, -12, 0.026, 4.5))
#: Where the bare rim closes, in degrees round from the right, and for how far.
LIFTS = ((112, 7), (163, 9), (214, 6))


@dataclasses.dataclass(frozen=True)
class View:
    """The easel with the globe on it.

    `inside` is how far each cell of the board is inside the globe's edge, in shares of the width; `away` how far it is from the
    globe's middle, 1 at the edge; `facing` how squarely it faces the Sun.
    """

    easel: Easel
    earth: Earth
    inside: np.ndarray
    away: np.ndarray
    facing: np.ndarray

    @classmethod
    def of(cls, size: int) -> "View":
        """The globe on a bare sheet `size` pixels wide."""
        easel = studio_sheet(PAPER, size, seed=SEED)
        wide = easel.sheet.w / easel.sheet.scale
        (cx, cy), r = MIDDLE, RADIUS
        box = (wide * (cx - r), wide * (cy - r), wide * (cx + r), wide * (cy + r))
        earth = Earth.of(easel, MapPanel.globe(box, over=OVER), stray=0.0030)
        inside = r - np.hypot(easel.x - cx, easel.y - cy) + 0.0006 * easel.clouds(6)
        x, y = (easel.x - cx) / r, (easel.y - cy) / r
        out = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
        facing = x * SUN[0] + y * SUN[1] + out * SUN[2]
        return cls(easel, earth, inside, np.hypot(x, y), facing.astype(np.float32))

    def cut(self, inland: np.ndarray, kept_px: float | np.ndarray) -> np.ndarray:
        """Where a brush goes that keeps so far inside a coast, and inside the globe."""
        return np.minimum(self.earth.cut(inland, kept_px), self.easel.edged(self.inside))


def _pencil(view: View) -> None:
    """The circle and the coasts, drawn lightly before any paint."""
    easel, scale = view.easel, view.easel.sheet.scale
    wide = easel.sheet.w / scale
    turn = np.radians(np.linspace(200, 575, 400))
    (cx, cy), r = MIDDLE, RADIUS + 0.0012
    circle = np.stack([cx + r * np.cos(turn), cy + r * np.sin(turn)], axis=1) * wide
    hand = Looseness(sway_px=1.6, simplify_px=5.0, ends_px=14, pull_px=210, again=0.12)
    round_it = Looseness(sway_px=2.0, sway_cell_px=260, ends_px=40, pull_px=900, again=0.5)
    lines = [
        each
        for n, line in enumerate(view.earth.coast(26))
        for each in redraw_line(line, hand, seed=n)
    ]
    lines += redraw_line(circle, round_it, seed=5)
    drawn = ink_lines([line * scale for line in lines], Pen.pencil(2.0), easel.sheet, seed=SEED)
    easel.layers.append((0.40 * drawn, rgb("#4b4744"), 0.2))


def _ground(view: View) -> None:
    """The land, the forests let into it, and the sea round it, all before any of it is dry."""
    easel, inland = view.easel, view.earth.inland
    ground, lost = Ground.under(view.earth), _lost(view)
    # The brush keeps clear of the coast here and touches it there.
    kept = np.clip(1.2 + 2.4 * easel.clouds(11, 2), -3, 4.2)
    # Round a small island there is no room for it.
    solid = blurred((resized(inland, w=lost.shape[1], h=lost.shape[0]) > 0).astype(np.float32), 5)
    kept = kept * eased(solid, 0.20, 0.42) - 7.0 * lost
    land = view.cut(inland, 0.5 + 1.2 * easel.clouds(60, 2))
    wash = easel.wash(tilt=(0.02, 0.04))
    bright = 1 - 0.35 * eased(view.facing, 0.55, 1.0)
    dune = 1 - 0.55 * ground.pale
    ochre = 0.40 * ground.sand * dune * (1 - 0.6 * ground.red) + 0.15 * ground.grass
    earth = 0.12 * ground.sand * dune + 0.13 * ground.grass + 0.10 * ground.red
    warm = {"yellow_ochre": ochre * bright, "raw_sienna": earth * bright}
    wet = np.minimum(land, easel.carried(eased(ground.ice, 0.75, 0.35)))
    easel.fill(wash, wet, warm, water=0.9)
    wash.wait(0.05)
    dropped = {
        "sap_green": 0.40 * ground.forest + 0.13 * ground.grass,
        "indigo": 0.14 * ground.forest**2,
        "burnt_sienna": 0.42 * ground.red * dune + 0.05 * ground.grass,
    }
    some = eased(ground.forest + ground.red + ground.grass, 0.15, 0.5)
    easel.fill(wash, np.minimum(wet, easel.carried(some)), dropped, water=0.45)
    wash.wait(0.24)
    _ranges(view, wash, land)
    wash.wait(0.08)
    _sea(view, wash, view.cut(-inland, kept))
    # The land is let into the sea where the coast is lost, a full brush set down across it.
    run = {"sap_green": 0.40 * lost * ground.forest, "raw_sienna": 0.22 * lost}
    across = np.minimum(easel.carried(eased(lost, 0.35, 0.75)), view.cut(-inland, -9.0))
    easel.fill(wash, across, run, water=0.8)
    wash.wait(0.62)
    for lng, lat, wide, full in DROPS:
        drop = np.minimum(_spot(view, lng, lat, wide), view.cut(-inland, 12.0))
        easel.fill(wash, drop, {}, water=full)
    easel.layers += wash.dry()


def _lost(view: View) -> np.ndarray:
    """Where the coast is lost, 0 to 1 on the board."""
    lng, lat = view.earth.lng, view.earth.lat
    out = np.zeros_like(view.inside)
    for east, north, reach in LOST:
        off = np.hypot((lng - east) * np.cos(np.radians(north)), lat - north) / reach
        out = np.maximum(out, eased(off + 0.12 * view.easel.clouds(20), 1.0, 0.35))
    return out * view.earth.on


def _spot(view: View, lng: float, lat: float, wide: float) -> np.ndarray:
    """A drop on the sheet, not quite round."""
    easel = view.easel
    ((x, y),) = view.earth.panel.at(lng, lat) / (easel.sheet.w / easel.sheet.scale)
    off = np.hypot(easel.x - x, 1.25 * (easel.y - y))
    return easel.edged(wide * (1 + 0.22 * easel.clouds(14)) - off)


def _sea(view: View, wash: WetWash, cover: np.ndarray) -> None:
    """The sea: pale over the shelves, and the deep let into it at once."""
    easel = view.easel
    depth = np.clip(-view.earth.read(blurred(heights(), 1.8)), 0, DEEP) / DEEP
    # It is thin at the edge that the light comes over, and the brush ran dry there and at the foot.
    thin = 1 - 0.75 * eased(view.away, 0.70, 1.0) * eased(view.facing, 0.1, 0.6)
    thin = thin * (1 - 0.30 * eased(view.facing, 0.80, 1.0))
    turn = _turn(easel)
    bare = eased(np.abs(turn - 318), 24, 8) + eased(np.abs(turn - 98), 13, 4)
    dry = 0.85 * bare * eased(view.inside + 0.008 * easel.clouds(30), 0.035, 0.004)
    shelf = 0.25 + 0.75 * eased(depth, 0, 0.12)
    shallow = {
        "cerulean": 0.20 * shelf * (1 - 0.7 * eased(depth, 0.4, 0.9)) * thin,
        PRUSSIAN_BLUE: (0.10 * shelf + 0.19 * eased(depth, 0.10, 0.6)) * thin,
    }
    easel.fill(wash, cover, shallow, water=1.1, dryness=dry)
    wash.wait(0.05)
    abyss = {
        "ultramarine": 0.20 * eased(depth, 0.45, 0.85) * thin,
        PRUSSIAN_BLUE: 0.32 * eased(depth, 0.60, 0.92) * thin,
    }
    deep = np.minimum(cover, easel.carried(eased(depth, 0.45, 0.6)))
    easel.fill(wash, deep, abyss, water=0.5, dryness=dry)


def _over(view: View) -> None:
    """The deepest basins again, over the dry sea."""
    easel, inland = view.easel, view.earth.inland
    wash = easel.wash(seed=2)
    depth = np.clip(-view.earth.read(blurred(heights(), 2.2)), 0, DEEP) / DEEP
    basin = depth - 0.76 + 0.035 * easel.clouds(12)
    clear = view.cut(-inland, 14.0)
    # Half of its edge is softened with clean water, and the other half dries hard.
    soft = eased(easel.clouds(5, 2), -0.4, 0.0)
    easel.fill(
        wash, np.minimum(clear, easel.carried(soft * eased(basin, -0.10, -0.06))), {}, water=0.6
    )
    wash.wait(0.05)
    again = {PRUSSIAN_BLUE: 0.15, "indigo": 0.06}
    easel.fill(wash, np.minimum(clear, easel.edged(0.35 * basin)), again, water=0.7)
    easel.layers += wash.dry()


def _ranges(view: View, wash: WetWash, land: np.ndarray) -> None:
    """The mountains: touches of brown let into the damp land down the side of each that the light does not reach."""
    easel = view.easel
    down, right = np.gradient(view.earth.read(blurred(heights(), 0.7)))
    # A slope near the edge of the globe is seen edge on, and is no steeper for that.
    fall = -(0.75 * right + 0.65 * down) * np.sqrt(np.clip(1.04 - view.away**2, 0, 1))
    steep = eased(fall * (1 + 0.35 * easel.clouds(60, 2)), 35, 260) * view.earth.on
    steep *= 1 - 0.55 * eased(view.away, 0.70, 0.95)
    loads = {
        "burnt_sienna": 0.40 * steep,
        "ultramarine": 0.22 * steep,
        "perylene_maroon": 0.10 * steep,
    }
    touched = np.minimum(easel.edged((steep - 0.12) * 0.02), land)
    easel.fill(wash, touched, loads, water=0.3, dryness=np.full(steep.shape, 0.2))


def _rim(view: View) -> np.ndarray:
    """A line of masking fluid round the globe, that swells and thins and breaks where the brush that laid it lifted."""
    easel = view.easel
    turn = _turn(easel)
    wide = np.maximum(0.0044 + 0.0018 * easel.clouds(7), 0.0026)
    for at, long in LIFTS:
        wide = wide - 0.0075 * eased(np.abs(turn - at), long, 0.2 * long)
    w, h = easel.sheet.w, easel.sheet.h
    off, wide = (resized(field, w=w, h=h) * w for field in (-view.inside, wide))
    return np.clip(np.minimum(off, wide - off) + 0.5, 0, 1).astype(np.float32)


def _turn(easel: Easel) -> np.ndarray:
    """The way round the globe of each cell of the board, in degrees from the right, up and over."""
    x, y = easel.x - MIDDLE[0], easel.y - MIDDLE[1]
    return np.degrees(np.arctan2(-y, x)) % 360


def _dark(view: View) -> None:
    """The side away from the Sun in one wet pass, and the night behind the side that faces it."""
    easel, disc = view.easel, view.easel.edged(view.inside)
    wash = easel.wash(tilt=(0.05, 0.05), masked=_rim(view), seed=3)
    # The night's own water first, wider than its paint will go.
    turn = _turn(easel)
    # A crescent, broadest behind the lit side and drawn out to nothing at both its ends.
    share = np.clip(np.sin(np.pi * np.clip((turn - 48) / 200, 0, 1)), 0, 1) ** 0.8
    off = -view.inside - 0.0010
    reach = share * (0.170 + 0.028 * easel.clouds(3, 2) + 0.004 * easel.clouds(40))
    easel.fill(wash, disc, {}, water=0.7)
    fade = np.clip(1 - off / np.maximum(reach, 1e-3), 0, 1)
    ends = eased(share, 0.75, 0.30)
    # The clean water stops short of the paint for a stretch at the upper left, where the edge dries hard.
    short = 0.26 * eased(np.abs(turn - 150), 30, 16) * share
    easel.fill(
        wash,
        easel.edged(np.minimum(off, reach - 0.10 * short - off)),
        {},
        water=0.8,
        dryness=0.65 * ends,
    )
    wash.wait(0.05)
    blue = np.maximum(fade**1.5, 0.7 * short) * (0.92 + 0.14 * easel.clouds(6))
    loads = {"indigo": 0.85 * blue, "ultramarine": 0.30 * blue, "perylene_maroon": 0.10 * blue}
    part = np.minimum(off, (0.80 + short) * reach - off + 0.010 * easel.clouds(6))
    easel.fill(wash, easel.edged(part), loads, water=0.7, dryness=0.65 * ends)
    shade = 1 - eased(view.facing + 0.03 * easel.clouds(7), -0.20, 0.60)
    shade *= 1 - 0.25 * eased(view.away, 0.94, 1.0)
    # The land is dark enough by itself near the edge: less goes over it, and more of that is blue.
    h, w = shade.shape
    ashore = eased(resized(view.earth.inland, w=w, h=h), -8, 14)
    lit = 1 - 0.62 * ashore * eased(view.away, 0.55, 0.92)
    loads = {
        "indigo": 0.42 * shade**1.5 * lit,
        "ultramarine": 0.18 * shade * (1 + 0.5 * ashore),
        "perylene_maroon": 0.15 * shade**1.2 * lit,
    }
    # The brush was running dry where the shade comes to the edge at the lower right, and missed the paper there.
    rough = eased(np.abs(turn - 318), 26, 8) * eased(
        view.inside + 0.010 * easel.clouds(26), 0.030, 0.002
    )
    part = np.minimum(disc, easel.carried(eased(shade, 0.01, 0.10)))
    easel.fill(wash, part, loads, water=0.5, dryness=0.8 * rough)
    easel.layers += wash.dry()


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the Earth into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `earth-above-sahara.png`.
    """
    view = View.of(size)
    _pencil(view)
    _ground(view)
    _over(view)
    _dark(view)
    note = Setting(
        "From above the Sahara, 20° N 15° E",
        24,
        anchor=(0.965 * PAPER.full, 0.955 * PAPER.tall * PAPER.full),
        align="end",
        face="notebook-cursive",
        word_space=0.3,
    )
    how = dataclasses.replace(PENCILLED, strength=0.75)
    return lettered(view.easel, out_dir / "earth-above-sahara.png", note, how)


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
