"""The backing wash: the faint lift of paper under a word block.

Key function: `backing_wash`, which takes the ink density of the marks that asked for the
wash, the surface they are written on, the paper and the style groups, and returns the
wash's colour and alpha, ready to composite under the ink.

It does not stroke marks, write a file or decide which marks ask for the wash.

Invariants: nothing where the ground is paler than `label_backing_wash_dark_floor`; the lift is
strongest at the letters, falls to nothing about two reaches out, and has no flat body or
rim of its own.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from pyntpot.ink.noise import F32, blur, chamfer_distance
from pyntpot.ink.sheet import Sheet, rgb
from pyntpot.ink.washing import WashOptions, wash

if TYPE_CHECKING:
    from pyntpot.letters.nib import NibSurface
    from pyntpot.letters.style import NibGroups

#: The ink density above which a pixel counts as covered by the nib.
_COVERED = 0.12

#: How far from the ink the backing wash's grain is laid, in its reaches. The feather
#: blurs the reach by a third of itself, so it is nothing well inside two and a half.
_GRAIN_REACH = 2.5

#: Under this the feather is nothing: the blur's tail would otherwise leave a lift of
#: one level in the alpha far out on the paper. It is in the units of the lift before
#: `_LIFT_GAIN`; the feather cuts at it times the gain, so the gain raises the peak
#: without carrying the tail further out.
_FEATHER_FLOOR = 0.02

#: The lift's peak over `label_backing_wash_alpha`. The squared fall-off holds less of the wash
#: at the letters than the old plateau did, so without it a name reads fainter than it
#: did under the box; this brings the peak back to the box's, with no plateau or rim.
_LIFT_GAIN = 1.57


def backing_wash(
    cover: np.ndarray,
    surface: NibSurface,
    sheet: Sheet,
    groups: NibGroups,
) -> tuple[np.ndarray, np.ndarray]:
    """A faint lift of paper under a word block, through the wash machinery.

    Not a halo: a halo is an outline offset from the glyphs and it reads as a
    sticker cut round the letters. This is one soft blob a word, granulated on
    the paper's own pits, strongest at the letters and fading to nothing a reach
    (`label_backing_wash_spread` of the type size) or so out, with no flat body and no
    rim: either reads as a pale box on dark paint. It is absent where the ground
    is already pale enough to read on, so it says "the paint was lifted before
    this was written" rather than sitting under every name on the plate.

    Args:
        cover: The ink density of the marks that asked for the wash.
        surface: What the nib writes on; its darkness gates the wash.
        sheet: The paper.
        groups: The style groups the nib reads.

    Returns:
        The wash's colour and its alpha, ready to composite under the ink.
    """
    nib, paper = groups.nib, groups.paper
    reach = max(nib.label_backing_wash_spread * nib.label_size_px * surface.scale, 2.0)
    near = chamfer_distance(cover > _COVERED)
    # Squared, so the lift is strongest at the letters and falls away from them with
    # no flat body between: a plateau round a word block is what read as a pale box.
    soft = blur(np.clip(1.0 - near / reach, 0.0, 1.0) ** 2, reach * 0.35)
    cut = _FEATHER_FLOOR * _LIFT_GAIN
    feather = np.clip((soft - cut) / (1.0 - cut), 0.0, 1.0)
    # The wash gives the lift its grain, laid over a field reaching past every pixel
    # the feather touches, so its own thresholded, pooled edge falls where the feather
    # is already nothing; the lift's edge is the feather's, fading out from the ink.
    dens = wash(
        (near < reach * _GRAIN_REACH).astype(F32),
        sheet,
        body=0.85,
        pool=0.0,
        options=WashOptions(gran=0.3, gran_gamma=paper.gran_gamma if paper.paper_fibre else 0.0),
    )
    dens = dens * feather
    floor = nib.label_backing_wash_dark_floor
    gate = np.clip((surface.dark - floor) / max(1.0 - floor, 1e-3), 0.0, 1.0)
    alpha = np.clip(dens * gate * nib.label_backing_wash_alpha * _LIFT_GAIN, 0.0, 1.0)
    return np.broadcast_to(rgb(paper.paper_hex), (*cover.shape, 3)).copy(), alpha
