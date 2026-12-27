"""Many washes that touch, painted in one pass: a mosaic, a flower, the bands of a stone.

Key function: `wash_cells`, which paints every cell of a label raster as a wash with an edge
of its own, in one or more pigments.

Two washes side by side run into one where they touch, so shapes that share an edge have to be
painted apart. Here each pixel is measured from the nearest line between two labels, so every
cell has both its edges in one pass, however many cells there are.

It does not make the raster, and it takes none of the options that act on one wash as a whole
(a wet area, a flow rim, blooms).

Invariants: no cell depends on a cell more than 16 pixels from it; label 0 is bare paper; the
labels given are not changed.
"""

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.noise import F32, blur, chamfer_distance
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.washing import WashOptions, settle, soften

#: How far the edge moves for a unit of `WashOptions.wobble` or `dry`, in pixels: what `wash`'s own
#: threshold comes to on a straight edge.
_EDGE_PX = 0.36
#: How many full-size pixels the edge takes to come from bare to full; on a proof, one of its own at least,
#: or a dry line narrower than a pixel is missed.
_EDGE_WIDTH = 1.9
#: The rim's decay length as a share of its width, and the least it is, as `flow_edge` has them.
_RIM_DECAY, _MIN_DECAY = 0.38, 0.8
#: A table of bodies has a row a cell and, at most, a column a pigment.
_TABLE = 2


def wash_cells(
    labels: np.ndarray,
    sheet: Sheet,
    *,
    body: np.ndarray,
    pool_share: float,
    gap_px: float = 0.0,
    options: WashOptions | None = None,
) -> list[np.ndarray]:
    """Every cell of a label raster as a wash with a pooled edge of its own.

    Cells that touch each keep an edge along the line they share, as washes laid
    one after another do. Within a few pixels they soften into each other, as wet
    paint does.

    Source: `edge-darkening` in docs/explanation/references.md.

    Args:
        labels: A whole number a pixel, `(h, w)`: 0 is bare paper, and 1 to n are the cells.
        sheet: The paper's noise fields.
        body: The density of each cell's body: `(n,)` for one pigment or
            `(n, pigments)`. Row 0 is label 1's.
        pool_share: How much pigment is added at a cell's edge, as a share of
            its own body, so a pale cell has a pale edge. The wash softens once
            it is laid, which takes half of that back or more: at 1 the line two
            cells share is about half as dense again as their middles, at 0.35 a
            tenth denser, and under 0.15 it does not show.
        gap_px: The width of the line of dry paper left between two cells, in
            full-size pixels.
        options: The cells' edge, grain and evenness. `wet`, `flow` and
            `blooms` act on one wash and are refused.

    Returns:
        One density in 0 to 1 for each pigment, in the table's order.

    Raises:
        ValueError: When the labels are not whole numbers of the sheet's shape,
            none of them negative; when `body` has too few rows or more than two
            dimensions; when a number is not finite or is under 0; or when
            `options` sets `wet`, `flow` or `blooms`.
    """
    o = options or WashOptions()
    if o.wet is not None or o.flow is not None or o.blooms is not None:
        raise ValueError("wash_cells takes no wet, flow or blooms: each acts on one wash")
    table = _table(labels, body, (sheet.h, sheet.w))
    checked("pool_share", pool_share)
    k = sheet.scale
    # In full-size pixels from here on, so that every length below is as it is written.
    d = chamfer_distance(_borders(labels)) * F32(1 / k) - F32(checked("gap_px", gap_px) / 2)
    shift = _EDGE_PX * (o.wobble * (sheet.coarse - 0.5) + o.dry * (sheet.fine - 0.5))
    edge = max(_EDGE_WIDTH, 1 / k)
    alpha = np.clip((d + 0.5 / k + shift) / edge + 0.5, 0.0, 1.0) * (labels > 0)
    decay = max(o.rim_px * _RIM_DECAY, _MIN_DECAY)
    rim = np.exp(-np.maximum(d, 0.0) / F32(decay)) * (0.6 + 0.8 * sheet.coarse)
    lift = (alpha * (1.0 + rim * pool_share)).astype(F32)
    out = []
    for column in table.T:
        dens = blur(column[labels] * lift, 1.0 * k)
        settle(dens, sheet, o)
        dens = soften(dens, sheet)
        # The softening runs into the gap, which is dry paper.
        out.append((dens * alpha).astype(F32) if gap_px > 0 else dens)
    return out


def _table(labels: np.ndarray, body: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """The bodies with bare paper's row before them, once they and the labels make sense."""
    if not np.issubdtype(labels.dtype, np.integer):
        raise ValueError(f"labels holds {labels.dtype}, and a label is a whole number")
    checked("labels", labels, shape)
    rows = checked("body", np.atleast_1d(body))
    if rows.ndim > _TABLE:
        raise ValueError(
            f"body has {rows.ndim} dimensions; it is one row a cell, one column a pigment"
        )
    if int(labels.max()) > len(rows):
        raise ValueError(f"labels goes up to {int(labels.max())}, and body has {len(rows)} rows")
    rows = rows.reshape(len(rows), rows.shape[1] if rows.ndim == _TABLE else 1)
    return np.concatenate([np.zeros((1, rows.shape[1]), F32), rows])


def _borders(labels: np.ndarray) -> np.ndarray:
    """The pixels beside one of another label, left, right, above or below."""
    line = np.zeros(labels.shape, bool)
    down, across = labels[1:] != labels[:-1], labels[:, 1:] != labels[:, :-1]
    line[1:] |= down
    line[:-1] |= down
    line[:, 1:] |= across
    line[:, :-1] |= across
    return line
