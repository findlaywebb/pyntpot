"""Fourteen radiolarians on a black ground, as a plate drawn on stone after Ernst Haeckel.

Each is built in three dimensions by the rule of its kind: globes one inside another, a cone in joints, a star of three
arms, twenty spines by Mueller's law. Then it is disturbed as living things are. The pores show what is behind them.
One black stone prints it all: the ground round the forms, and the stipple that turns them, on cream
paper left bare for the light; a grey, a buff and a little red are printed under it, not quite in place.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/radiolaria.py out/`; it writes `out/radiolaria.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from lattice_kit import Look, seen
from nature_kit import Patch, Plate, paint, soft_noise, write
from painting_kit import paint_from_command
from radiolarian_forms import BUILT, Form

from pyntpot.ink import Colour, PaperStyle, blurred, misfit, ramp, save_image, tint
from pyntpot.letters import ENGRAVED, Setting, lettering_density, paragraph

#: The picture's width and height in pixels, and the box the black stone prints.
SIZE, HIGH = 2700, 3600
LEFT, TOP, RIGHT, FOOT = 130, 130, 2570, 3270
SEED = 1887
INK, GREY = "#171412", "#8d949c"
PAPER = PaperStyle(
    paper_hex=Colour("#efe7d3"),
    paper_tooth=0.05,
    paper_pulp=0.09,
    paper_edge="aged",
    paper_worn=0.12,
    paper_vignette=0.2,
)
#: Where the number of each form is left bare in the black.
NUMBERS = (
    (1010, 2060), (2400, 980), (390, 900), (2260, 2890), (330, 2640), (1560, 540), (985, 2650),
    (2480, 1990), (550, 1610), (190, 2110), (1890, 3180), (1060, 3180), (1500, 850), (1075, 900),
)  # fmt: skip
NOTE = (
    "In the manner of Ernst Haeckel. Built by the rule of each kind and then disturbed; "
    "likenesses of the genera, and not of any specimen or any figure of his."
)


@dataclasses.dataclass(frozen=True, eq=False)
class Laid:
    """A form on its part of the plate."""

    form: Form
    patch: Patch
    look: Look
    seed: int


def laid(plate: Plate, form: Form, seed: int) -> Laid:
    """Build a form and look at it in its window."""
    (across, down), x, y = form.half, form.stand.x, form.stand.y
    across, down = across * form.stand.size, down * form.stand.size
    patch = plate.patch(x - across, y - down, x + across, y + down)
    scale = plate.sheet.scale
    corner = (patch.columns.start / scale, patch.rows.start / scale)
    look = seen(form.parts, form.stand, (patch.sheet.h, patch.sheet.w), corner, scale)
    return Laid(form, patch, look, seed)


def shaded(one: Laid) -> np.ndarray:
    """How much of the black stone each part of a form takes."""
    look, scale = one.look, one.patch.sheet.scale
    dark = ramp(look.dark, 0.10, 1.0) ** 1.15
    wide = blurred(look.near, 9 * scale) - look.near
    close = blurred(look.near, 3 * scale) - look.near
    tucked = 0.55 * np.clip(wide / 60, 0, 1) + 0.35 * np.clip(close / 12, 0, 1)
    inner = np.choose(look.tag.astype(int), (0.0, 0.15, 0.10, 0.0))
    tone = 0.80 * dark + tucked + inner + look.far * 0.36
    return (np.clip(tone, 0, 1) * look.cover).astype(np.float32)


def ground(plate: Plate, forms: list[Laid]) -> np.ndarray:
    """The black round the forms: the stone's crayon, close but not solid, and worn at the edge of the print."""
    whole, scale = plate.whole(), plate.sheet.scale
    x, y = whole.grid()
    rough = 3.5 * soft_noise(whole, 70, SEED) + 2.0 * soft_noise(whole, 14, SEED + 1)
    inside = np.minimum(np.minimum(x - LEFT, RIGHT - x), np.minimum(y - TOP, FOOT - y)) + rough
    tone = ramp(inside, 0, 5 / 1.0) * (0.93 + 0.05 * soft_noise(whole, 420, SEED + 2))
    for one in forms:
        part = tone[one.patch.rows, one.patch.columns]
        part *= 1 - one.look.cover
    grain = tint(tone.astype(np.float32), whole.sheet, kind="crayon", grain_px=1.6, seed=SEED)
    numbers = [
        Setting(
            str(n), 40 * scale, anchor=(x * scale, y * scale), align="middle", face="engraver-roman"
        )
        for n, (x, y) in enumerate(NUMBERS, 1)
    ]
    bare = lettering_density(numbers, whole.sheet, ENGRAVED, seed=SEED)
    return np.maximum(grain, 0.86 * tone) * (1 - 0.92 * bare)


def colour(one: Laid) -> None:
    """The tint stones: a grey on the side away from the light, a buff all over, and the capsules in red."""
    look, scale = one.look, one.patch.sheet.scale
    cover = misfit(look.cover, miss_px=1.8, scale=scale, seed=one.seed)
    grey = cover * (0.12 + 0.55 * look.dark + 0.25 * look.far)
    layers = [paint(cover * 0.10, "raw_sienna"), paint(grey * 0.62, GREY)]
    for tag, (name, strong) in one.form.tints.items():
        where = blurred(((look.tag == tag) * look.cover).astype(np.float32), 1.5 * scale)
        layers.append(
            paint(misfit(where, miss_px=2.2, scale=scale, seed=one.seed + tag) * strong, name)
        )
    one.patch.glaze(layers)


def drawn(one: Laid) -> None:
    """The black stone inside a form: stipple, with crayon under it where it is darkest, and an edge to each bar."""
    look, sheet, scale = one.look, one.patch.sheet, one.patch.sheet.scale
    tone = shaded(one)
    # A spine's groove is a pixel or two of dark: asked for as it is, it comes out as a string of beads.
    held = blurred(tone, 2 * scale) / np.maximum(blurred(look.cover, 2 * scale), 0.05)
    dots = tint(np.minimum(tone, held) * 0.86, sheet, kind="stipple", grain_px=2.3, seed=one.seed)
    rubbed = tint(tone**1.6 * 0.8, sheet, kind="crayon", grain_px=1.1, seed=one.seed + 1)
    jump = np.zeros_like(tone)
    for axis in (0, 1):
        for way in (1, -1):
            jump = np.maximum(jump, np.roll(look.near, way, axis) - look.near)
    edge = ramp(jump, 6, 26) * look.cover
    stone = np.maximum(np.maximum(dots * 0.90, rubbed * 0.85), edge * 0.85)
    one.patch.glaze([paint(blurred(stone, 0.45 * scale), INK)])


def lettered(forms: list[Laid]) -> list[Setting]:
    """The title, the number beside each form, and the key."""
    face = "engraver-roman"
    settings = [
        Setting(
            "RADIOLARIA.",
            62,
            anchor=(SIZE / 2, HIGH - 226),
            align="middle",
            tracking=0.2,
            face=face,
        )
    ]
    key = [f"{n}. {one.form.name}." for n, one in enumerate(forms, 1)]
    for part, y in ((key[:7], HIGH - 162), (key[7:], HIGH - 120)):
        settings.append(
            Setting(
                "   ".join(part), 31, anchor=(SIZE / 2, y), align="middle", face="engraver-italic"
            )
        )
    note = Setting(NOTE, 24, anchor=(SIZE / 2, HIGH - 66), align="middle", face=face)
    return [*settings, *paragraph(note, 2300)]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Draw the plate."""
    plate = Plate.blank(SIZE, HIGH, scale=size / SIZE, seed=SEED, style=PAPER)
    forms = [laid(plate, build(), SEED + 10 * n) for n, build in enumerate(BUILT)]
    black = ground(plate, forms)
    plate.whole().glaze([paint(black * 0.96, INK)])
    for one in forms:
        colour(one)
        drawn(one)
    write(plate, lettered(forms), ENGRAVED, seed=SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "radiolaria.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
