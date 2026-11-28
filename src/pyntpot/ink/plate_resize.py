"""The 8-bit plate and its resizes: one place for the conversions a plate goes through.

Key functions: `rgba_image`, the 8-bit RGBA image a plate is stored as; `shrunk_rgba`, that
plate resampled to a size with Lanczos through premultiplied `RGBa` and returned as
straight RGBA (the size may equal the plate's own); `grown_bilinear`, a float field
brought up to a larger size.

It does not write a file (that is `io.save_rgba`), compose a plate, or decide the size.

Invariants: each channel is rounded to nearest, never truncated, and the 8-bit step is kept
on purpose, so a plate shrunk in memory reads what the same plate written lossless and
reopened would; a transparent pixel's colour never reaches a shrunk pixel.
"""

import numpy as np
from PIL import Image


def rgba_image(rgb: np.ndarray, alpha: np.ndarray) -> Image.Image:
    """The 8-bit RGBA image a plate is stored as.

    Args:
        rgb: The colour, `(h, w, 3)` in 0 to 1.
        alpha: The coverage, `(h, w)` in 0 to 1.

    Returns:
        An RGBA image, each channel rounded to nearest and clipped to 0 to 255.
    """
    h, w = alpha.shape
    out = np.empty((h, w, 4), np.uint8)
    out[..., :3] = np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def shrunk_rgba(rgb: np.ndarray, alpha: np.ndarray, size: tuple[int, int]) -> Image.Image:
    """A plate resampled to `size` with Lanczos through premultiplied `RGBa`, returned as RGBA.

    The premultiply is explicit, and so is the conversion back. `size` may equal the plate's
    own: a caller may shrink to the plate's own size (a plate factor of 1), where Pillow
    would skip its premultiply, so relying on it would move those pixels. At any changed size this is exactly the operation Pillow runs inside an RGBA
    resize. A transparent pixel's colour never reaches the result. The 8-bit step is kept on
    purpose: it is what a plate written lossless and reopened carries.

    Args:
        rgb: The colour, `(h, w, 3)` in 0 to 1.
        alpha: The coverage, `(h, w)` in 0 to 1.
        size: The result's `(width, height)`.

    Returns:
        An RGBA image of `size`.
    """
    return (
        rgba_image(rgb, alpha)
        .convert("RGBa")
        .resize(size, Image.Resampling.LANCZOS)
        .convert("RGBA")
    )


def grown_bilinear(values: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """A float field brought to `size` bilinearly, as float32.

    Args:
        values: The field, `(h, w)`.
        size: The result's `(width, height)`.

    Returns:
        A float32 array of shape `(height, width)`.
    """
    img = Image.fromarray(values.astype(np.float32), "F")
    return np.asarray(img.resize(size, Image.Resampling.BILINEAR), np.float32)
