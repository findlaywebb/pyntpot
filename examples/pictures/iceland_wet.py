"""Iceland, wet in wet.

The land is wetted and laid in moss greens and earths, and the black of the lava is dropped in before they dry. The ice is the paper:
where it turns from the light its edge was masked, and is found, and where it faces the light the paint was thinned away before it got
there. The sea is one sweep of a wide brush along the south while the land there is still wet, so that the sands run out into it, and
it ends in the streaks of a brush gone dry. To the north the coast dried hard against bare paper. When all is dry nine great rivers
are lifted out of the ground with a damp brush, from the ice to the sea.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/iceland_wet.py out/`; it writes `out/iceland-wet.png`.
"""

import dataclasses
from functools import cached_property
from pathlib import Path

import numpy as np
from globe_kit import DATA, PRUSSIAN_BLUE, Earth, eased, lettered, scaled, studio_sheet
from painting_kit import paint_from_command
from wet_kit import Easel, Paper

from pyntpot.atlas import MapPanel
from pyntpot.ink import Colour, Pigment, WetWash, blurred, resized, rgb
from pyntpot.letters import PENNED, Setting

#: The picture's width in pixels, and its paper, which is smaller, so its grain and its edges are 1.5 times as large.
SIZE = 2700
PAPER = Paper(full=1800, tall=0.74, kind="rough", tint="#f6f1e6")
SEED = 874
#: Where the island is fitted, in shares of the picture's width.
PLACE = (0.095, 0.045, 0.905, 0.625)
#: The way the light goes over the sheet: right and down.
LIGHT = (0.64, 0.77)
#: A clear warm yellow, for the moss.
GAMBOGE = Pigment(name="gamboge", colour=Colour("#dfb021"), transparency=0.06, colour_index="NY24")
#: Where the sea begins on the west, down the sheet: the bay of Faxaflói. Rivers south of `SOUTH` run into the painted sea.
WEST, SOUTH = 0.40, 64.0
#: Where the lava is charged again when the ground is half dry, and how far round, in degrees of latitude: the deserts north of
#: Vatnajökull, and the sands and lavas between Hekla and Mýrdalsjökull.
CHARGED = ((-16.95, 65.22, 0.22), (-18.95, 64.02, 0.17), (-18.55, 63.55, 0.10))
#: Where the land is a strip between two waters, how far round, and how green: Reykjanes, and the shore under Mýrdalsjökull.
SOAKED = ((-22.22, 63.92, 0.42, 0.08), (-19.08, 63.48, 0.17, 0.20))
#: Where the sweep of the sea begins to run dry, across the sheet, and where its last bristle lifts.
DRY = (0.77, 0.965)


@dataclasses.dataclass(frozen=True)
class Soil:
    """What the ground is at each cell of the board, each from 0 to 1, and the height of it in metres."""

    moss: np.ndarray
    lava: np.ndarray
    earth: np.ndarray
    high: np.ndarray

    @classmethod
    def under(cls, land: Earth) -> "Soil":
        """Told by the colour of the ground in August."""
        seen, relief = np.load(DATA / "ground-iceland.npz"), np.load(DATA / "relief-iceland.npz")
        colour = seen["colour"].astype(np.float32)
        red, green, blue = (land.read(blurred(colour[..., n], 0.6), seen["box"]) for n in range(3))
        total = red + green + blue + 1e-3
        bright, ruddy, warm = total / 765, (red - green) / total, (red - blue) / total
        moss = eased(-ruddy, -0.015, 0.07) * eased(warm, 0.12, 0.22)
        lava = eased(bright, 0.185, 0.085) * (1 - moss)
        lava = np.maximum(lava, eased(warm, 0.15, 0.08) * eased(bright, 0.26, 0.17))
        high = land.read(relief["height"].astype(np.float32), relief["box"])
        return cls(moss=moss, lava=lava, earth=eased(ruddy, -0.02, 0.045) * (1 - lava), high=high)


@dataclasses.dataclass(frozen=True)
class Ice:
    """The ice and the snow on the sheet, each from 0 to 1.

    `white` is how much of it is bare paper. `masked` is where masking fluid went: inside the great caps, and out to their edges on the side
    that turns from the light. `lost` is the ground beside the other edges, where paint is thinned away.
    """

    white: np.ndarray
    masked: np.ndarray
    lost: np.ndarray

    @classmethod
    def on(cls, land: Earth) -> "Ice":
        """Told by how bright the ground is, a quarter of a minute to a cell."""
        easel, k = land.easel, land.easel.sheet.scale
        seen = np.load(DATA / "ice-iceland.npz")
        bright = land.read(seen["white"].astype(np.float32) / 255, seen["box"], fine=True)
        white = eased(bright, 0.42, 0.66)
        near, wide = blurred(white, 6 * k), blurred(white, 19 * k)
        down, right = np.gradient(blurred(white, 9 * k))
        away = -(LIGHT[0] * right + LIGHT[1] * down) / (np.hypot(right, down) + 2e-4 / k)
        away = away + 0.30 * _sheet(easel, easel.clouds(10, 2))
        turned = eased(away, 0.05, 0.5)
        # A small cap is not worth the fluid.
        great = eased(blurred(eased(blurred(white, 9 * k), 0.60, 0.80), 13 * k), 0.01, 0.08)
        inner = eased(near, 0.62, 0.95)
        masked = eased(bright, 0.47, 0.56) * np.maximum(turned, inner) * great
        lost = 0.90 * eased(wide, 0.03, 0.42) * (1 - turned)
        return cls(white, masked.astype(np.float32), lost.astype(np.float32))


@dataclasses.dataclass(frozen=True)
class View:
    """The easel with the island on it, its ground and its ice."""

    easel: Easel
    land: Earth
    soil: Soil
    ice: Ice

    @classmethod
    def of(cls, size: int) -> "View":
        """The island on a bare sheet `size` pixels wide."""
        easel = studio_sheet(PAPER, size, seed=SEED)
        left, top, right, foot = (easel.sheet.w / easel.sheet.scale * v for v in PLACE)
        land = Earth.of(easel, MapPanel.of((left, top, right, foot), "ISL"), stray=0.0015)
        return cls(easel, land, Soil.under(land), Ice.on(land))

    @cached_property
    def rivers(self) -> list[tuple[np.ndarray, np.ndarray, bool]]:
        """Each great river: its places on the sheet, its corners eased; how large it is there, 0 to 1; and whether it runs south."""
        data = np.load(DATA / "rivers-iceland.npz")
        out = []
        for start, stop in zip(data["start"][:-1], data["start"][1:], strict=True):
            places = data["places"][start:stop]
            line = self.land.panel.at(*places.T) * self.easel.sheet.scale
            for _ in range(12):
                line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
            along = np.linspace(0, 1, len(line))
            much = along**1.2 * np.clip(data["drains"][stop - 1] / 6000, 0.3, 1) ** 0.5
            out.append((line, much, bool(places[-1, 1] < SOUTH)))
        return out


def _sheet(easel: Easel, field: np.ndarray) -> np.ndarray:
    """A field of the board on the sheet's own pixels."""
    return resized(field.astype(np.float32), w=easel.sheet.w, h=easel.sheet.h)


def _near(view: View, lng: float, lat: float, reach: float, frayed: np.ndarray) -> np.ndarray:
    """1 at a place, and 0 so many degrees of latitude from it, on the board, with its edge frayed."""
    land = view.land
    off = np.hypot((land.lng - lng) * np.cos(np.radians(lat)), land.lat - lat) / reach
    return eased(off + 0.14 * frayed, 1.0, 0.35) * land.on


def _ribbons(view: View) -> np.ndarray:
    """The rivers as a damp brush lifts them: soft on both sides, from the ice, and wider to the sea."""
    sheet = view.easel.sheet
    out = np.zeros((sheet.h, sheet.w), np.float32)
    for line, much, _ in view.rivers:
        steps = np.linspace(0, len(line) - 1, 6 * len(line))
        corners = np.arange(len(line))
        across, down = (np.interp(steps, corners, line[:, n]) for n in (0, 1))
        for x, y, size in zip(across, down, np.interp(steps, corners, much), strict=True):
            reach = (1.7 + 5.2 * size) * sheet.scale
            left, top = max(int(x - 3 * reach), 0), max(int(y - 3 * reach), 0)
            part = out[top : int(y + 3 * reach) + 1, left : int(x + 3 * reach) + 1]
            rows, columns = np.ogrid[: part.shape[0], : part.shape[1]]
            off = ((columns + left - x) ** 2 + (rows + top - y) ** 2) / reach**2
            np.maximum(part, (0.55 + 0.45 * size) * np.exp(-off), out=part)
    return out


def _fans(view: View) -> np.ndarray:
    """What the southern rivers bring, spread in the sea before each mouth."""
    easel, k = view.easel, view.easel.sheet.scale
    away = -np.stack(np.gradient(blurred(view.land.inland, 14 * k))[::-1])
    rows, columns = np.mgrid[: easel.sheet.h, : easel.sheet.w].astype(np.float32)
    frayed = _sheet(easel, 1 + 0.12 * easel.clouds(30, 3))
    out = np.zeros_like(rows)
    for line, much, south in view.rivers:
        if not south:
            continue
        x, y = line[-1]
        out_to = away[:, min(int(y), easel.sheet.h - 1), int(x)]
        out_to = out_to / np.hypot(*out_to)
        off, down = (columns - x) / k, (rows - y) / k
        ahead = (off * out_to[0] + down * out_to[1]) * frayed
        aside = (off * out_to[1] - down * out_to[0]) * frayed**2
        long = 60 + 72 * much[-1]
        wide = 8 + 0.36 * np.clip(ahead, 0, None)
        fan = np.exp(-((aside / wide) ** 2)) * eased(ahead, long, 0.12 * long) * eased(ahead, -9, 0)
        out = np.maximum(out, fan)
    return out.astype(np.float32)


def _island(view: View) -> None:
    """The land and the sea off the south, all while it is wet."""
    easel, soil, ice, k = view.easel, view.soil, view.ice, view.easel.sheet.scale
    wash = easel.wash(tilt=(0.02, 0.09), masked=ice.masked)
    land = view.land.cut(view.land.inland, 0.4 + 0.7 * easel.clouds(50, 2))
    bare = np.maximum(ice.lost, 0.92 * blurred(ice.white, 1.6 * k))
    pale = np.clip((1 - bare) * _sheet(easel, 0.9 + 0.14 * easel.clouds(8)), 0, 1)
    down, right = np.gradient(blurred(soil.high, 1.0))
    fall = eased(-(0.7 * right + 0.6 * down), 8, 90)
    moss, earth, fell = (_sheet(easel, field) for field in (soil.moss, soil.earth, fall))
    first = {
        "raw_sienna": (0.07 + 0.13 * earth) * pale,
        "yellow_ochre": (0.10 + 0.10 * earth) * pale,
        GAMBOGE: 0.30 * moss * pale,
    }
    easel.fill(wash, land, first, water=1.0)
    wash.wait(0.05)
    # Beside the edge of the ice that is lost, a thin grey-blue goes out from it into the ground.
    cold = ice.lost * (1 - ice.white)
    dropped = {
        "sap_green": (0.56 * moss + 0.04) * pale,
        "burnt_sienna": (0.12 * earth + 0.12 * fell) * pale,
        "indigo": (0.08 * moss + 0.17 * fell) * pale + 0.09 * cold,
        "cerulean": 0.10 * cold,
    }
    easel.fill(wash, land, dropped, water=0.3)
    wash.wait(0.12)
    _lava(view, wash, land, pale)
    wash.wait(0.06)
    _sea(view, wash)
    easel.layers += scaled(wash.dry(), _dry_end(view))


def _lifted(view: View) -> None:
    """What a damp brush takes out of the dry ground: the edges of the ice that are lost, the small snows, and the great rivers.

    The southern rivers send a pale water out into the sea, and what they carry is left in it.
    """
    easel, ice, fans, sheet = view.easel, view.ice, _fans(view), view.easel.sheet
    snows = 0.75 * blurred(ice.white, 2.0 * sheet.scale)
    left = np.maximum(np.maximum(0.62 * _ribbons(view), 0.80 * fans), snows)
    # What the brush does not reach stays in the hollows of the paper.
    left *= 0.82 + 0.18 * eased(sheet.height, 0.15, 0.65)
    left = np.maximum(left, 0.72 * ice.lost)
    easel.layers = scaled(easel.layers, 1 - left)
    easel.layers.append((0.34 * fans, rgb("#b5a27a"), 0.3))


def _lava(view: View, wash: WetWash, land: np.ndarray, pale: np.ndarray) -> None:
    """Black let into the wet ground, and in three places more of it when that has sunk in."""
    easel = view.easel
    lava = eased(view.soil.lava + 0.12 * easel.clouds(26), 0.35, 0.80)
    black = _sheet(easel, lava) * pale
    loads = {"paynes_grey": 0.90 * black, "indigo": 0.42 * black, "burnt_sienna": 0.20 * black}
    where = np.minimum(land, eased(black, 0.05, 0.2))
    easel.fill(wash, where, loads, water=0.35)
    wash.wait(0.16)
    again = np.zeros_like(lava)
    for lng, lat, reach in CHARGED:
        again = np.maximum(again, _near(view, lng, lat, reach, easel.clouds(16)))
    black = _sheet(easel, again * (0.45 + 0.55 * lava)) * pale
    loads = {"paynes_grey": black, "indigo": 0.80 * black, "perylene_maroon": 0.22 * black}
    easel.fill(wash, np.minimum(land, eased(black, 0.06, 0.25)), loads, water=0.3)


def _south_coast(view: View) -> np.ndarray:
    """How far down the sheet the south coast is at each column of the board, as a wide brush takes it."""
    y = view.easel.y
    inside = resized(view.land.inland, w=y.shape[1], h=y.shape[0]) > 0
    columns = np.flatnonzero(inside.any(axis=0))
    lowest = np.where(inside, y, 0).max(axis=0)[columns]
    line = np.interp(np.arange(y.shape[1]), columns, lowest).astype(np.float32)
    line = np.maximum(line, 0.50)
    return blurred(np.tile(line, (8, 1)), 26)[4][None]


def _banks(view: View) -> tuple[np.ndarray, np.ndarray]:
    """How far each cell of the board is inside the sweep of the sea, from its head and from its foot, in shares of the width."""
    easel = view.easel
    x, y = easel.x, easel.y
    broad = 0.150 - 0.075 * eased(x, 0.05, 0.95)
    return y - 0.05 * (x - 0.3) - WEST, _south_coast(view) + broad - y


def _sea(view: View, wash: WetWash) -> None:
    """The sea in one sweep from the left, and the sands of the south let into it."""
    easel, inland = view.easel, view.land.inland
    head, foot = _banks(view)
    head = eased(head + 0.010 * easel.clouds(6), -0.03, 0.10)
    foot = foot + 0.011 * easel.clouds(5, 2) + 0.0018 * easel.clouds(55)
    # Along the south it touches the land in most places, and elsewhere a hair of paper is left between them.
    touches = eased(easel.clouds(9, 2), -1.1, -0.3) * eased(easel.x, 0.20, 0.24)
    gaps = easel.clouds(14, 2)
    kept = 1.6 + 2.6 * gaps - 9.0 * touches
    cover = np.minimum(
        view.land.cut(-inland, kept),
        easel.edged(np.minimum(foot, 0.1 * (head - 0.1))),
    )
    relief = np.load(DATA / "relief-iceland.npz")
    depth = -view.land.read(relief["height"].astype(np.float32), relief["box"])
    deep = eased(blurred(depth, 5), 80, 900)
    much = head * (0.92 + 0.14 * easel.clouds(6))
    deep, much = _sheet(easel, deep), _sheet(easel, much)
    loads = {
        "cerulean": 0.24 * much * (1 - 0.6 * deep),
        PRUSSIAN_BLUE: (0.12 + 0.34 * deep) * much,
        "ultramarine": 0.14 * deep * much,
        "indigo": 0.14 * deep * much,
    }
    easel.fill(wash, cover, loads, water=0.85)
    wash.wait(0.05)
    # The black sands between the rivers, a loaded brush set down across the shore.
    shore = eased(np.abs(_sheet(easel, resized(inland, w=720, h=533))), 21, 4)
    sands = shore * _sheet(easel, touches * eased(easel.x, 0.29, 0.36) * eased(head, 0.55, 0.95))
    dark = {"burnt_sienna": 0.14 * sands, "paynes_grey": 0.38 * sands, "raw_sienna": 0.30 * sands}
    easel.fill(wash, eased(sands, 0.1, 0.4), dark, water=0.9)
    # A narrow piece of land dries before the sea round it, so these two are given water again.
    for lng, lat, reach, green in SOAKED:
        spot = _sheet(easel, blurred(_near(view, lng, lat, reach, gaps), 3))
        load = {"sap_green": green * spot, "raw_sienna": 0.14 * spot, "paynes_grey": 0.18 * spot}
        easel.fill(wash, eased(spot, 0.05, 0.5), load, water=0.6)


def _dry_end(view: View) -> np.ndarray:
    """What the sweep of the sea leaves of itself as it runs dry: streaks along its way, broken by the paper's tooth."""
    easel = view.easel
    head, foot = _banks(view)
    across = np.clip(head / np.maximum(head + foot, 1e-3), 0, 1)
    along = (easel.x - DRY[0]) / (DRY[1] - DRY[0])
    # Each bristle, coarse and fine, holds more paint or less, and that changes slowly on the way.
    rows, columns = across * 90, np.clip(along, 0, 1) * 2
    held = np.zeros_like(across)
    for lumps, share in ((8, 0.7), (30, 0.7), (90, 0.8)):
        hairs = easel.hand.standard_normal((lumps + 2, 7)).astype(np.float32)
        held += share * _between(hairs, rows * lumps / 90, columns)
    # The brush drags over the tooth, so a gap is longer than it is high.
    drag = range(0, round(30 * easel.sheet.scale), 2)
    tooth = np.mean([np.roll(easel.sheet.height, step, axis=1) for step in drag], axis=0)
    tooth = (tooth - tooth.mean()) / tooth.std()
    left = _sheet(easel, held) + 0.50 * tooth - _sheet(easel, 5.2 * along - 2.8)
    ashore = view.land.cut(view.land.inland, -6.0)
    return np.maximum(np.where(_sheet(easel, along) < 0, 1, eased(left, -0.12, 0.12)), ashore)


def _between(grid: np.ndarray, rows: np.ndarray, columns: np.ndarray) -> np.ndarray:
    """A grid read between its cells."""
    top, left = rows.astype(int), columns.astype(int)
    down, right = rows - top, columns - left
    upper = grid[top, left] * (1 - right) + grid[top, left + 1] * right
    lower = grid[top + 1, left] * (1 - right) + grid[top + 1, left + 1] * right
    return upper * (1 - down) + lower * down


def _domes(view: View) -> None:
    """One pale blue shadow on the ice, down the side of each cap that the light does not reach."""
    easel, ice = view.easel, view.ice
    down, right = np.gradient(blurred(view.soil.high, 3.0))
    shade = _sheet(easel, eased(-(LIGHT[0] * right + LIGHT[1] * down), 7, 42))
    shade = shade * eased(ice.white, 0.3, 0.9)
    # The tongues are bare ice, greyer than the snow.
    tongue = (
        ice.white
        * (1 - ice.white)
        * 4
        * eased(blurred(ice.white, 13 * easel.sheet.scale), 0.1, 0.4)
    )
    # Where the edge is lost, the last of the blue runs out over it into the ground.
    cold = ice.lost * (1 - ice.white)
    wash = easel.wash(tilt=(0.02, 0.05), seed=4)
    easel.fill(wash, eased(ice.white + 0.8 * cold, 0.05, 0.6), {}, water=0.6)
    wash.wait(0.05)
    blue = {
        "cerulean": 0.14 * shade + 0.04 * tongue + 0.05 * cold,
        "ultramarine": 0.05 * shade,
        "indigo": 0.05 * shade + 0.10 * tongue + 0.07 * cold,
    }
    easel.fill(wash, eased(shade + tongue + cold, 0.04, 0.3), blue, water=0.4)
    easel.layers += wash.dry()


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint Iceland into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `iceland-wet.png`.
    """
    view = View.of(size)
    _island(view)
    _lifted(view)
    _domes(view)
    name = Setting("Ísland", 92, anchor=(1380, 1235), face="copperplate")
    return lettered(view.easel, out_dir / "iceland-wet.png", name, PENNED)


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
