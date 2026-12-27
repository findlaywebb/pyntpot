"""Twelve shells, each drawn from four numbers, as a hand-coloured engraving.

D. M. Raup showed in 1966 that a coiled shell is one curve turned about an axis, and that four numbers say how: how much it
grows in a turn, how far it stands off, how fast it slides down and what shape it is. Here each shell is that surface in
three dimensions. The light falls on it and its own lines of growth are what the graver cuts, thicker
where it is darker, with stipple between; then it is tinted by hand. Beside each is the axis with the curve
at every half turn. The numbers are fitted by eye to twelve real kinds; no specimen was measured.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/shells_by_number.py out/`; it writes `out/shells-by-number.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from nature_kit import Patch, Plate, mixed, paint, soft_noise, write
from painting_kit import paint_from_command
from shell_kit import Coil, Shell, View
from shell_table import KINDS, Kind

from pyntpot.ink import (
    Colour,
    PaperStyle,
    Pen,
    WashOptions,
    blurred,
    dashes,
    ink_lines,
    misfit,
    ramp,
    save_image,
    tint,
    wash,
)
from pyntpot.letters import ENGRAVED, Setting, paragraph

#: The picture's width and height in pixels.
SIZE, HIGH = 3400, 2640
SEED = 1966
INK, SHADOW = "#2b211a", "#5a5552"
TITLE = "SHELLS, BY FOUR NUMBERS."
NOTE = (
    "Each is one curve turned about an axis, after D. M. Raup, 1966. W is how much it grows in a turn, "
    "D how far it stands from the axis, T how fast it slides along it, S how long it is for its breadth. "
    "The forms are modelled and not measured, and are not to one scale."
)
WASH = WashOptions(wobble=1.4, dry=0.8, rim_px=4.0, gran=0.20, uneven=0.25, tooth=0.36)
PAPER = PaperStyle(
    paper_hex=Colour("#f1ead9"),
    paper_tooth=0.06,
    paper_pulp=0.10,
    paper_edge="aged",
    paper_worn=0.16,
    paper_vignette=0.22,
)
GRAVER = dataclasses.replace(Pen.pointed(1.75), dip_px=0.0, skip=0.12, lift_px=14.0, lift_to=0.12)
#: The darkness at which each engraved line in turn begins to be cut, so that they thin out into the light.
BEGINS = (0.20, 0.44, 0.28, 0.54, 0.24, 0.48, 0.34, 0.58)
#: The fewest points a cut is made of, and how many a line of growth is laid out in.
FEWEST, POINTS = 4, 300
#: The most half turns a diagram shows, the least a curve in it may be across, and how large the largest is.
HALF_TURNS, SMALLEST, LARGEST = 10, 1.2, 74.0
#: From here up a number is written whole.
WHOLE = 1000


@dataclasses.dataclass(frozen=True, eq=False)
class Sitter:
    """A shell on its part of the plate: the window, and what shows in it."""

    kind: Kind
    shell: Shell
    patch: Patch
    view: View
    seed: int

    @property
    def scale(self) -> float:
        """The scale the plate is painted at."""
        return self.patch.sheet.scale

    @property
    def size(self) -> float:
        """The shell's longer side, in full-size pixels."""
        return self.kind.pose.size


def corner_of(patch: Patch) -> tuple[float, float]:
    """The full-size pixel at the top left of a window."""
    left, top = patch.columns.start / patch.sheet.scale, patch.rows.start / patch.sheet.scale
    return float(left), float(top)


def sat(plate: Plate, kind: Kind, seed: int) -> Sitter:
    """Set a shell on the plate and look at it."""
    shell = Shell(kind.coil, kind.pose)
    x, y, room = kind.pose.x, kind.pose.y, 0.16 * kind.pose.size + 20
    across, down = shell.wide / 2, shell.high / 2
    patch = plate.patch(x - across - 30, y - down - 30, x + across + room, y + down + room)
    view = shell.seen((patch.sheet.h, patch.sheet.w), corner_of(patch), plate.sheet.scale)
    return Sitter(kind, shell, patch, view, seed)


def shaded(one: Sitter) -> np.ndarray:
    """How dark each part of a shell is: turned from the light, tucked under the whorl above, or deep in the mouth."""
    view = one.view
    under = blurred(view.near, max(one.size * 0.018 * one.scale, 1)) - view.near
    tucked = np.clip(under / (one.size * 0.055), 0, 1) ** 0.8
    deep = view.inside * (0.16 + 0.55 * np.clip(-view.turn / 0.9, 0, 1))
    tone = np.clip(ramp(view.dark, 0.10, 1.02) * 0.92 + 0.62 * tucked + deep, 0, 1)
    return (tone * view.cover).astype(np.float32)


def cast(one: Sitter) -> None:
    """The shadow it throws on the paper, stippled: on the side away from the light only, and soon gone."""
    cover, scale = one.view.cover, one.scale
    steps = [max(round(one.size * share * scale), 1) for share in (0.012, 0.024, 0.036, 0.050)]
    tone = np.zeros_like(cover)
    for by, dark in zip(steps, (0.52, 0.40, 0.27, 0.14), strict=True):
        moved = np.pad(cover, ((by, 0), (by, 0)))[: cover.shape[0], : cover.shape[1]]
        tone = np.maximum(tone, blurred(moved, max(by * 0.30, 1)) * dark)
    uneven = 1 + 0.25 * soft_noise(one.patch, 60, one.seed)
    tone = (np.clip(tone * uneven - 0.035, 0, 0.8) * (1 - cover)).astype(np.float32)
    dots = tint(tone, one.patch.sheet, kind="stipple", grain_px=2.7, seed=one.seed)
    one.patch.glaze([paint(dots * 0.72, SHADOW), paint(blurred(tone, 3 * scale) * 0.14, "indigo")])


def colour(one: Sitter) -> None:
    """The colourist's washes: the ground, its patterns while it is damp, and the inside of the mouth."""
    view, patch, sheet, scale = one.view, one.patch, one.patch.sheet, one.scale
    soft = soft_noise(patch, one.size * 0.10, one.seed)
    outside = blurred(view.cover * (1 - view.inside), 1)
    laid = misfit(outside, miss_px=3.2, scale=scale, seed=one.seed)
    body = np.clip(0.80 + 0.24 * soft + 0.22 * view.dark, 0.3, 1.2).astype(np.float32)
    patch.glaze(mixed(wash(laid, sheet, body=body, pool=0.22, options=WASH), one.kind.ground))
    for n, (pattern, mix) in enumerate(one.kind.marks):
        where = blurred((pattern(view, soft) * outside).astype(np.float32), max(scale, 1))
        where = misfit(where, miss_px=1.4, scale=scale, seed=one.seed + n + 1)
        worn = np.clip(0.72 + 0.35 * soft_noise(patch, 26, one.seed + n), 0.2, 1)
        laid = wash(where, sheet, body=worn.astype(np.float32), pool=0.25, options=WASH)
        patch.glaze(mixed(laid, mix))
    mouth = misfit(blurred(view.inside, 1), miss_px=2.0, scale=scale, seed=one.seed + 9)
    patch.glaze(mixed(wash(mouth, sheet, body=0.8, pool=0.2, options=WASH), one.kind.mouth))


def growth(one: Sitter) -> list[tuple[np.ndarray, np.ndarray]]:
    """The shell's lines of growth, closing up with the whorls, every other one left out where they would clog."""
    rng = np.random.default_rng(one.seed)
    coil, every = one.kind.coil, one.kind.every
    around = np.linspace(0, 2 * np.pi, POINTS)
    lines = []
    for n in range(int(coil.turns * 2 * np.pi / every)):
        turn = min(-(n + rng.normal(0, 0.10)) * every, 0.0)
        grown = coil.w ** (turn / (2 * np.pi))
        apart = grown * one.shell.scale * every * max(1.0, np.log(coil.w) / (2 * np.pi))
        if apart > 1 + n % 2 * 2 and grown * one.shell.scale > 1:
            lines.append((turn - 0.02 * np.sin(around * 2), around))
    return lines


def cuts(one: Sitter, tone: np.ndarray) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """The engraver's lines, and how wide each is along its length: lines of growth where they are in shade."""
    rng = np.random.default_rng(one.seed + 1)
    seen = dataclasses.replace(one.view, dark=tone)
    lines, widths = [], []
    for points, dark in one.shell.drawn_on(growth(one), seen, corner_of(one.patch), one.scale):
        begins = BEGINS[len(lines) % len(BEGINS)] + rng.normal(0, 0.05)
        kept = dark > begins
        for run in np.split(np.arange(len(dark)), np.flatnonzero(np.diff(kept.astype(int))) + 1):
            if kept[run[0]] and len(run) >= FEWEST:
                lines.append(one.patch.inside(points[run]))
                widths.append(0.35 + 1.1 * np.clip(dark[run] - begins, 0, 1))
    return lines, widths


def outline(one: Sitter) -> np.ndarray:
    """The edge of the shell and of each whorl over the next, heavier where it is in shade and lost where it is not."""
    view, scale = one.view, one.scale
    jump = np.zeros_like(view.cover)
    for axis in (0, 1):
        step = np.abs(np.diff(view.near, axis=axis, append=np.take(view.near, [-1], axis)))
        lip = np.abs(np.diff(view.inside, axis=axis, append=np.take(view.inside, [-1], axis)))
        rim = np.abs(np.diff(view.cover, axis=axis, append=0))
        jump = np.maximum(jump, (step > one.size * 0.030) | (lip > 0) | (rim > 0))
    held = np.maximum(blurred(view.cover, 3 * scale), 0.05)
    shade = blurred(view.dark * view.cover, 3 * scale) / held
    width = np.clip(0.55 + 0.9 * shade + 0.35 * soft_noise(one.patch, 60, one.seed), 0.48, 1.6)
    line = ramp(blurred(jump, max(1.3 * scale, 1)) * width, 0.10, 0.34)
    return line * np.clip(0.62 + 0.5 * shade, 0, 1)


def engrave(one: Sitter) -> None:
    """The plate itself: stipple, the lines of growth, and the outline."""
    tone, sheet = shaded(one), one.patch.sheet
    # A dark pixel or two at the lit rim would still call for a dot there, so the stipple is asked for by what lies round it.
    held = np.maximum(blurred(one.view.cover, 2.2 * one.scale), 0.05)
    asked = np.clip(np.minimum(tone, blurred(tone, 2.2 * one.scale) / held) * 0.80 - 0.03, 0, 1)
    dots = tint(asked, sheet, kind="stipple", grain_px=2.6, seed=one.seed)
    lines, widths = cuts(one, tone)
    drawn = ink_lines(lines, GRAVER, sheet, seed=one.seed, widths=widths)
    printed = np.maximum(np.maximum(dots * 0.78, drawn * 0.88), outline(one) * 0.92)
    one.patch.glaze([paint(tone * 0.12, "indigo"), paint(printed, INK)])


def diagram(plate: Plate, coil: Coil, at: tuple[float, float], seed: int) -> None:
    """The axis, and the curve where it stands at each half turn: the shell sawn through."""
    x, y = at
    steps = np.arange(min(int(coil.turns * 2) + 1, HALF_TURNS))
    half = (1 - coil.d) / (1 + coil.d)
    unit = LARGEST / max(1 + half, (coil.t + half * coil.s) / 1.5)
    y -= coil.t * unit / 2
    a = np.linspace(0, 2 * np.pi, 40)
    rings = []
    for step in steps:
        grown = unit * coil.w ** (-step / 2)
        if grown * half > SMALLEST:
            across = grown * ((-1) ** step + half * np.cos(a))
            rings.append(
                np.stack([x + across, y + grown * (coil.t + half * coil.s * np.sin(a))], 1)
            )
    points = np.concatenate(rings)
    top, foot = min(points[:, 1].min(), y) - 24, points[:, 1].max() + 24
    patch = plate.patch(x - 100, top - 10, x + 150, foot + 10)
    fine = dataclasses.replace(Pen.ruling(1.5), dip_px=0)
    axis = [np.array([[x + 0.8, top], [x - 0.6, foot]])]
    axis = dashes(axis, pattern_px=(13.0, 5.0, 2.5, 5.0), vary=0.15, seed=seed)
    rest = patch.inked([*rings[1:], *axis], fine, seed=seed) * 0.8
    mouth = patch.inked(rings[:1], dataclasses.replace(fine, width_px=2.4), seed=seed)
    tone = patch.filled(rings[:1]) * 0.24
    ruled = tint(tone, patch.sheet, kind="ruled", grain_px=5.0, angle=-0.8, seed=seed)
    patch.glaze([paint(np.maximum(np.maximum(rest, mouth * 0.9), ruled * 0.7), INK)])


def said(number: float) -> str:
    """A number as the plate says it."""
    if number >= WHOLE:
        return f"{number:,.0f}".replace(",", " ")
    return f"{number:.2f}".rstrip("0").rstrip(".").replace("-", "\u2212")


def words(kind: Kind) -> list[Setting]:
    """A shell's name, and its four numbers under it."""
    x, y = kind.pose.x + kind.name_at[0], kind.pose.y + kind.name_at[1]
    coil = kind.coil
    numbers = f"W {said(coil.w)}   D {said(coil.d)}   T {said(coil.t)}   S {said(coil.s)}"
    return [
        Setting(kind.name, 33, anchor=(x, y), align="middle", face="engraver-italic"),
        Setting(numbers, 22, anchor=(x, y + 34), align="middle", face="engraver-roman"),
    ]


def heading() -> list[Setting]:
    """The plate's title and what it says of itself."""
    middle = (1180, HIGH - 190)
    title = Setting(TITLE, 58, anchor=middle, align="middle", tracking=0.12, face="engraver-roman")
    note = Setting(NOTE, 27, anchor=(1180, HIGH - 130), align="middle", face="engraver-italic")
    return [title, *paragraph(note, 1660, leading=1.35)]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Engrave and colour the plate."""
    plate = Plate.blank(SIZE, HIGH, scale=size / SIZE, seed=SEED, style=PAPER)
    settings = heading()
    for n, kind in enumerate(KINDS):
        one = sat(plate, kind, SEED + 20 * n)
        cast(one)
        colour(one)
        engrave(one)
        at = (kind.pose.x + kind.drawing[0], kind.pose.y + kind.drawing[1])
        diagram(plate, kind.coil, at, one.seed)
        settings += words(kind)
    write(plate, settings, ENGRAVED, seed=SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "shells-by-number.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
