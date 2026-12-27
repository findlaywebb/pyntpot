"""The three things Syme names for his Bluish Green: a thrush's egg, the under side of a wild rose leaf, and beryl.

`rose_leaf` is five leaflets on a stalk, each a toothed outline with its veins; seen from below the veins stand out. `beryl`
is a six-sided prism lying askew, its faces told apart by how close they are ruled. Both are washed in the mixture they are
given and then worked over with a pen. `thrush_egg` is an `egg_kit.Shell`, spotted and then rounded with stipple.

It is a helper for `werner_colours.py`, not a picture. The shapes are drawn by rule and from no specimen.
"""

import dataclasses
import itertools
import math

import numpy as np
from egg_kit import Marks, Shell, egg_patch, marks_on
from nature_kit import Patch, Plate, loose_ring, mixed, paint, soft_noise

from pyntpot.ink import Pen, WashOptions, blurred, ink_lines, ramp, tint, wash

#: The pen's ink, and the red of a rose's stalk.
INK, STALK = "#33372f", "#96543a"
#: How a leaflet and a face of the crystal are washed.
LEAF = WashOptions(wobble=2.2, dry=1.0, rim_px=6.0, gran=0.30, uneven=0.42, tooth=0.40)
FACE = WashOptions(wobble=1.4, dry=0.8, rim_px=4.0, gran=0.18, uneven=0.30, tooth=0.36)
#: The grey a shadow is mixed from, and how it is washed.
SHADE = {"paynes_grey": 0.46, "burnt_sienna": 0.14}
CAST = WashOptions(wobble=1.8, dry=1.0, rim_px=4.0, gran=0.26, uneven=0.30, tooth=0.40)
#: How many teeth a side of a leaflet has, and how many veins leave its midrib on each side.
TEETH, VEINS = 19, 8
#: How far apart the lines are ruled on the crystal's faces, from the one in the light to the one in the shade.
GAPS = (13.0, 7.5, 4.4)
#: How many pixels a millimetre of a spot on the egg is.
SPOTS_PX = 12.0

type Mixture = dict[str, float]


@dataclasses.dataclass(frozen=True, eq=False)
class Leaflet:
    """One leaflet: where it joins the stalk, the way it points in degrees, its length, its breadth, and how it bends."""

    foot: np.ndarray
    turn: float
    long: float
    broad: float
    bend: float

    def at(self, s: np.ndarray, off: np.ndarray) -> np.ndarray:
        """Places on the sheet: so far up the midrib, 0 to 1, and so far to its right, in half breadths."""
        way = math.radians(self.turn) + self.bend * (s - 0.35)
        steps = np.linspace(0, 1, 101)
        ways = math.radians(self.turn) + self.bend * (steps - 0.35)
        run = np.stack([np.cos(ways), np.sin(ways)], 1).cumsum(0) * self.long / 100
        spine = np.stack([np.interp(s, steps, run[:, k]) for k in (0, 1)], -1)
        side = np.stack([-np.sin(way), np.cos(way)], -1)
        return self.foot + spine + side * (np.asarray(off) * self.broad / 2)[..., None]

    def edge(self, s: np.ndarray) -> np.ndarray:
        """Half its breadth at a place up the midrib, before the teeth: widest below the middle, and pointed."""
        return np.sin(np.pi * np.clip(s, 0, 1) ** 0.82) ** 0.80 * (1 - 0.10 * s)

    def outline(self, seed: int) -> np.ndarray:
        """Once round, toothed, each tooth leaning towards the tip and no two alike."""
        rng = np.random.default_rng(seed)
        sides = []
        for hand in (-1, 1):
            s = np.linspace(0, 1, 420)
            place = np.sort((np.arange(TEETH + 1) + rng.uniform(-0.22, 0.22, TEETH + 1)) / TEETH)
            place[[0, -1]] = 0, 1
            n = np.clip(np.searchsorted(place, s, side="right") - 1, 0, TEETH - 1)
            along = (s - place[n]) / np.maximum(place[n + 1] - place[n], 1e-3)
            tooth = along**1.5 * rng.uniform(0.05, 0.10, TEETH)[n] * np.sin(np.pi * s) ** 0.4
            sides.append(self.at(s, hand * (self.edge(s) * 0.93 + tooth)))
        return np.concatenate([sides[0], sides[1][::-1]])

    def veins(self, seed: int) -> list[np.ndarray]:
        """The midrib and the veins off it, bowed forward to the edge."""
        rng = np.random.default_rng(seed)
        lines = [self.at(np.linspace(0, 0.985, 60), np.zeros(60))]
        for hand in (-1, 1):
            for n in range(VEINS):
                foot = 0.05 + 0.76 * (n + rng.uniform(-0.18, 0.18) + 0.25 * (hand > 0)) / VEINS
                reach = 0.18 + 0.05 * rng.uniform()
                t = np.linspace(0, 0.95, 26)
                s = np.clip(foot + reach * t**1.5, 0, 0.99)
                lines.append(self.at(s, hand * t * self.edge(s[-1:]) * 0.97))
        return lines

    def net(self, veins: list[np.ndarray], seed: int) -> list[np.ndarray]:
        """The small veins that join one vein to the next, broken and uneven."""
        rng = np.random.default_rng(seed)
        out = []
        for low, high in itertools.pairwise(veins[1:]):
            for at in np.arange(5, 25, 1.7):
                a, b = low[min(int(at + rng.uniform(-1, 1)), 25)], high[min(int(at * 0.92), 25)]
                if np.hypot(*(b - a)) > self.long * 0.22:
                    continue
                t = np.linspace(0, 1, 9)[:, None]
                sag = np.array([rng.normal(0, 5), rng.normal(0, 5)]) * np.sin(np.pi * t)
                out.append((a + (b - a) * t + sag)[: rng.integers(5, 10)])
        return out


def _shadow(patch: Patch, shapes: list[np.ndarray], drop: float, seed: int) -> None:
    """What a thing throws on the sheet, down and to the right: one stroke of grey wash with a hard edge."""
    moved = [
        loose_ring(shape + np.array([drop, drop * 1.2]), 3.0, seed + n)
        for n, shape in enumerate(shapes)
    ]
    body = np.clip(0.62 + 0.16 * soft_noise(patch, 110, seed), 0.3, 0.9).astype(np.float32)
    laid = wash(patch.filled(moved), patch.sheet, body=body, pool=0.20, options=CAST)
    patch.glaze(mixed(laid * (1 - patch.filled(shapes)), SHADE))


def rose_leaf(plate: Plate, stalk: np.ndarray, green: Mixture, seed: int) -> None:
    """A leaf lying on its face: its stalk from the cut end to the tip, `(n, 2)`, and five leaflets along it."""
    box = np.concatenate([stalk.min(0) - 420, stalk.max(0) + 420])
    patch = plate.patch(*box)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(stalk, axis=0).T))])
    heads = np.degrees(np.unwrap(np.arctan2(*np.gradient(stalk, axis=0).T[::-1])))
    leaflets = []
    for at, aside, long, bend in (
        (0.44, -62, 330, 0.34),
        (0.47, 60, 350, -0.40),
        (0.76, -56, 400, 0.30),
        (0.79, 58, 385, -0.26),
        (1.0, 3, 450, 0.16),
    ):
        spot = at * run[-1]
        foot = np.array([np.interp(spot, run, stalk[:, k]) for k in (0, 1)])
        turn = float(np.interp(spot, run, heads)) + aside
        leaflets.append(Leaflet(foot, turn, long, long * 0.60, bend))
    rings = [one.outline(seed + n) for n, one in enumerate(leaflets)]
    _shadow(patch, rings, 13, seed)
    for n, (one, ring) in enumerate(zip(leaflets, rings, strict=True)):
        _leaflet(patch, one, ring, green, seed + 20 * n)
    _stalk(patch, stalk, seed)


def _leaflet(patch: Patch, one: Leaflet, ring: np.ndarray, green: Mixture, seed: int) -> None:
    """One leaflet: the wash, a second on the side away from the light, the veins lifted out, and the pen."""
    scale = patch.sheet.scale
    cover = patch.filled([ring])
    body = np.clip(0.76 + 0.20 * soft_noise(patch, 130, seed), 0.4, 1).astype(np.float32)
    patch.glaze(mixed(wash(cover, patch.sheet, body=body, pool=0.22, options=LEAF) * 1.3, green))
    s = np.linspace(0, 1, 60)
    half = np.concatenate([one.at(s, np.zeros(60)), one.at(s[::-1], 0.96 * one.edge(s[::-1]))])
    turned = blurred(patch.filled([half]), 5 * scale) * cover
    veins = one.veins(seed + 1)
    ribs = [patch.inside(v) for v in veins]
    taper = [np.linspace(1.5, 0.35, len(v)) for v in ribs[:1]] + [
        np.linspace(1.0, 0.3, len(v)) for v in ribs[1:]
    ]
    broad = ink_lines(ribs, Pen.pointed(6.2), patch.sheet, seed=seed, widths=taper)
    between = np.clip(1 - 1.6 * blurred(broad, 5 * scale), 0, 1)
    dark = (0.26 * turned + 0.20 * between * (0.8 + 0.3 * soft_noise(patch, 40, seed + 2))) * cover
    patch.glaze([paint(dark * 0.40, "sap_green"), paint(dark * 0.26, "cerulean")])
    patch.glaze([paint(broad * 0.62, "chinese_white")])
    lee = [v + np.array([2.0, 2.4]) for v in veins]
    fine = ink_lines(
        [patch.inside(v) for v in lee], Pen.pointed(1.9), patch.sheet, seed=seed + 3, widths=taper
    )
    net = patch.inked(one.net(veins, seed + 4), Pen.pointed(0.95), seed=seed + 5)
    line = patch.inked([np.concatenate([ring, ring[:4]])], Pen.pointed(1.8), seed=seed + 6)
    patch.glaze([paint(np.maximum(np.maximum(fine * 0.72, net * 0.42), line * 0.80), INK)])


def _stalk(patch: Patch, stalk: np.ndarray, seed: int) -> None:
    """The stalk, thicker at its cut end, with a few hooked prickles under it."""
    rng = np.random.default_rng(seed + 90)
    widths = np.linspace(1.35, 0.55, len(stalk))
    inside = patch.inside(stalk)
    stem = ink_lines([inside], Pen.pointed(9.5), patch.sheet, seed=seed, widths=[widths])
    patch.glaze([paint(stem * 0.95, "chinese_white"), paint(stem * 0.62, STALK)])
    hooks = []
    for at in np.linspace(0.06, 0.92, 9) + rng.normal(0, 0.02, 9):
        n = int(at * (len(stalk) - 2))
        way = stalk[n + 1] - stalk[n]
        way /= np.hypot(*way)
        off = np.array([-way[1], way[0]]) * rng.choice((-1, 1))
        t = np.linspace(0, 1, 8)[:, None]
        hooks.append(stalk[n] + off * (5 + 13 * t) - way * 11 * t**2)
    lee = [stalk + np.array([1.8, 4.2]), stalk - np.array([1.4, 4.0])]
    pen = patch.inked([*lee, *hooks], Pen.pointed(2.0), seed=seed + 1)
    patch.glaze([paint(pen * 0.85, INK)])


@dataclasses.dataclass(frozen=True)
class Prism:
    """A crystal: the middle of its flat end, its half breadth, the way it runs in degrees, its length and its twist."""

    x: float
    y: float
    wide: float
    turn: float
    long: float
    twist: float

    def corners(self) -> tuple[np.ndarray, np.ndarray]:
        """The six corners of the flat end, and the same six where the crystal is broken off."""
        a = np.radians(self.twist + 60 * np.arange(6))
        way = math.radians(self.turn)
        along, across = (
            np.array([math.cos(way), math.sin(way)]),
            np.array([-math.sin(way), math.cos(way)]),
        )
        end = np.outer(np.sin(a) * 0.36, along) + np.outer(np.cos(a), across)
        near = np.array([self.x, self.y]) + end * self.wide
        return near, near + along * self.long

    def faces(self, rng: np.random.Generator) -> list[tuple[np.ndarray, np.ndarray]]:
        """The sides that are seen, from the left: the top edge of each, and its outline, ragged where it broke."""
        near, far = self.corners()
        down = far[0] - near[0]
        down /= np.hypot(*down)
        faces = []
        for k in range(6):
            pair = [k, (k + 1) % 6]
            if ((near[pair].mean(0) - near.mean(0)) @ down) <= 0:
                continue
            t = np.linspace(0, 1, 14)
            rough = far[pair[1]] + (far[pair[0]] - far[pair[1]]) * t[:, None]
            rough += down * (rng.normal(0, 11, 14) * np.sin(np.pi * t))[:, None]
            faces.append((near[pair], np.concatenate([near[pair], rough])))
        return sorted(faces, key=lambda one: float(one[0][:, 0].mean()))


def _ruling(
    top: np.ndarray, run: np.ndarray, gap: float, rng: np.random.Generator
) -> list[np.ndarray]:
    """Lines down a face, `gap` apart; on the face turned to the light they begin and end anywhere."""
    across = np.hypot(*(top[1] - top[0]))
    out = []
    for at in np.arange(gap / 2, across, gap):
        start = top[0] + (top[1] - top[0]) * (at + rng.normal(0, 0.7)) / across
        a, b = np.sort(rng.uniform(0, 1, 2)) if gap == GAPS[0] else (rng.uniform(0, 0.05), 1)
        out.append(start + run * 0.985 * np.linspace(a, b, 40)[:, None])
    return out


def thrush_egg(plate: Plate, shell: Shell, marks: Marks, green: Mixture, seed: int) -> None:
    """The egg: its shadow, a wash that stops short at the gleam, its black spots, and stipple round its dark side."""
    patch = egg_patch(plate, shell)
    ring = shell.outline()
    _shadow(patch, [ring], 22, seed)
    dark, gleam = shell.shade(*patch.grid())
    cover = patch.filled([ring])
    body = np.clip(0.70 + 0.22 * dark + 0.10 * soft_noise(patch, 70, seed), 0.3, 1)
    kept = body * (1 - 0.8 * gleam)
    laid = wash(cover, patch.sheet, body=kept.astype(np.float32), pool=0.16, options=FACE)
    patch.glaze(mixed(laid * 1.3, green))
    spots = patch.filled(marks_on(shell, marks, SPOTS_PX, seed + 1))
    thick = np.clip(0.88 + 0.3 * soft_noise(patch, 6, seed), 0.4, 1)
    patch.glaze(mixed(spots * thick * cover, marks.mix))
    tone = np.clip(ramp(dark, 0.10, 1.0) * 0.58 - 0.02, 0, 1) * cover
    smooth = blurred(tone, 2) / np.maximum(blurred(cover, 2), 0.05)
    dots = tint(
        np.minimum(tone, smooth).astype(np.float32),
        patch.sheet,
        kind="stipple",
        grain_px=2.6,
        seed=seed,
    )
    edge = patch.inked([np.concatenate([ring, ring[:4]])], Pen.pointed(1.8), seed=seed + 2)
    patch.glaze([paint(tone * 0.20, "indigo"), paint(np.maximum(dots * 0.72, edge * 0.8), INK)])


def beryl(plate: Plate, crystal: Prism, green: Mixture, seed: int) -> None:
    """The crystal: its shadow, a wash to each face, the ruling along it, and flaws inside."""
    rng = np.random.default_rng(seed)
    near, far = crystal.corners()
    patch = plate.patch(*(np.minimum(near, far).min(0) - 60), *(np.maximum(near, far).max(0) + 60))
    run = far[0] - near[0]
    faces = crystal.faces(rng)
    _shadow(patch, [face for _, face in faces], 17, seed)
    lines: list[np.ndarray] = []
    for n, (top, face) in enumerate(faces):
        weight = (0.42, 0.72, 1.0)[min(n, 2)]
        body = np.clip(weight * (0.82 + 0.2 * soft_noise(patch, 60, seed + n)), 0.1, 1)
        laid = wash(
            patch.filled([face]),
            patch.sheet,
            body=body.astype(np.float32),
            pool=0.24,
            options=FACE,
        )
        patch.glaze([*mixed(laid * 1.15, green), paint(laid * 0.16 * weight, "indigo")])
        lines += _ruling(top, run, GAPS[min(n, 2)], rng)
    end = patch.filled([near])
    pale = wash(end, patch.sheet, body=0.30, pool=0.30, options=FACE)
    patch.glaze([paint(end * 0.45, "chinese_white"), *mixed(pale, green)])
    flaws = [
        near.mean(0)
        + run * at
        + np.outer(np.linspace(-1, 1, 12), [crystal.wide * 0.5, rng.uniform(-14, 14)])
        + rng.normal(0, 2.4, (12, 2))
        for at in (0.33, 0.41, 0.74)
    ]
    widths = [np.linspace(1.0, rng.uniform(0.25, 0.8), 40) for _ in lines]
    inside = [patch.inside(v) for v in lines]
    fine = ink_lines(inside, Pen.pointed(1.3), patch.sheet, seed=seed, widths=widths)
    edges = [np.concatenate([face, face[:1]]) for face in (*(one for _, one in faces), near)]
    pen = patch.inked(edges, Pen.pointed(2.3), seed=seed + 1)
    cracks = patch.inked(flaws, Pen.pointed(1.2), seed=seed + 2)
    patch.glaze([paint(np.maximum(np.maximum(fine * 0.62, pen * 0.88), cracks * 0.6), INK)])
    _gleam(patch, near, run / np.hypot(*run), faces[0][1], seed)


def _gleam(patch: Patch, near: np.ndarray, down: np.ndarray, face: np.ndarray, seed: int) -> None:
    """The bright streak down the first face, broken as a dry brush of white leaves it."""
    x, y = patch.grid()
    streak = (x - near[:, 0].min()) * abs(down[1]) - (y - near[:, 1].mean()) * down[0]
    bright = ramp(streak, 16, 24) * (1 - ramp(streak, 34, 46)) * patch.filled([face])
    broken = np.clip(0.75 + 0.7 * soft_noise(patch, 26, seed + 8), 0, 1)
    patch.glaze([paint(bright * broken * 0.7, "chinese_white")])
