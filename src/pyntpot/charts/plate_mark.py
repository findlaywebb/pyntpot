"""The mark a copper plate leaves: a dent in the paper round the picture, and a film of ink inside it.

Key function: `marked`, a sheet of paper as the press leaves it.

It is for the bare paper, before anything is painted on it. It knows nothing of what is printed.
"""

import numpy as np

from pyntpot.charts.unevenness import Window, slow_noise
from pyntpot.ink import Sheet, ramp

#: How far the plate's edge is inside the paper's, as a share of the picture's shorter side.
_INSET = 0.040
#: How round the corners of a plate were filed, in full-size pixels.
_CORNER_PX = 16.0


def marked(paper: np.ndarray, sheet: Sheet, *, seed: int) -> np.ndarray:
    """The paper with the dent of the copper round it, and the tone of a wiped plate within.

    Args:
        paper: The paper, `(h, w, 3)`.
        sheet: The sheet it is.
        seed: Which plate, among all that could have been wiped.
    """
    window = Window(0, 0, sheet.h, sheet.w, sheet.scale)
    down, across = window.places()
    h, w = sheet.h / sheet.scale, sheet.w / sheet.scale
    inset = _INSET * min(h, w)
    off_x = np.abs(across - w / 2)[None] - (w / 2 - inset) + _CORNER_PX
    off_y = np.abs(down - h / 2)[:, None] - (h / 2 - inset) + _CORNER_PX
    away = np.hypot(np.maximum(off_x, 0), np.maximum(off_y, 0))
    away = away + np.minimum(np.maximum(off_x, off_y), 0) - _CORNER_PX
    away += 1.7 * (slow_noise(window, (700, 700), seed, "bevel") - 0.5)
    # The light is from the upper left, so the far sides of the dent catch it.
    lit = np.where((across / w)[None] + (down / h)[:, None] > 1, 1.0, -1.0).astype(np.float32)
    step = 0.055 * lit * np.exp(-(((away - 1.5) / 3.2) ** 2))
    dent = 0.5 + slow_noise(window, (40, 40), seed, "dent")
    step -= 0.075 * np.exp(-(((away + 2.0) / 1.7) ** 2)) * dent
    step += 0.012 * np.exp(-np.abs(away) / 26)
    wiped = 0.5 * slow_noise(window, (16, 420), seed, "wiped")
    wiped = wiped + 0.5 * slow_noise(window, (330, 520), seed, "film")
    film = 0.010 + 0.030 * wiped + 0.030 * np.exp(np.minimum(away, 0) / 34)
    film = film * ramp(-away.astype(np.float32), 0, 7)
    return np.clip(paper * (1 + step - film)[..., None], 0, 1).astype(np.float32)
