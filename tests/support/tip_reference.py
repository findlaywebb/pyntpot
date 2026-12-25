"""The plain running sums a brush tip is smoothed with, one `np.pad` and one `cumsum` a pass.

They are the reference `pyntpot.ink.tip` is tested against. `tip_band` and `smooth_path` lay
their padding and their sums into buffers they keep between passes, and sum a long stroke
down the rows of a transposed one; these make every array afresh, as the definition reads.
They are test code only and not part of the library's API. Each builds its expected value on
its own: neither calls the function it checks.
"""

import numpy as np

F32 = np.float32


def reference_tip_band(w: np.ndarray, sigma: float) -> np.ndarray:
    """Three edge-padded box passes across the tip, each from a fresh running sum.

    Args:
        w: The weights, `(samples along the stroke, samples across the tip)`.
        sigma: The smoothing, in samples across the tip.

    Returns:
        The smoothed weights, as `tip_band` documents them.
    """
    r = round(sigma * 0.95)
    if r < 1 or w.shape[1] < 3:
        return w
    r = min(r, (w.shape[1] - 1) // 2)
    out = w
    for _ in range(3):
        pad = np.pad(out, ((0, 0), (r, r)), mode="edge")
        cs = np.cumsum(pad, axis=1, dtype=F32)
        cs = np.concatenate([np.zeros((len(out), 1), F32), cs], axis=1)
        out = (cs[:, 2 * r + 1 :] - cs[:, : out.shape[1]]) / F32(2 * r + 1)
    return out.astype(F32)


def reference_smooth_path(
    x: np.ndarray, y: np.ndarray, radius: float, step: float
) -> tuple[np.ndarray, np.ndarray]:
    """Two edge-padded box passes along each coordinate, each from a fresh running sum.

    Args:
        x: Column coordinate per sample, in render pixels; overwritten.
        y: Row coordinate per sample; overwritten.
        radius: The corner radius, in render pixels.
        step: The spacing of the samples, in render pixels.

    Returns:
        `x` and `y`, smoothed in place, as `smooth_path` documents them.
    """
    r = int(min(max(round(radius / max(step, 1e-3)), 1), max(len(x) // 3, 1)))
    for _ in range(2):
        for arr in (x, y):
            pad = np.pad(arr, (r, r), mode="edge")
            cs = np.cumsum(np.concatenate([[F32(0)], pad]), dtype=F32)
            arr[:] = (cs[2 * r + 1 :] - cs[: len(arr)]) / F32(2 * r + 1)
    return x, y
