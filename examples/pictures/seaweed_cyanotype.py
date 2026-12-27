"""Three seaweeds printed blue by the sun, after the plates of Anna Atkins, 1843.

A cyanotype is made with no camera: iron salts are brushed on paper, a plant is laid on it, and the light turns blue what it
reaches. So the picture is computed as one. Each plant is grown by a rule and has a thickness, two
branches that cross are twice as thick, and where a branch stood off the paper its edge is soft. What light
is left turns the coat blue. The name is written on a slip of oiled paper, as hers were, and the slip shows.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/seaweed_cyanotype.py out/`; it writes `out/seaweed-cyanotype.png`.
"""

import dataclasses
import math
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from cyanotype_coat import coated
from nature_kit import Patch, Plate, paint, soft_noise, write
from painting_kit import paint_from_command
from seaweed_kit import Comb, Habit, Strand, combed, forked, ribbon, turned_over

from pyntpot.ink import Colour, PaperStyle, Pen, blurred, ramp, save_image
from pyntpot.letters import PENCILLED, PENNED, Setting, lettering_density, measure_setting

#: The picture's width and height in pixels.
SIZE, HIGH = 2600, 3300
SEED = 1843
#: How much light falls: at 1 the bare coat would be about two thirds turned.
SUN = 2.6
#: The paper under the coat, an old rag sheet.
PAPER = PaperStyle(
    paper_hex=Colour("#ebe5d4"),
    paper_tooth=0.10,
    paper_pulp=0.12,
    paper_edge="aged",
    paper_worn=0.20,
    paper_vignette=0.22,
)
#: Prussian blue where it is thin, and where it is thick.
THIN, THICK = "#3f7fb4", "#173a68"
RIBBON = Habit(reach=280, shrink=0.89, spread=(9, 23), broad=(25, 50, 25), orders=9, stops=0.03)
THREAD = Habit(
    reach=126, shrink=0.87, spread=(11, 26), broad=(13, 10, 6), orders=8, stops=0.03, pincers=True
)
#: How many forks up a ribbon bears spores.
RIPE = range(3, 7)
COMB = Comb(teeth=3, gap=34, share=0.60, orders=3, broad=14)


class Light:
    """The share of the sun that gets through to each pixel of the sheet."""

    def __init__(self, plate: Plate) -> None:
        """Begin with nothing in its way."""
        self.plate = plate
        self.through = np.ones((plate.sheet.h, plate.sheet.w), np.float32)
        whole = plate.whole()
        self.cloud = 0.34 * soft_noise(whole, 190, 11) + 0.20 * soft_noise(whole, 13, 12)

    def stop(self, patch: Patch, thick: np.ndarray, off: np.ndarray | None = None) -> None:
        """Lay something on the paper: how much light it stops, and how far each part of it stands off, 0 to 1."""
        scale = patch.sheet.scale
        clear = np.exp(-thick)
        if off is not None:
            soft = blurred(clear, max(8 * scale, 1))
            clear = clear * (1 - off) + soft * off
        self.through[patch.rows, patch.columns] *= clear.astype(np.float32)


def around(plate: Plate, strands: Sequence[Strand]) -> Patch:
    """The window that holds some strands."""
    points = np.concatenate([one.line for one in strands])
    (left, top), (right, foot) = points.min(axis=0) - 50, points.max(axis=0) + 50
    return plate.patch(left, top, right, foot)


def clumps(strands: Sequence[Strand]) -> list[list[Strand]]:
    """The strands of each clump together."""
    names = dict.fromkeys(one.clump for one in strands)
    return [[one for one in strands if one.clump == name] for name in names]


def lay_ribbon(light: Light, strands: Sequence[Strand], seed: int) -> None:
    """A forked ribbon a few cells thick: light comes through it, less at its edges and where it bore spores."""
    rng = np.random.default_rng(seed)
    for n, clump in enumerate(clumps(strands)):
        patch = around(light.plate, clump)
        scale = patch.sheet.scale
        cover = patch.filled([ribbon(one, 1.2) for one in clump])
        # A piece is one with the plant where it leaves it, and adds nothing to what lies there already.
        held = held_at_foot(patch, strands, clump[0])
        rim = ramp(1 - blurred(np.maximum(cover, held), 8 * scale), 0.15, 0.62) * 0.7
        body = 1.15 + light.cloud[patch.rows, patch.columns]
        spores = patch.filled(_spores(clump, rng)) * 0.9
        thick = cover * (1 - held) * np.clip(body + rim + spores, 0.1, None)
        light.stop(patch, thick, lifted(patch, clump, rng.uniform(-0.3, 0.75), seed + n))


def held_at_foot(patch: Patch, strands: Sequence[Strand], first: Strand) -> np.ndarray:
    """Where the plant lies already about the place a clump leaves it, fading as it goes from there."""
    there = patch.filled([ribbon(one, 1.2) for one in strands if one.clump == first.bearer])
    x, y = patch.grid()
    away = np.hypot(x - first.line[0, 0], y - first.line[0, 1])
    broad = float(first.width.max())
    return there * ramp(-away, -4.2 * broad, -1.4 * broad)


def lifted(patch: Patch, clump: Sequence[Strand], most: float, seed: int) -> np.ndarray:
    """How far a clump stands off the paper: not at all where it joins the rest, and here and there beyond."""
    x, y = patch.grid()
    foot = clump[0].line[0]
    away = ramp(np.hypot(x - foot[0], y - foot[1]), 90, 330)
    return away * ramp(soft_noise(patch, 240, seed), 0.7 - most, 1.3 - most)


def _spores(clump: Sequence[Strand], rng: np.random.Generator) -> list[np.ndarray]:
    """The dark specks scattered down the middle of a ripe ribbon, none on the young tips."""
    out = []
    for one in clump:
        for _ in range(rng.poisson(9 if one.order in RIPE else 0)):
            i = rng.integers(2, len(one.line) - 2)
            at = one.line[i] + rng.normal(0, one.width[i] * 0.15, 2)
            a = np.linspace(0, 2 * np.pi, 7, endpoint=False)
            r = rng.uniform(1.4, 4.2) * rng.uniform(0.7, 1.3, 7)
            out.append(at + np.stack([r * np.cos(a), r * np.sin(a)], axis=1))
    return out


def lay_comb(light: Light, strands: Sequence[Strand], seed: int) -> None:
    """A stiff red weed: thick stems that stop nearly all the light, and teeth that stop less."""
    rng = np.random.default_rng(seed)
    for n, clump in enumerate(clumps(strands)):
        patch = around(light.plate, clump)
        broad = [ribbon(one, 0.6) for one in clump if one.order < COMB.orders]
        teeth = [ribbon(one, 0.3) for one in clump if one.order == COMB.orders]
        thick = np.maximum(patch.filled(broad) * 2.6, patch.filled(teeth) * 1.9)
        light.stop(patch, thick, lifted(patch, clump, rng.uniform(-0.4, 0.6), seed + n))


def lay_thread(light: Light, strands: Sequence[Strand], seed: int) -> None:
    """A jointed thread: glassy between its joints, with a dark band at each."""
    rng = np.random.default_rng(seed)
    for n, clump in enumerate(clumps(strands)):
        patch = around(light.plate, clump)
        cover = patch.filled([ribbon(one, 0.4) for one in clump])
        bands = patch.filled([band for one in clump for band in _bands(one, rng)])
        light.stop(
            patch,
            cover * 0.95 + blurred(bands, 1) * 1.5,
            lifted(patch, clump, rng.uniform(-0.4, 0.5), seed + n),
        )


def _bands(one: Strand, rng: np.random.Generator) -> list[np.ndarray]:
    """The dark bands across a thread, closer together towards its tip."""
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(one.line, axis=0).T))])
    out, at = [], rng.uniform(2, 7)
    while at < run[-1]:
        here = np.array([np.interp(at + d, run, one.line[:, i]) for d in (0, 1) for i in (0, 1)])
        way = here[2:] - here[:2]
        side = np.array([-way[1], way[0]]) / max(math.hypot(*way), 1e-6)
        along = way / max(math.hypot(*way), 1e-6)
        wide = float(np.interp(at, run, one.width))
        a, b = side * wide * 0.56, along * wide * rng.uniform(0.22, 0.34)
        out.append(np.array([here[:2] + p for p in (a + b, a - b, -a - b, -a + b)]))
        at += wide * rng.uniform(1.25, 1.75) * (0.75 + 0.6 * (1 - at / run[-1]))
    return out


def lay_holdfast(light: Light, foot: tuple[float, float], size: float, seed: int) -> None:
    """The matted foot a weed held the rock by, and the few threads that tore with it."""
    rng = np.random.default_rng(seed)
    patch = light.plate.patch(foot[0] - 90, foot[1] - 60, foot[0] + 90, foot[1] + 110)
    threads = []
    for _ in range(int(size * 1.6)):
        way = np.pi / 2 + rng.normal(0, 0.75) + np.cumsum(rng.normal(0, 0.28, 7))
        step = size * rng.gamma(3, 0.075)
        moves = np.stack([np.cos(way), np.sin(way)], axis=1) * step
        start = np.array(foot) + np.array([rng.normal(0, size * 0.22), rng.uniform(-size * 0.4, 2)])
        threads.append(np.concatenate([[start], start + np.cumsum(moves, axis=0)]))
    pen = dataclasses.replace(Pen.pointed(2.2), dip_px=0, ink=1.0)
    light.stop(patch, patch.inked(threads, pen, seed=seed) * 2.0)


def lay_slip(light: Light, words: str, at: tuple[float, float], size: float, seed: int) -> None:
    """A slip of oiled paper with its corners cut off and a name on it in thick ink."""
    rng = np.random.default_rng(seed)
    x, y = at
    said = Setting(words, size, anchor=(0, 0), face="notebook-cursive")
    wide, high = measure_setting(said)[0] + size * 1.7, size * 2.3
    cut = size * 0.42
    lean = rng.uniform(-0.022, 0.022)
    top = [[cut, 0], [wide - cut, 2], [wide, cut], [wide - 3, high - cut * 1.2]]
    foot = [[wide - cut * 1.1, high], [cut * 0.8, high - 3], [2, high - cut], [0, cut * 0.9]]
    corners = np.array([*top, *foot])
    turn = np.array([[math.cos(lean), math.sin(lean)], [-math.sin(lean), math.cos(lean)]])
    outline = corners @ turn + (x, y)
    patch = light.plate.patch(x - 40, y - 40, x + wide + 40, y + high + 40)
    slip = patch.filled([outline])
    pen = dataclasses.replace(Pen.pointed(2.4), dip_px=0)
    edge = patch.inked([np.concatenate([outline, outline[:1]])], pen, seed=seed)
    folds = []
    for _ in range(5):
        start = outline[rng.integers(len(outline))] + rng.normal(0, 6, 2)
        folds.append(bent_crease(start, (x + wide / 2, y + high / 2), size, rng))
    creases = patch.inked(folds, dataclasses.replace(pen, width_px=3.0), seed=seed) * slip
    cloud = 0.44 + 0.10 * soft_noise(patch, 50, seed)
    light.stop(patch, slip * cloud + edge * 0.22 + blurred(creases, 1) * 0.22)
    scale = patch.sheet.scale
    line = Setting(
        words,
        size * scale,
        path=[
            tuple(patch.inside(np.array(p) @ turn + (x, y)))
            for p in ((size * 0.8, high * 0.62), (wide * 1.4, high * 0.62))
        ],
        face="notebook-cursive",
    )
    ink = dataclasses.replace(
        PENNED, strength=1.0, fade=0.12, rim=0.0, mottle=0.2, breaks=0.05, spread_px=0.45
    )
    light.stop(patch, lettering_density([line], patch.sheet, ink, seed=seed) * 2.6)


def bent_crease(
    start: np.ndarray, middle: tuple[float, float], size: float, rng: np.random.Generator
) -> np.ndarray:
    """A short crease that runs in from the edge of a slip."""
    way = np.array(middle) - start
    way = way / np.hypot(*way) * size * rng.uniform(0.5, 1.6)
    across = np.array([-way[1], way[0]]) * rng.normal(0, 0.4)
    return np.array([start, start + way * 0.5 + across * 0.3, start + way + across])


def fibres(plate: Plate, seed: int) -> np.ndarray:
    """The paper's own short fibres, which take less of the coat: a few thousand, thicker in some places than in others."""
    rng = np.random.default_rng(seed)
    clouds = rng.uniform((0, 0), (SIZE, HIGH), (260, 2))
    lines = []
    for _ in range(5200):
        at = clouds[rng.integers(260)] + rng.normal(0, 210, 2)
        way, length = rng.uniform(0, np.pi), rng.gamma(2.2, 4.0) + 3
        turns = way + np.cumsum(rng.normal(0, 0.35, 5))
        moves = np.stack([np.cos(turns), np.sin(turns)], axis=1) * length / 5
        lines.append(np.concatenate([[at], at + np.cumsum(moves, axis=0)]))
    pen = Pen(width_px=1.15, vary=0.4, ink=0.8, skip=0.4)
    return plate.whole().inked(lines, pen, seed=seed)


def specks(plate: Plate) -> list[np.ndarray]:
    """Dust and sand that lay on the paper while it was in the sun, and the holes of the two pins that held it."""
    rng = np.random.default_rng(SEED + 5)
    out = []
    for _ in range(150):
        at = rng.uniform((130, 130), (SIZE - 130, HIGH - 220))
        a = np.linspace(0, 2 * np.pi, 8, endpoint=False)
        r = min(rng.gamma(1.3, 1.1) + 0.7, 7) * rng.uniform(0.6, 1.4, 8)
        out.append(at + np.stack([r * np.cos(a), r * np.sin(a)], axis=1))
    return out


def expose(plate: Plate, light: Light) -> None:
    """Turn the coat blue by the light that reached it, and wash out what is left."""
    whole = plate.whole()
    sheet = plate.sheet
    sun = SUN * (1 + 0.10 * soft_noise(whole, 900, 3) + 0.06 * soft_noise(whole, 230, 4))
    turned = (1 - np.exp(-sun * light.through)) / (1 - math.exp(-SUN))
    blue = coated(plate, SEED) * turned * (1 + 0.06 * soft_noise(whole, 90, 8))
    grain = 1 + 0.13 * (sheet.gran - 0.5) + 0.16 * (sheet.fine - 0.5) - 0.05 * sheet.paper
    blue = np.clip(blue * grain * (1 - 0.26 * fibres(plate, SEED)), 0, 1).astype(np.float32)
    whole.glaze([paint(blue * 0.85, THIN), paint(blue**1.6 * 0.86, THICK)])


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Print the sheet."""
    plate = Plate.blank(SIZE, HIGH, scale=size / SIZE, seed=SEED, style=PAPER)
    light = Light(plate)
    plant = turned_over(forked((1090, 2170), -93, RIBBON, np.random.default_rng(4)))
    lay_ribbon(light, plant, seed=20)
    lay_comb(light, combed((2110, 2790), -103, 1130, COMB, np.random.default_rng(0)), seed=60)
    lay_thread(light, forked((500, 2880), -80, THREAD, np.random.default_rng(3)), seed=90)
    small = dataclasses.replace(RIBBON, reach=90, broad=(22, 30, 20), orders=3)
    lay_ribbon(light, forked((1230, 2640), -158, small, np.random.default_rng(12)), seed=40)
    for n, (foot, broad) in enumerate((((1090, 2170), 30), ((500, 2880), 15), ((2110, 2790), 13))):
        lay_holdfast(light, foot, broad, seed=120 + n)
    lay_slip(light, "Dictyota dichotoma", (800, 2300), 60, seed=1)
    lay_slip(light, "Plocamium coccineum", (1360, 2815), 50, seed=2)
    lay_slip(light, "Ceramium diaphanum", (610, 2780), 48, seed=3)
    light.stop(plate.whole(), plate.whole().filled(specks(plate)) * 1.8)
    expose(plate, light)
    note = Setting("after Anna Atkins, 1843", 76, anchor=(1560, HIGH - 48), face="quick-cursive")
    write(plate, [note], dataclasses.replace(PENCILLED, strength=0.86, spread_px=0.5), seed=SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "seaweed-cyanotype.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
