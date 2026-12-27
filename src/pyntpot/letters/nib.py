"""The nib: it runs the hand's marks through the ink engine onto one RGBA plate.

Key types: `NibSurface`, what the nib writes on (the render canvas, the
display-to-render `scale`, the darkness under the plate and the paper's
granulation cell); `nib_rgba`, which strokes marks onto it and returns the plate as
arrays; `nib_plate`, which writes those arrays as a file; `nib_brushes`, the brush per role
and type size; `mark_width_px`, the width a mark of one role and type size is drawn at, in
display pixels.

The plate is composited normally rather than multiplied, which is the whole
reason it is its own plate: the backing wash is the paper's own colour and
multiply can only darken. Everything on it is stroked through the same ink
engine as the roads and the rivers and gated on the same paper, so the
lettering is made of the painted ink and not printed over it. A broad nib held at
a fixed angle draws its full width across itself and almost nothing along
itself, so a glyph's width follows the angle between the stroke and the nib
(`letters.pen_profile`).

`nib_rgba` builds its own `Sheet` from the paper group and the surface, in one
place. It does not decide what is written, where, or in which ink a class of
feature takes (the marks arrive with their ink), and it builds no dark grid:
the caller hands the grid as an array.

Invariants: the same marks, surface and groups write the same pixels; each mark's
bristles are drawn from a generator keyed by the label seed and the mark's own points
(`ink.pad.InkPad.lay`), so a mark that changes moves no other mark; a mark of fewer than
two points is skipped; with nothing to draw `nib_rgba` returns `None` and no file is
written.
"""

import math
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from pyntpot.ink.brush import Brush, brush_from_id
from pyntpot.ink.brush_style import BrushStyle
from pyntpot.ink.io import save_rgba
from pyntpot.ink.noise import F32
from pyntpot.ink.pad import InkPad
from pyntpot.ink.sheet import Canvas, Sheet, rgb
from pyntpot.ink.style import PaperStyle
from pyntpot.letters.backing_wash import backing_wash
from pyntpot.letters.pen_profile import pen_profile
from pyntpot.letters.setting import Mark
from pyntpot.letters.style import FaceStyle, NibGroups, NibStyle

#: How wide a mark of each role is drawn, as a multiple of the type size it
#: belongs to. The lettering sets the weight; every other mark is a shade
#: lighter than it, so the line recedes behind the name.
MARK_WEIGHT = {
    "glyph": 1.0,
    "leader": 0.72,
    "span": 0.9,
    "tick": 0.9,
    "underline": 0.66,
    "pin": 1.5,
}

#: A colour a mark may name directly, as opposed to one of the four ink tokens.
_HEX = re.compile(r"#[0-9a-fA-F]{6}")

#: The fewest points a stroke can be run along: it needs two ends.
_STROKE_ENDS = 2


@dataclass(frozen=True, eq=False)
class NibSurface:
    """What the nib writes on.

    Attributes:
        canvas: The render grid; only its `w` and `h` are read.
        scale: The display-to-render factor every mark is multiplied by.
        dark: How dark the ground is under each pixel, an `h` by `w` float
            array in [0, 1].
        gran_px: The paper granulation's cell size, in render pixels.
    """

    canvas: Canvas
    scale: float
    dark: np.ndarray
    gran_px: float


#: The widest nib, in render pixels, that a stamp's own ink makes solid. A map's are a few pixels.
_FULL_NIB_PX = 40.0


def mark_width_px(nib: NibStyle, role: str, size: float, *, outline: bool = False) -> float:
    """How wide a mark of one role is drawn at one type size, in display pixels.

    A glyph takes the lettering pen and every other role the leader pen, each
    scaled from the style's type size to the mark's and weighted by its role's
    `MARK_WEIGHT`. A caller sizing furniture from the pens that draw it (the
    gap a leader passes through in its pin's ring) reads the widths here.

    Args:
        nib: The nib style, for the pens and the type size they are set at.
        role: The mark's role; one `MARK_WEIGHT` does not name weighs 1.
        size: The type size the mark belongs to, in display pixels.
        outline: True when the glyph pen is narrowed for an outline trace; it
            changes only a glyph's width.

    Returns:
        The pen's width in display pixels.
    """
    pen = role == "glyph"
    wid = nib.label_pen_width_px if pen else nib.label_leader_width_px
    if pen and outline:
        wid *= nib.label_outline_width_frac
    wid = wid * max(size, 1.0) / max(nib.label_size_px, 1e-6)
    return wid * MARK_WEIGHT.get(role, 1.0)


def nib_brushes(
    nib: NibStyle, face: FaceStyle, brush: BrushStyle, scale: float
) -> Callable[[str, float], Brush]:
    """A brush per role and type size, made once and kept.

    A nib rather than a brush, and with the route's own set-down turned right
    down: `MAJ6-e` lays a blot at the start of every stroke, which is character
    on a lane and a blob on the crossbar of a `t`. A nib over 40 render pixels wide
    lays more ink in proportion, so a title's strokes are as dark as a name's.

    Args:
        nib: The nib style, for the brushes and their widths.
        face: The face style; when its `label_trace` is `outline` the glyph
            nib is narrowed by `label_outline_width_frac`.
        brush: The brush style the sheet cells are read with.
        scale: Render pixels per display pixel.

    Returns:
        `brush(role, size)`, the brush for one mark.
    """
    made: dict[tuple[str, int], Brush] = {}

    def make(role: str, size: float) -> Brush:
        """The brush for one role at one type size."""
        key = (role, round(size * 4))
        got = made.get(key)
        if got is not None:
            return got
        pen = role == "glyph"
        made[key], _hex = brush_from_id(
            nib.label_brush if pen else nib.label_leader_brush,
            mark_width_px(nib, role, size, outline=face.label_trace == "outline"),
            scale=scale,
            style=brush,
            override="label",
        )
        b = made[key]
        # A stamp's ink is shared over the nib's width, so a very wide nib is given more.
        b.darkness *= max(b.width / _FULL_NIB_PX, 1.0)
        b.pool *= 0.22
        b.load *= 0.55
        b.wobble *= 0.30
        b.jitter *= 0.55
        b.lift = min(b.lift, b.width * 1.6)
        b.smooth = max(b.smooth, b.width * 0.5)
        return b

    return make


def _sheet(surface: NibSurface, paper: PaperStyle) -> Sheet:
    """The paper the nib's ink is gated on, at the surface's own size."""
    rw, rh = surface.canvas.w, surface.canvas.h
    return Sheet(
        w=rw,
        h=rh,
        gran_px=surface.gran_px,
        seed=paper.sheet_seed,
        fibre=paper.paper_fibre_mix if paper.paper_fibre else 0.0,
        fibre_stretch=paper.paper_fibre_stretch,
        fibre_angle=paper.paper_fibre_angle,
        fibre_cell=max(paper.paper_fibre_cell_px * rw / 1800.0, 1.6),
    )


Item = tuple[Brush, np.ndarray, np.ndarray | None, bool]


def _items(marks: Sequence[Mark], groups: NibGroups, scale: float) -> dict[str, list[Item]]:
    """The marks as render-pixel strokes with their brush and profile, grouped by ink."""
    nib = groups.nib
    brush = nib_brushes(nib, groups.face, groups.brush, scale)
    angle = math.radians(nib.label_pen_angle_deg)
    inks = {"label", "route", "water", "in_water"}
    found: dict[str, list[Item]] = {}
    for mark in marks:
        pts = np.asarray(mark.pts, np.float64) * scale
        if len(pts) < _STROKE_ENDS:
            continue
        pen = brush(mark.role, mark.size)
        turn = mark.line_angle if nib.label_pen_follows_line else 0.0
        prof = (
            pen_profile(pts, angle + mark.pen + turn, nib.label_pen_thin, pen.width)
            if mark.role == "glyph"
            else None
        )
        # Four of the inks are the style's own and are named; a span carries a
        # fifth, resolved from its intent, and it arrives as the colour itself.
        # Anything else falls back to the label ink rather than writing a name
        # in a colour nobody chose.
        key = str(mark.ink)
        if key not in inks:
            key = key if _HEX.fullmatch(key) else "label"
        found.setdefault(key, []).append((pen, pts, prof, bool(mark.backing_wash)))
    return found


def _ink_colour(key: str, nib: NibStyle) -> str:
    """The colour an ink token names, or the colour itself."""
    named = {
        "label": nib.label_ink,
        "route": nib.label_route_ink,
        "water": nib.label_water_ink,
        "in_water": nib.label_in_water_ink,
    }
    return named.get(key, key)


def nib_rgba(
    marks: Sequence[Mark], surface: NibSurface, groups: NibGroups
) -> tuple[np.ndarray, np.ndarray] | None:
    """Stroke the marks onto one plate and return it as arrays.

    Source: `nib` in docs/explanation/references.md.

    `nib_plate` writes these arrays as a file. With `plate_lossless` on (the default) the
    file holds exactly these arrays at 8 bits, in alpha everywhere and in colour wherever
    alpha is above 0. With it off the colour is written lossy, so the file's colour
    may differ from these arrays.

    Args:
        marks: What to draw. Each carries `pts` in display pixels, a `role`
            naming its weight, an `ink` naming its colour, the type `size` it
            belongs to, the `pen` angle it was written with and the `line_angle` it
            was written along.
        surface: What the nib writes on.
        groups: The style groups the nib reads.

    Returns:
        `(rgb, alpha)`, the colour `(h, w, 3)` and the coverage `(h, w)`, both float (float32
        for a float32 darkness) and in 0 to 1 at the surface's size, or None when there was nothing to draw.
    """
    if not marks:
        return None
    rw, rh = surface.canvas.w, surface.canvas.h
    sheet = _sheet(surface, groups.paper)
    found = _items(marks, groups, surface.scale)
    if not found:
        return None

    nib, pad_style = groups.nib, groups.brush
    seed = groups.hand.label_seed
    layers: list[tuple[np.ndarray, np.ndarray]] = []
    cover = np.zeros((rh, rw), F32)
    dark = surface.dark
    # A name is written a shade darker where the paper is bare and a shade
    # lighter over a wood, which is the difference between printed on and
    # written on.
    tint = (1.0 + 0.20 * (dark - 0.35))[..., None]
    for ink, items in found.items():
        base = items[0][0]
        pad = InkPad((rh, rw), base, pad_style)
        # Only the marks that asked for one are under the backing wash. A name
        # written on its own water is not: the wash exists to make a name
        # readable on ground it was not meant to be on. They are laid first, so
        # the pad is read for the wash before the rest go down on it, and no mark
        # is stroked twice.
        washed = [item for item in items if item[3]]
        bare = [item for item in items if not item[3]]
        dens = None
        for part in (washed, bare):
            if not part:
                continue
            pad.lay(
                [(b, line) for b, line, _p, _w in part],
                seed,
                profiles=[prof for _b, _l, prof, _w in part],
            )
            if part is washed:
                dens = pad.read(base, sheet)
                cover = np.maximum(cover, dens)
        if bare or dens is None:
            dens = pad.read(base, sheet)
        layers.append((rgb(_ink_colour(ink, nib)), np.clip(dens, 0.0, 1.0)))

    kind = np.result_type(F32, tint)
    out_rgb = np.zeros((rh, rw, 3), kind)
    out_a = np.zeros((rh, rw), kind)
    if nib.label_backing_wash:
        wash_rgb, wash_a = backing_wash(cover, surface, sheet, groups)
        at = wash_a > 0.0
        _over(out_rgb, out_a, at, wash_rgb[at], wash_a[at])
    for colour, src_a in layers:
        at = (src_a > 0.0) | (out_a > 0.0)
        _over(out_rgb, out_a, at, np.clip(colour * tint[at], 0.0, 1.0), src_a[at])
    return out_rgb, out_a


def _over(
    out_rgb: np.ndarray, out_a: np.ndarray, at: np.ndarray, src_rgb: np.ndarray, src_a: np.ndarray
) -> None:
    """Composite one layer over the plate, in place, at the pixels that hold any ink.

    A plate is mostly bare, and a pixel with nothing on it and nothing arriving stays at 0,
    so only the others are worked out.

    Args:
        out_rgb: The plate's colour so far, `(h, w, 3)`.
        out_a: The plate's coverage so far, `(h, w)`.
        at: Where the plate or the layer has any coverage, `(h, w)`.
        src_rgb: The layer's colour at those pixels, `(n, 3)`.
        src_a: The layer's coverage at those pixels, `(n,)`, in 0 to 1.
    """
    a, under = src_a[:, None], out_a[at]
    keep = under[:, None] * (1.0 - a)
    total = np.maximum(a + keep, 1e-6)
    out_rgb[at] = (src_rgb * a + out_rgb[at] * keep) / total
    out_a[at] = np.clip(src_a + under * (1.0 - src_a), 0.0, 1.0)


def nib_plate(
    marks: Sequence[Mark], surface: NibSurface, groups: NibGroups, path: Path
) -> Path | None:
    """Write the marks as one RGBA plate.

    Source: `nib` in docs/explanation/references.md.

    The plate is `nib_rgba`'s arrays written to a file; a caller that wants the arrays,
    not the file, calls that.

    Args:
        marks: What to draw. Each carries `pts` in display pixels, a `role`
            naming its weight, an `ink` naming its colour, the type `size` it
            belongs to, the `pen` angle it was written with and the `line_angle` it
            was written along.
        surface: What the nib writes on.
        groups: The style groups the nib reads.
        path: Where to write.

    Returns:
        The file written, or None when there was nothing to draw.
    """
    drawn = nib_rgba(marks, surface, groups)
    if drawn is None:
        return None
    paper = groups.paper
    save_rgba(*drawn, path, paper.paper_quality, lossless=paper.plate_lossless)
    return path
