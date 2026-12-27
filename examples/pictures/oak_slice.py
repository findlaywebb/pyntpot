"""A slice through an oak, its rings those of a real tree, with some years pencilled on.

The widths are those of one core of European oak from Lockwood, 319 rings from 1652 to 1970, laid out from the heart along the
pencilled line at one scale. A tree does not grow evenly, so round the rest of the trunk the same rings are drawn
closer and wander; there they are the artist's. Along the line the wood is sanded and the decades are dotted as those who date timber
do it: one dot for ten years, two for fifty and three for a hundred.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/oak_slice.py out/`; it writes `out/oak-slice.png`.
"""

import dataclasses
import json
import math
from pathlib import Path

import numpy as np
from nature_kit import Patch, Plate, mixed, paint, soft_noise, write
from oak_wood import Trunk, bark, checks, pores, rays
from painting_kit import paint_from_command

from pyntpot.ink import (
    Colour,
    PaperStyle,
    Pen,
    WashOptions,
    blurred,
    ink_lines,
    misfit,
    ramp,
    ruled,
    save_image,
    tint,
    wash,
)
from pyntpot.letters import ENGRAVED, PENCILLED, Setting, paragraph

DATA = Path(__file__).parent / "data" / "nature" / "rings.json"
CORE = "Q2564"
#: The picture's width and height in pixels, the pith, the pixels to a millimetre and the way the line runs.
SIZE, HIGH = 3500, 3030
PITH, PER_MM, LINE = (1190.0, 1412.0), 2.95, math.radians(-3.0)
SEED = 1652
INK, LEAD, BARK = "#2c1d12", "#33302f", "#3a2a1f"
WASH = WashOptions(wobble=2.2, dry=0.7, rim_px=5.0, gran=0.26, uneven=0.3, tooth=0.4)
PAPER = PaperStyle(
    paper_hex=Colour("#f1ead8"),
    paper_tooth=0.07,
    paper_pulp=0.12,
    paper_edge="aged",
    paper_worn=0.14,
    paper_vignette=0.2,
)
#: The rings of sapwood, still pale, under the bark.
SAPWOOD = 27
#: The years pencilled on, those above the line and those below it, each from the heart outwards.
ABOVE = (
    (1652, "the first ring of the core"),
    (1703, "the Great Storm"),
    (1740, "the Great Frost"),
    (1805, "Trafalgar"),
    (1859, "On the Origin of Species"),
    (1969, "men on the Moon; its narrowest ring, 0.5 mm"),
)
BELOW = (
    (1666, "London burns"),
    (1727, "its widest ring, 3.9 mm"),
    (1783, "Laki's summer of haze"),
    (1816, "a year without summer"),
    (1914, "war"),
)
NOTE = (
    "European oak, Lockwood, core Q2564, measured by Michael Baillie. Along the pencilled line are its 319 rings, "
    "1652 to 1970, to one scale from the heart. Round the rest of the trunk they are drawn, not measured."
)


def trunk() -> Trunk:
    """The tree, from its core."""
    cores = json.loads(DATA.read_text())["cores"]
    core = next(one for one in cores if one["core"] == CORE)
    return Trunk(core["first_year"], np.array(core["width_mm"], np.float32), PER_MM, LINE)


def on_line(tree: Trunk, year: int) -> np.ndarray:
    """Where the middle of a year's ring crosses the pencilled line."""
    far = (tree.edge(year) + tree.edge(year - 1)) / 2 * PER_MM
    return np.array([PITH[0] + far * math.cos(LINE), PITH[1] + far * math.sin(LINE)])


@dataclasses.dataclass(frozen=True, eq=False)
class Wood:
    """The slice as fields of the plate: ring and part of a ring, how much is wood, bark, crack and sanded strip."""

    ring: np.ndarray
    line: np.ndarray
    late: np.ndarray
    cover: np.ndarray
    bark: np.ndarray
    crack: np.ndarray
    sanded: np.ndarray


def sawn(tree: Trunk, patch: Patch) -> Wood:
    """Saw the slice."""
    x, y = patch.grid()
    x, y = x - PITH[0], y - PITH[1]
    away, turn = np.hypot(x, y), np.arctan2(y, x)
    ring, step = tree.rings(away, turn)
    part = ring - np.floor(ring)
    # How many pixels off the edge of a ring is, and how heavily that ring was drawn just here.
    off = np.minimum(part, 1 - part) * step
    rng, most = np.random.default_rng(SEED), len(tree.width_mm)
    weight = rng.uniform(0.55, 1.15, len(tree.width_mm) + 2)[
        np.clip(ring + 0.5, 0, most).astype(int)
    ]
    # Where they crowd a graver leaves every other ring out.
    weight = weight * np.where(np.round(ring) % 2 == 0, 1.0, ramp(step, 2.7, 3.7))
    heavy = weight * (0.85 + 0.35 * soft_noise(patch, 90, SEED + 1))
    line = np.clip(1.15 * heavy + 0.35 - off, 0, 1)
    skin = bark(away, turn, tree)
    lie = np.abs(-x * math.sin(LINE) + y * math.cos(LINE)) + 3 * soft_noise(patch, 40, SEED + 3)
    along = x * math.cos(LINE) + y * math.sin(LINE)
    sanded = (1 - ramp(lie, 44, 53)) * ramp(along, -26, -10)
    crack = patch.filled([ring_ + np.array(PITH) for ring_ in checks(tree, SEED + 4)])
    cover = (ring < most).astype(np.float32)
    return Wood(ring, line, part**2.4 * ramp(step, 2.5, 7), cover, skin, crack, sanded * cover)


def coloured(patch: Patch, tree: Trunk, wood: Wood) -> None:
    """The washes: heartwood brown, sapwood pale, some rings warmer than others, and the bark."""
    sheet, scale = patch.sheet, patch.sheet.scale
    rng = np.random.default_rng(SEED + 7)
    warm = rng.normal(0, 1, len(tree.width_mm) + 2)
    warm = np.convolve(warm, np.ones(5) / 5, "same")[
        np.clip(wood.ring, 0, len(tree.width_mm)).astype(int)
    ]
    slow = soft_noise(patch, 300, SEED + 8)
    sap = ramp(
        wood.ring + 3 * slow, len(tree.width_mm) - SAPWOOD - 1, len(tree.width_mm) - SAPWOOD + 2
    )
    laid = misfit(wood.cover, miss_px=3.0, scale=scale, seed=SEED)
    body = np.clip(
        0.80 + 0.15 * slow + 0.12 * warm + 0.10 * soft_noise(patch, 60, SEED + 9), 0.3, 1.2
    )
    base = wash(
        laid,
        sheet,
        body=(body * (1 - 0.35 * wood.sanded)).astype(np.float32),
        pool=0.2,
        options=WASH,
    )
    heart = base * (1 - 0.72 * sap)
    patch.glaze(mixed(base, {"yellow_ochre": 0.20, "raw_sienna": 0.13}))
    patch.glaze(mixed(heart, {"burnt_sienna": 0.13, "raw_sienna": 0.17}))
    near = np.exp(-((np.clip(wood.ring, 0, None) / 26) ** 2))
    patch.glaze(mixed(heart * near.astype(np.float32), {"burnt_sienna": 0.15, "paynes_grey": 0.05}))
    skin = wash(
        misfit(wood.bark, miss_px=2.5, scale=scale, seed=SEED + 1),
        sheet,
        body=0.95,
        pool=0.3,
        options=WASH,
    )
    patch.glaze(mixed(skin, {"burnt_sienna": 0.30, "paynes_grey": 0.42}))


def cut(patch: Patch, tree: Trunk, wood: Wood) -> None:
    """The graver: ring by ring, pores, rays across them, the furrows of the bark and the cracks."""
    sheet, scale = patch.sheet, patch.sheet.scale
    flakes = [patch.inside(line + np.array(PITH)) for line in rays(tree, SEED + 11)]
    pale = ink_lines(flakes, Pen.pointed(2.4), sheet, seed=SEED + 11)
    holes = patch.inside(pores(tree, SEED + 12) + np.array(PITH))
    dots = np.zeros((sheet.h, sheet.w), np.float32)
    row, column = (
        np.clip(holes[:, k].astype(int), 0, n - 1) for k, n in ((1, sheet.h), (0, sheet.w))
    )
    np.maximum.at(dots, (row, column), 1.0)
    dots = np.clip(blurred(dots, 0.95 * scale) * 5.2 * scale**2, 0, 1)
    tone = np.clip(0.34 * wood.late + 0.10 + 0.10 * soft_noise(patch, 120, SEED + 13), 0, 1)
    grain = tint(
        (tone * wood.cover).astype(np.float32), sheet, kind="stipple", grain_px=2.1, seed=SEED
    )
    drawn = np.maximum(np.maximum(wood.line * 0.80, dots * 0.78), grain * 0.62)
    drawn = drawn * (1 - 0.62 * pale) * (1 - 0.60 * wood.sanded) * wood.cover
    fissures = tint(shade_of(patch, wood.bark), sheet, kind="stipple", grain_px=2.6, seed=SEED + 2)
    split = np.maximum(wood.crack, 0)
    ink = np.maximum(np.maximum(drawn, fissures * wood.bark * 0.95), split * 0.96)
    patch.glaze([paint(blurred(ink, 0.4 * scale), INK)])


def shade_of(patch: Patch, skin: np.ndarray) -> np.ndarray:
    """How dark the bark is: in furrows that run in from its edge, and on the side away from the light."""
    x, y = patch.grid()
    turn = np.arctan2(y - PITH[1], x - PITH[0])
    away = np.hypot(x - PITH[0], y - PITH[1])
    furrow = np.sin(
        turn * 96 + 2.6 * np.sin(turn * 17) + away * 0.022 + 2.0 * soft_noise(patch, 46, SEED + 21)
    )
    side = 0.5 + 0.5 * np.cos(turn - math.radians(48))
    tone = (
        0.36 + 0.42 * ramp(furrow, 0.1, 0.8) + 0.24 * side + 0.2 * soft_noise(patch, 12, SEED + 22)
    )
    return (np.clip(tone, 0, 0.97) * skin).astype(np.float32)


def cast(patch: Patch, wood: Wood) -> None:
    """The shadow the slice throws on the sheet it lies on."""
    scale = patch.sheet.scale
    solid = np.maximum(wood.cover, wood.bark)
    by = round(34 * scale)
    moved = np.pad(solid, ((by, 0), (by, 0)))[: solid.shape[0], : solid.shape[1]]
    tone = np.maximum(blurred(moved, 26 * scale) * 0.50, blurred(moved, 8 * scale) * 0.46) * (
        1 - solid
    )
    dots = tint(tone.astype(np.float32), patch.sheet, kind="stipple", grain_px=2.9, seed=SEED + 5)
    patch.glaze([paint(dots * 0.7, "#4f4742"), paint(tone * 0.22, "indigo")])


def noted(plate: Plate, tree: Trunk) -> list[Setting]:
    """The pencil on the wood and beside it: the line, its dots, the leaders and what they lead to."""
    patch = plate.whole()
    start = np.array(PITH) - (np.array([math.cos(LINE), math.sin(LINE)]) * 40)
    last = tree.first_year + len(tree.width_mm) - 1
    lines = ruled([np.array([start, on_line(tree, last) + np.array([26, -1])])], seed=SEED)
    aside = np.array([-math.sin(LINE), math.cos(LINE)])
    dots = []
    for year in range(tree.first_year, last + 1):
        many = 3 if year % 100 == 0 else 2 if year % 50 == 0 else 1 if year % 10 == 0 else 0
        dots += [(on_line(tree, year) - aside * (10 + 9 * n))[None] for n in range(many)]
    settings: list[Setting] = []
    leaders: list[np.ndarray] = []
    for notes, top, step in ((ABOVE, 270.0, 178.0), (BELOW, 2440.0, -178.0)):
        for n, (year, text) in enumerate(notes):
            y, at = top + step * n, on_line(tree, year)
            s = np.linspace(0, 1, 40)[:, None]
            end = np.array([2826.0, y - 12])
            bend = at + (end - at) * (0.62, 0.86)
            leaders.append(at * (1 - s) ** 2 + 2 * bend * s * (1 - s) + end * s**2)
            dots.append(at[None])
            date = Setting(str(year), 58, anchor=(2846, y), face="notebook-cursive")
            said = Setting(text, 38, anchor=(2850, y + 48), face="notebook-cursive")
            # This hand's spaces are narrow, and a wrapped row keeps only one of two.
            rows = paragraph(said, 545)
            settings += [
                date,
                *(dataclasses.replace(row, text=row.text.replace(" ", "  ")) for row in rows),
            ]
    pencil = Pen.pencil(2.2)
    drawn = patch.inked([*lines, *leaders], pencil, seed=SEED)
    spots = patch.inked(dots, dataclasses.replace(pencil, width_px=6.5), seed=SEED + 1)
    patch.glaze([paint(np.maximum(drawn * 0.74, spots * 0.95), LEAD)])
    return settings


def centuries(tree: Trunk) -> list[Setting]:
    """The three hundreds, written on the wood under their dots."""
    return [
        Setting(str(year), 42, anchor=(x, y + 41), align="middle", face="notebook-cursive")
        for year, (x, y) in ((year, on_line(tree, year)) for year in (1700, 1800, 1900))
    ]


def lettered(plate: Plate) -> list[Setting]:
    """The title and the note, with the bar of the scale, which it draws."""
    patch = plate.whole()
    x, y, long = 250.0, HIGH - 90.0, 100 * PER_MM
    bar = [np.array([[x, y], [x + long, y]])]
    bar += [
        np.array([[x + k * long / 10, y], [x + k * long / 10, y - (16 if k % 5 else 26)]])
        for k in range(11)
    ]
    patch.glaze([paint(patch.inked(ruled(bar, seed=SEED), Pen.ruling(2.4), seed=SEED) * 0.9, INK)])
    face = "engraver-roman"
    title = Setting("THE YEARS OF AN OAK.", 60, anchor=(250, HIGH - 262), tracking=0.12, face=face)
    note = Setting(NOTE, 29, anchor=(250, HIGH - 204), face="engraver-italic")
    scale = Setting("100 mm", 25, anchor=(x + long + 18, y), face=face)
    return [title, *paragraph(note, 1900), scale]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Saw the slice, colour it, cut it and write on it."""
    plate = Plate.blank(SIZE, HIGH, scale=size / SIZE, seed=SEED, style=PAPER)
    tree = trunk()
    patch = plate.patch(90, 50, 2860, 2724)
    wood = sawn(tree, patch)
    cast(patch, wood)
    coloured(patch, tree, wood)
    cut(patch, tree, wood)
    pencilled = dataclasses.replace(PENCILLED, strength=0.92)
    write(plate, noted(plate, tree), pencilled, seed=SEED)
    pressed = dataclasses.replace(PENCILLED, ink=Colour("#171412"), strength=1.0, spread_px=0.45)
    write(plate, centuries(tree), pressed, seed=SEED + 1)
    write(plate, lettered(plate), ENGRAVED, seed=SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "oak-slice.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
