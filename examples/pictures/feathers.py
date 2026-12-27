"""Three feathers from a field, painted barb by barb on a sheet of drawing paper, one of them half done.

A feather is a shaft with a comb of barbs down each side, hooked together until something parts them. Each barb here is
drawn, a few thousand in all: it carries its own piece of the pattern a little out of step with the next, which is why
the bars are ragged, and where the vane has split the barbs on each side lean away. The tawny owl's is coloured as far as its
middle. The rest of it is still the pencil it was planned in.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/feathers.py out/`; it writes `out/feathers.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from feather_kit import Feather, Vane, barbs, line_of, shaft, sides, tuft, vane
from feather_patterns import FEATHERS, Kind
from nature_kit import Patch, Plate, mixed, paint, soft_noise, write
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
    save_image,
    tint,
    wash,
)
from pyntpot.letters import PENCILLED, Setting

#: The picture's width and height in pixels.
SIZE, HIGH = 3300, 2500
SEED = 1789
LEAD, SHADOW, DOWN = "#4a4744", "#5c5a60", "#7d746c"
WASH = WashOptions(wobble=1.0, dry=0.6, rim_px=3.0, gran=0.22, uneven=0.25, tooth=0.36)
PAPER = PaperStyle(
    paper_hex=Colour("#f3eee0"),
    paper_tooth=0.09,
    paper_pulp=0.10,
    paper_edge="aged",
    paper_worn=0.10,
    paper_vignette=0.14,
)
#: One barb in so many is drawn in the part still in pencil, and how far from the brush's edge the barbs stop.
SPARSE, RAGGED = 7, 0.018
#: The fewest points of a barb worth a stroke.
FEWEST = 4


@dataclasses.dataclass(frozen=True, eq=False)
class Laid:
    """A feather on its part of the sheet, and how far each pixel of it is finished."""

    kind: Kind
    patch: Patch
    vane: Vane
    done: np.ndarray

    @property
    def feather(self) -> Feather:
        """How it grows."""
        return self.kind.feather


def ended(kind: Kind, up: np.ndarray, barb: np.ndarray, out: np.ndarray) -> np.ndarray:
    """1 where the brush has been: up to about `kind.done`, barb by barb and farther along some than others."""
    rng = np.random.default_rng(kind.feather.seed + 9)
    late = rng.normal(0, RAGGED, 4096)[np.round(barb).astype(int) % 4096]
    return ramp(up + late - 0.05 * out**2, kind.done - 0.004, kind.done + 0.004)


def laid(plate: Plate, kind: Kind) -> Laid:
    """Set a feather on the sheet."""
    f = kind.feather
    spine = f.at(np.linspace(0, 1, 60))
    room = 60 + 1.7 * max(value for knots in f.wide for _, value in knots)
    (left, top), (right, foot) = spine.min(axis=0) - room, spine.max(axis=0) + room
    patch = plate.patch(left, top, right, foot)
    grown = vane(f, patch)
    return Laid(kind, patch, grown, ended(kind, grown.up, grown.barb, grown.out) * grown.cover)


def cast(one: Laid) -> None:
    """The thin shadow under it, close, for a feather weighs nothing and lies flat."""
    patch, scale = one.patch, one.patch.sheet.scale
    solid = blurred(one.done, 1)
    if one.kind.done == 0:
        solid = np.maximum(solid, patch.filled([shaft(one.feather)]))
    tone = np.zeros_like(solid)
    for by, dark in ((7, 0.50), (15, 0.34), (24, 0.16)):
        n = max(round(by * scale), 1)
        moved = np.pad(solid, ((n, 0), (n // 2, 0)))[: solid.shape[0], : solid.shape[1]]
        tone = np.maximum(tone, blurred(moved, by * 0.42 * scale) * dark)
    tone = np.clip(tone - 0.03, 0, 1) * (1 - solid)
    grain = tint(
        tone.astype(np.float32), patch.sheet, kind="crayon", grain_px=1.2, seed=one.feather.seed
    )
    patch.glaze([paint(grain * 0.60 + tone * 0.25, SHADOW)])


def coloured(one: Laid) -> None:
    """The washes: the ground of the vane, then its pattern, each barb a little out of step."""
    patch, v, kind, scale = one.patch, one.vane, one.kind, one.patch.sheet.scale
    rng = np.random.default_rng(kind.feather.seed + 3)
    step = rng.normal(0, 1, 4096)
    step = 0.75 * step + 0.9 * np.convolve(step, np.ones(9) / 3, "same")
    up = v.up + kind.ragged * step[np.round(v.barb).astype(int) % 4096]
    v = dataclasses.replace(v, up=up)
    soft = soft_noise(patch, 70, kind.feather.seed + 4)
    for n, (pattern, mix) in enumerate(kind.marks):
        where = np.clip(pattern(v, soft), 0, 1) * one.done
        where = blurred(where.astype(np.float32), 0.8 * scale)
        if n == 0:
            where = misfit(where, miss_px=2.0, scale=scale, seed=kind.feather.seed)
        body = np.clip(0.86 + 0.22 * soft_noise(patch, 40, kind.feather.seed + 5 + n), 0.3, 1.2)
        patch.glaze(mixed(wash(where, patch.sheet, body=body, pool=0.2, options=WASH), mix))
    # The vane falls away from the shaft on the side turned from the light, and a little at both rims.
    fall = 0.55 * np.exp(-v.out / 0.13) + 0.22 * (v.side == 1) + 0.25 * v.out**3
    shade = np.clip(fall * (0.8 + 0.3 * soft), 0, 1) * one.done
    grain = tint(
        shade.astype(np.float32),
        patch.sheet,
        kind="crayon",
        grain_px=1.3,
        seed=kind.feather.seed + 12,
    )
    patch.glaze([paint(grain * 0.34, SHADOW)])


def drawn(one: Laid) -> None:
    """Every barb with a fine brush: dark where the pattern is dark, hardly there where it is pale, darkest by the shaft."""
    patch, kind, scale = one.patch, one.kind, one.patch.sheet.scale
    soft = soft_noise(patch, 70, kind.feather.seed + 4)
    tone = blurred(np.clip(kind.dark(one.vane, soft), 0, 1).astype(np.float32), 1.2 * scale)
    lines, widths = [], []
    for side, n, u, points in barbs(kind.feather):
        done = ended(kind, np.full(len(u), side.starts[n]), np.full(len(u), n), u) >= 1
        if done.sum() < FEWEST:
            continue
        at = patch.inside(points)
        x = np.clip(at[:, 0].astype(int), 0, patch.sheet.w - 1)
        y = np.clip(at[:, 1].astype(int), 0, patch.sheet.h - 1)
        lines.append(at[done])
        thin = np.interp(u, [0, 0.12, 0.85, 1], [1.15, 1.0, 0.9, 0.55])
        widths.append(((0.42 + 1.15 * tone[y, x]) * thin)[done])
    brush = dataclasses.replace(Pen.pointed(1.7), dip_px=0.0, skip=0.05, lift_px=12.0, lift_to=0.2)
    fine = ink_lines(lines, brush, patch.sheet, seed=kind.feather.seed, widths=widths)
    patch.glaze([paint(fine * (0.52 + 0.40 * tone), kind.ink)])


def softened(one: Laid) -> None:
    """The down, a pale wash with every loose barb over it."""
    kind, patch, f = one.kind, one.patch, one.feather
    if kind.down_count == 0 or kind.done > f.down:
        return
    loose = tuft(f, kind.down_count, kind.down_long)
    fine = dataclasses.replace(Pen.pointed(1.15), dip_px=0.0, skip=0.1, lift_px=40.0, lift_to=0.1)
    under = patch.inked(loose[::2], fine, seed=f.seed + 6)
    over = patch.inked(loose[1::2], fine, seed=f.seed + 7)
    haze = blurred(patch.inked(loose, Pen.pointed(5.0), seed=f.seed + 8), 7 * patch.sheet.scale)
    soft = tint(haze * 0.6, patch.sheet, kind="crayon", grain_px=1.1, seed=f.seed + 9)
    patch.glaze([paint(soft * 0.34, DOWN), paint(haze * 0.10, DOWN), paint(under * 0.62, DOWN)])
    patch.glaze([paint(over * 0.55, "lead_white"), paint(over * 0.30, DOWN)])


def shafted(one: Laid) -> None:
    """The shaft: horn, pale on the side to the light and dark along the other."""
    patch, kind, f, scale = one.patch, one.kind, one.feather, one.patch.sheet.scale
    whole = patch.filled([shaft(f)])
    x, y = patch.grid()
    s = np.linspace(0, 1, 500)
    spine = f.at(s)
    lie = np.argmin(np.abs(spine[:, 0][None] - x[0][:, None]), axis=1)
    upper = y < np.interp(np.arange(patch.sheet.w), np.arange(patch.sheet.w), spine[lie, 1])[None]
    done = np.where(whole > 0, ramp(s[lie][None], kind.done - 0.004, kind.done + 0.004), 0) * whole
    cover = done.astype(np.float32)
    patch.glaze([paint(cover * 0.86, "lead_white")])
    patch.glaze(mixed(wash(cover, patch.sheet, body=0.9, pool=0.3, options=WASH), kind.horn))
    patch.glaze([paint(blurred(cover * (1 - upper), 0.8 * scale) * 0.42, kind.ink)])
    ring = shaft(f)
    half = len(ring) // 2
    edges = [ring[:half], ring[half:]]
    inked = patch.inked(edges, dataclasses.replace(Pen.pointed(1.7), dip_px=0.0), seed=f.seed + 8)
    patch.glaze([paint(inked * 0.75 * ramp(s[lie][None], kind.done - 0.01, kind.done), kind.ink)])


def pencilled(one: Laid) -> None:
    """What the pencil planned: the outline, the shaft, where the bars go, and a barb here and there for the lean of them."""
    kind, patch, f = one.kind, one.patch, one.feather
    if kind.done <= f.down:
        return
    rng = np.random.default_rng(f.seed + 11)
    ring, reach = shaft(f), kind.done + 0.05
    half = len(ring) // 2
    n = int(half * reach)
    firm, faint = [ring[:n], ring[::-1][:n]], []
    for side in sides(f):
        up = np.linspace(f.vane - 0.004, reach, 90)
        rim = line_of(
            side,
            up,
            np.full(90, 1.0) + 0.012 * np.convolve(rng.normal(0, 1, 98), np.ones(9) / 3, "valid"),
        )
        firm += [rim[:38], rim[36:70], rim[69:]]
        for bar in kind.bars:
            if f.vane < bar < reach:
                u = np.linspace(0.04, 0.97, 24)
                wave = 0.0022 * np.convolve(rng.normal(0, 1, 32), np.ones(9) / 3, "valid")
                faint.append(line_of(side, bar + wave + rng.normal(0, 0.002), u))
        for k in range(0, len(side.starts), SPARSE):
            if side.starts[k] < reach:
                u = np.linspace(0.03, rng.uniform(0.35, 0.98), 14)
                faint.append(
                    side.points(np.full(14, float(k + rng.integers(-2, 3)) % len(side.starts)), u)
                )
    firm += tuft(f, 16, kind.down_long * 0.8)
    strong = patch.inked(firm, Pen.pencil(2.3), seed=f.seed)
    light = patch.inked(faint, Pen.pencil(1.6), seed=f.seed + 1)
    patch.glaze([paint(np.maximum(strong * 0.72, light * 0.42), LEAD)])


def study(plate: Plate, x: float, y: float) -> None:
    """Three barbs under a glass, in pencil: the barbules of one lie over those of the next, and hook on to them."""
    rng = np.random.default_rng(SEED)
    patch = plate.patch(x - 40, y - 160, x + 620, y + 300)
    firm, faint = [], []
    for k in range(3):
        along = np.linspace(0, 1, 40)
        barb = np.stack(
            [x + 26 * k + 520 * along, y + 78 * k - 90 * along - 34 * along * (1 - along)], 1
        )
        firm += [barb, barb + np.array((1.5, 7.5))]
        for at in np.arange(0.03, 0.97, 0.030):
            foot = np.array([np.interp(at, along, barb[:, 0]), np.interp(at, along, barb[:, 1])])
            t = np.linspace(0, 1, 14)[:, None]
            up = np.array([62.0, -66.0]) * rng.uniform(0.88, 1.08)
            stem = foot + up * t + np.array([-8.0, -7.0]) * np.sin(np.pi * t)
            turn = np.linspace(-0.6, 2.4, 8)[:, None]
            hook = stem[-1] + 5.0 * np.concatenate([np.sin(turn), 1 - np.cos(turn)], 1)
            firm.append(np.concatenate([stem, hook[1:]]))
            down = np.array([52.0, 34.0]) * rng.uniform(0.85, 1.1)
            faint.append(foot + (1, 7) + down * t + np.array([6.0, -6.0]) * np.sin(np.pi * t))
    strong = patch.inked(firm, Pen.pencil(2.0), seed=SEED)
    light = patch.inked(faint, Pen.pencil(1.6), seed=SEED + 1)
    patch.glaze([paint(np.maximum(strong * 0.66, light * 0.44), LEAD)])


def notes() -> list[Setting]:
    """What each is, in pencil."""
    said = (
        ("Cock pheasant, from the tail", 1330, 700, 46),
        ("Jay, from the wing, larger than life", 190, 1440, 46),
        ("Tawny owl, from the wing", 2090, 2390, 46),
        ("the barbs, much larger, and the", 2470, 1300, 36),
        ("barbules that hook them together", 2470, 1350, 36),
    )
    return [
        Setting(text.replace(" ", "  "), size, anchor=(x, y), face="notebook-cursive")
        for text, x, y, size in said
    ]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the sheet."""
    plate = Plate.blank(SIZE, HIGH, scale=size / SIZE, seed=SEED, style=PAPER)
    for kind in FEATHERS:
        one = laid(plate, kind)
        cast(one)
        pencilled(one)
        softened(one)
        coloured(one)
        drawn(one)
        shafted(one)
    study(plate, 2490, 1062)
    write(plate, notes(), PENCILLED, seed=SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "feathers.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
