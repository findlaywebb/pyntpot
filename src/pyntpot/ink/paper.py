"""The paper plate: the cream paper painted from the sheet alone.

Key name: `paper_plate`, cream rag, a worn border, a vignette, a little
foxing, and a grid when the style asks for one. `PaperStyle.paper_edge`
picks the look: `"warm"` (the default) browns a narrow, uneven edge and
flecks the sheet with small rust specks; `"classic"` is the grey vignette
and broad grey smudges the paper used to have; `"aged"` is an old sheet's, in
patches (`paper_ageing.py`). `PaperStyle.paper_pulp` shows what the sheet is
made of (`paper_pulp.py`).

It writes nothing to disk and lays no pigment; the caller composites over
it and writes it.

Invariants: the paper is an `(h, w, 3)` array in 0 to 1, the canvas's
size; it draws two fields from the sheet's own generator (`Sheet.noise`),
in that order, whichever `paper_edge`, so on one sheet it depends on what was
drawn before it; the pulp and the ageing have generators of their own. `"warm"` also reads the
sheet's `gran` field, which draws nothing. The share of the sheet the warm
specks touch is fixed (`FOX_SPECK_AREA`), whatever the grain.
"""

import numpy as np

from pyntpot.ink.noise import F32, blur
from pyntpot.ink.paper_ageing import age_edge
from pyntpot.ink.paper_kinds import paper_kind
from pyntpot.ink.paper_pulp import lay_pulp
from pyntpot.ink.sheet import Canvas, Sheet, rgb
from pyntpot.ink.style import PaperStyle

#: The warm edge's tint, near raw sienna `#b08a5a`, as 0 to 1 channels.
PAPER_EDGE_TINT = np.array([0.690, 0.541, 0.353], dtype=F32)

#: The foxing speck's tint, near rust `#9a5a32`, as 0 to 1 channels.
PAPER_FOX_TINT = np.array([0.604, 0.353, 0.196], dtype=F32)

#: How strongly a relief is lit from one side, beside noise of the same spread, and how steep a rise
#: is as bright as it gets.
_LIGHT, _STEEP = 0.26, 9.0

#: The share of a warm sheet its foxing specks touch, whatever the sheet's grain.
FOX_SPECK_AREA = 0.003


def _tinted(img: np.ndarray, strength: np.ndarray, tint: np.ndarray) -> None:
    """Darken `img` in place through `tint`: each channel times `1 - strength * (1 - tint)`."""
    img *= 1.0 - strength[..., None] * (1.0 - tint)


def _lit(sheet: Sheet) -> np.ndarray:
    """How a sheet of a kind catches a light from its upper left: about 0, over it on a rise."""
    smooth = blur(sheet.paper, max(1.1 * sheet.scale, 0.5))
    rise = np.zeros_like(smooth)
    rise[1:-1, 1:-1] = smooth[2:, 1:-1] - smooth[:-2, 1:-1] + smooth[1:-1, 2:] - smooth[1:-1, :-2]
    steep = F32(_LIGHT * min(paper_kind(sheet.kind or "").depth, 1.0))
    lit = np.tanh(rise * F32(_STEEP)) * steep
    return lit - lit.mean()


def paper_plate(
    sheet: Sheet, canvas: Canvas, style: PaperStyle, display_px: int | None = None
) -> np.ndarray:
    """Paint the paper: cream rag or a toned sheet, its edge, its pulp and foxing, a grid if asked.

    Args:
        sheet: The paper's noise fields, of the canvas's size; two more
            fields are drawn from its generator.
        canvas: The raster painted on; only its `w` and `h` are read.
        style: The paper's colour, tooth, pulp, wear, vignette, foxing and grid; `PAPERS`
            has the toned and dark ones.
        display_px: The width, in pixels, the style's `grid_spacing_px` is
            measured against; `None` is the canvas width, which gives a line
            every `grid_spacing_px` full-size pixels. Read only when the style
            asks for a grid.

    Returns:
        An `(h, w, 3)` float array in 0 to 1.

    A sheet with a `kind` is lit by the slope of its relief, pixel by pixel, so the fine texture of a
    proof is its own and not the print's made small. They differ by about a level of 255.

    It lays no pigment and writes nothing. On one sheet the result depends
    on how many fields were drawn from the sheet's generator before it.
    """
    h, w = canvas.h, canvas.w
    base = rgb(style.paper_hex)
    img = np.repeat(base[None, None, :], h, 0).repeat(w, 1).copy()
    tooth = sheet.paper - 0.5 if sheet.kind is None else _lit(sheet)
    img *= (1.0 + style.paper_tooth * tooth)[..., None]
    if style.paper_pulp > 0:
        lay_pulp(img, sheet, style.paper_pulp)
    yy = np.minimum(np.arange(h)[:, None], h - 1 - np.arange(h)[:, None])
    xx = np.minimum(np.arange(w)[None, :], w - 1 - np.arange(w)[None, :])
    edge_px = np.minimum(yy, xx).astype(F32)
    n26 = sheet.noise(26.0, 2)
    worn = np.exp(-edge_px / F32(max(w * 0.012, 8.0 * sheet.scale)))
    worn = worn * (0.55 + 0.9 * n26)
    n120 = sheet.noise(120.0, 2)
    if style.paper_edge == "warm":
        vign = np.exp(-edge_px / (F32(w * 0.08) * (0.5 + n26)))
        _tinted(img, style.paper_worn * np.clip(worn, 0, 1), PAPER_EDGE_TINT)
        _tinted(img, style.paper_vignette * vign, PAPER_EDGE_TINT)
        level = np.quantile(sheet.gran, 1.0 - FOX_SPECK_AREA)
        speck = (sheet.gran >= level) * (0.4 + 0.6 * n120)
        _tinted(img, style.paper_foxing * speck.astype(F32), PAPER_FOX_TINT)
    elif style.paper_edge == "aged":
        age_edge(img, sheet, worn=style.paper_worn, tone=style.paper_vignette)
    else:
        img *= (1.0 - style.paper_worn * np.clip(worn, 0, 1))[..., None]
        vign = np.exp(-edge_px / F32(w * 0.34))
        img *= (1.0 - style.paper_vignette * vign)[..., None]
        fox = np.clip((n120 - 0.80) * 5.0, 0, 1)
        img *= (1.0 - style.paper_foxing * fox)[..., None]
    if style.grid:
        width = canvas.w / sheet.scale if display_px is None else display_px
        step = max(style.grid_spacing_px * canvas.w / max(width, 1), 4.0 * sheet.scale)
        # A line is one full-size pixel wide; on a proof it is a fainter line of one of its own.
        broad = max(sheet.scale, 1.0)
        rows = (np.arange(h) % step < broad)[:, None]
        cols = (np.arange(w) % step < broad)[None, :]
        line = np.clip(rows * 1.0 + cols * 0.55, 0, 1).astype(F32) * min(sheet.scale, 1.0)
        img *= (1.0 - style.grid_opacity * 0.30 * line)[..., None]
    return np.clip(img, 0, 1)
