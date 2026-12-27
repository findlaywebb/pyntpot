"""Noise, blur and distance fields: the raster maths every wash and mark is built on.

Key functions: `value_noise` and `fbm`, smooth and fractal noise on the pixel grid;
`fbm_aniso`, fractal noise stretched along one axis; `blur`, three box passes standing
in for a Gaussian; `chamfer_distance`, a chamfer distance transform; `smoothstep`, a soft step;
`ranked`, a field evened out to the share of it that lies lower; `fill_holes`, the enclosed
holes of a mask filled on a coarse copy. `F32` is the float
type every field is held in.

It paints nothing and reads no style. Every random field is drawn from a generator
the caller hands in, so the same seed makes the same field.

Invariants: fields are `float32` arrays, but for `ranked`'s; `fbm` and `fbm_aniso` are normalised to 0 to 1;
none of these functions changes an array it was given.
"""

import math

import numpy as np

F32 = np.float32

#: Below this blur width the field is returned as it is: it would not move a pixel.
_BLUR_FLOOR = 0.4

#: The cells from which `blur` sums by row adds rather than `cumsum`. The row adds were
#: faster in wall time at every size measured (256 by 256 to 1800 by 1457, 2026-10-27),
#: but cost more instructions on a small field, so they start where a map plate does.
_ROW_SUM_MIN_CELLS = 2**20

#: The shortest side the row adds take: they loop in Python once per column, so a thin
#: strip of many cells stays with `cumsum`.
_ROW_SUM_MIN_SIDE = 64

#: The rank of a field the row adds take.
_PLANE = 2

#: Into how many equal shares `ranked` sorts a field.
_RANKS = 256


def value_noise(h: int, w: int, cell: float, rng: np.random.Generator) -> np.ndarray:
    """Smooth value noise on a grid of `cell` pixels.

    Source: `value-noise` in docs/explanation/references.md.
    """
    cell = max(cell, 1.0)
    gh, gw = int(h / cell) + 3, int(w / cell) + 3
    g = rng.random((gh, gw)).astype(F32)
    ys = np.arange(h, dtype=F32) / cell
    xs = np.arange(w, dtype=F32) / cell
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    fy = ys - y0
    fx = xs - x0
    fy = (fy * fy * (3 - 2 * fy))[:, None]
    fx = fx * fx * (3 - 2 * fx)
    # Interpolate across each lattice row once, then gather rows: pixel row i reads
    # lattice rows y0[i] and y0[i] + 1, so the per-pixel float operations are the
    # same ones the four-corner form does, only not repeated per pixel row.
    left = g[:, x0]
    across = left + (g[:, x0 + 1] - left) * fx
    rise = across[1:] - across[:-1]
    out = rise[y0]
    out *= fy
    out += across[y0]
    return out


def fbm(h: int, w: int, cell: float, octaves: int, rng: np.random.Generator) -> np.ndarray:
    """Fractal noise, normalised to 0 to 1.

    Source: `fbm` in docs/explanation/references.md.
    """
    out = np.zeros((h, w), F32)
    amp, total = 1.0, 0.0
    for i in range(octaves):
        octave = value_noise(h, w, cell / (2**i), rng)
        octave *= amp
        out += octave
        total += amp
        amp *= 0.5
    out /= total
    lo, hi = float(out.min()), float(out.max())
    return (out - lo) / max(hi - lo, 1e-6)


def _value_noise_at(
    u: np.ndarray, v: np.ndarray, cell: float, rng: np.random.Generator
) -> np.ndarray:
    """Smooth value noise sampled at arbitrary coordinates rather than a grid.

    `value_noise` walks the pixel grid, so it can only make an isotropic field.
    This takes the coordinates it is given, which is what lets a caller squash
    or rotate them first.

    Source: `value-noise` in docs/explanation/references.md.

    Args:
        u: Column coordinate per pixel, in the same units as `cell`.
        v: Row coordinate per pixel.
        cell: The lattice spacing.
        rng: The generator the lattice is drawn from.

    Returns:
        The field, in 0 to 1, with the shape of `u`.
    """
    cell = max(cell, 1.0)
    us, vs = u / cell, v / cell
    u0f, v0f = np.floor(us), np.floor(vs)
    umin, vmin = float(u0f.min()), float(v0f.min())
    gw = int(u0f.max() - umin) + 3
    gh = int(v0f.max() - vmin) + 3
    g = rng.random((gh, gw)).astype(F32)
    ix = (u0f - umin).astype(np.int32)
    iy = (v0f - vmin).astype(np.int32)
    fx = (us - u0f).astype(F32)
    fy = (vs - v0f).astype(F32)
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    flat = g.ravel()
    k = iy * gw + ix
    a = flat.take(k)
    b = flat.take(k + 1)
    k += gw
    c = flat.take(k)
    d = flat.take(k + 1)
    top = a + (b - a) * fx
    bot = c + (d - c) * fx
    return top + (bot - top) * fy


def fbm_aniso(
    shape: tuple[int, int],
    cell: float,
    octaves: int,
    rng: np.random.Generator,
    stretch: float,
    angle: float,
) -> np.ndarray:
    """Fractal noise stretched along one axis: a laid fibre, not concrete.

    Cold-press paper has a direction. Squashing one axis of the sampling
    coordinates by `stretch` before the lattice is read gives a field whose
    features are that many times longer than they are wide, all lying at the
    same sheet-wide angle.

    Source: `fbm` in docs/explanation/references.md.

    Args:
        shape: Rows and columns.
        cell: The coarsest lattice spacing, across the fibre.
        octaves: How many halvings to sum.
        rng: The generator the lattice is drawn from.
        stretch: How much longer than wide a fibre is.
        angle: The grain's angle in radians.

    Returns:
        The field, normalised to 0 to 1.
    """
    h, w = shape
    yy = np.arange(h, dtype=F32)[:, None]
    xx = np.arange(w, dtype=F32)[None, :]
    ca, sa = math.cos(angle), math.sin(angle)
    u = (xx * ca + yy * sa) / max(stretch, 1e-3)
    v = yy * ca - xx * sa
    out = np.zeros((h, w), F32)
    amp, total = 1.0, 0.0
    for i in range(octaves):
        out += amp * _value_noise_at(u, v, cell / (2**i), rng)
        total += amp
        amp *= 0.5
    out /= total
    lo, hi = float(out.min()), float(out.max())
    return (out - lo) / max(hi - lo, 1e-6)


def _box1(a: np.ndarray, r: int, axis: int) -> np.ndarray:
    """One box blur pass along one axis."""
    if r < 1:
        return a
    a = np.moveaxis(a, axis, -1)
    n = a.shape[-1]
    pad = np.pad(a, [(0, 0)] * (a.ndim - 1) + [(r + 1, r)], mode="edge")
    cs = np.cumsum(pad, axis=-1, dtype=F32)
    out = (cs[..., 2 * r + 1 :] - cs[..., :n]) / F32(2 * r + 1)
    return np.moveaxis(out, -1, axis)


def _box_transposed(a: np.ndarray, r: int) -> np.ndarray:
    """One box pass along axis 1 of a 2D `float32` field, returned transposed.

    Edge padding, a running sum and the difference of its ends over `2r + 1`
    samples. The running sum goes down the rows of a transposed buffer, one
    contiguous row add at a time, which is the same sequential float32 sum a
    `cumsum` along the row makes, without its strided or per-row cost.
    """
    h, w = a.shape
    cs = np.empty((w + 2 * r + 1, h), F32)
    cs[: r + 1] = a[:, :1].T
    cs[r + 1 : r + 1 + w] = a.T
    cs[r + 1 + w :] = a[:, -1:].T
    for i in range(1, cs.shape[0]):
        np.add(cs[i - 1], cs[i], out=cs[i])
    out = np.subtract(cs[2 * r + 1 :], cs[:w])
    np.divide(out, F32(2 * r + 1), out=out)
    return out


def blur(a: np.ndarray, sigma: float) -> np.ndarray:
    """Three box passes, which is a Gaussian to the eye and much cheaper.

    A 2D field of `_ROW_SUM_MIN_CELLS` cells or more, with no side under
    `_ROW_SUM_MIN_SIDE`, runs each pass as row adds down a
    transposed buffer (`_box_transposed`), six passes alternating the axes; a smaller
    one, or one of other rank, runs `cumsum` passes (`_box1`). Both make the same
    sequential float32 sums, so they give the same field bit for bit: the row adds are
    faster on a large plate, the `cumsum` passes on a small one.

    A box is a whole number of cells across, so the widths come in steps and there is a
    least one: any `sigma` over `_BLUR_FLOOR` and under about 1.58 blurs by 1.41 cells.

    Source: `box-blur` in docs/explanation/references.md.
    """
    if sigma <= _BLUR_FLOOR:
        return a.astype(F32, copy=False)
    r = max(1, round(sigma * 0.95))
    if a.ndim == _PLANE and a.size >= _ROW_SUM_MIN_CELLS and min(a.shape) >= _ROW_SUM_MIN_SIDE:
        out = a.astype(F32, copy=False)
        for _ in range(6):
            out = _box_transposed(out, r)
        return out
    out = a.astype(F32, copy=True)
    for _ in range(3):
        out = _box1(out, r, 1)
        out = _box1(out, r, 0)
    return out


def chamfer_distance(mask: np.ndarray) -> np.ndarray:
    """Chamfer distance in pixels to the nearest True cell.

    Source: `chamfer-distance` in docs/explanation/references.md.
    """
    inf = F32(1e6)
    d = np.where(mask, F32(0), inf).astype(F32)
    if not mask.any():
        return d
    h, w = d.shape
    idx = np.arange(w, dtype=F32)
    dd, one = F32(1.41421356), F32(1.0)
    for r in range(h):
        row = d[r].copy()
        if r:
            p = d[r - 1]
            np.minimum(row, p + one, out=row)
            np.minimum(row[:-1], p[1:] + dd, out=row[:-1])
            np.minimum(row[1:], p[:-1] + dd, out=row[1:])
        np.minimum(row, np.minimum.accumulate(row - idx) + idx, out=row)
        d[r] = row
    for r in range(h - 1, -1, -1):
        row = d[r].copy()
        if r < h - 1:
            p = d[r + 1]
            np.minimum(row, p + one, out=row)
            np.minimum(row[:-1], p[1:] + dd, out=row[:-1])
            np.minimum(row[1:], p[:-1] + dd, out=row[1:])
        rev = row[::-1].copy()
        np.minimum(rev, np.minimum.accumulate(rev - idx) + idx, out=rev)
        d[r] = rev[::-1]
    return d


def smoothstep(x: np.ndarray, w: float) -> np.ndarray:
    """A soft step of width `w` about zero."""
    t = np.clip(x / w + 0.5, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ranked(field: np.ndarray) -> np.ndarray:
    """The share of a field that lies lower than each of its values, in 0 to 1.

    Any field comes out evenly spread: a tenth of its pixels under 0.1, half of them under
    0.5. So a threshold on it takes the same share of any paper, however its heights are
    spread. It is the only field here in double precision.

    Args:
        field: Any array.

    Returns:
        An array of the same shape, `float64`.
    """
    shares = np.linspace(0.0, 1.0, _RANKS + 1)
    return np.interp(field, np.quantile(field, shares), shares)


def fill_holes(mask: np.ndarray, step: int = 6) -> np.ndarray:
    """Fill anything the outside cannot reach: the inside of a loop is land.

    Done on a coarse copy, because the flood is a propagation and the answer is
    a shape, not a pixel.

    Args:
        mask: The dilated track.
        step: Coarsening factor for the flood.

    Returns:
        The mask with its enclosed holes filled.
    """
    small = mask[::step, ::step]
    free = ~small
    reach = np.zeros_like(free)
    reach[0, :] |= free[0, :]
    reach[-1, :] |= free[-1, :]
    reach[:, 0] |= free[:, 0]
    reach[:, -1] |= free[:, -1]
    for i in range(4000):
        grown = reach.copy()
        grown[1:, :] |= reach[:-1, :]
        grown[:-1, :] |= reach[1:, :]
        grown[:, 1:] |= reach[:, :-1]
        grown[:, :-1] |= reach[:, 1:]
        grown &= free
        if i % 20 == 0 and np.array_equal(grown, reach):
            break
        if not grown.sum() > reach.sum():
            reach = grown
            break
        reach = grown
    holes = free & ~reach
    if not holes.any():
        return mask
    big = np.repeat(np.repeat(holes, step, 0), step, 1)[: mask.shape[0], : mask.shape[1]]
    if big.shape != mask.shape:
        pad = np.zeros_like(mask)
        pad[: big.shape[0], : big.shape[1]] = big
        big = pad
    return mask | big
