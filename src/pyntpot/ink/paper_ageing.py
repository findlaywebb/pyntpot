"""How an old sheet has changed round its edge: patches of tone, worn corners, a rubbed rim.

Key function: `age_edge`, which works them into a paper already painted, in place.

Air, damp and hands reach a sheet from outside, and none of them evenly. The tone comes in patches,
deeper at some corners than others and where the sheet was held, and here and there the outermost
few millimetres are rubbed paler than the rest. An even shadow all round is a camera's and not a
sheet's. Everything moves toward one tan, so a cream sheet browns and a dark one fades.

It lays no stain in the middle of the sheet and reads no style: `paper_plate` calls it when
`PaperStyle.paper_edge` is `"aged"`.

Invariants: everything is drawn from a generator of its own, keyed by the sheet's seed, so the
sheet's own is left where it was; every length is a share of the sheet's shorter side, so it ages
alike at any size and any scale; the middle third of the sheet moves by under a
level and a half of 255.
"""

import numpy as np

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32
from pyntpot.ink.sheet import Sheet

#: What old paper goes toward, a dull tan `#a08a6c`, as 0 to 1 channels.
AGED_TINT = np.array([0.627, 0.541, 0.424], dtype=F32)

#: The cells of three fields as shares of the shorter side, and their octaves: which stretches of
#: the edge have aged, the patches they have aged in, and what breaks the patches up.
_STRETCH, _PATCH, _BREAK = (0.35, 3), (0.13, 6), (0.012, 4)
#: How deep the tone comes in from a side, at its least and how much more in the oldest stretch.
_DEPTH = (0.015, 0.075)
#: The least and the most a corner's tone reaches, and how strong it may be.
_CORNER_REACH, _CORNER_TONE = (0.10, 0.24), (0.25, 1.0)
#: Where the sheet was held: how many places, how large each may be, and how strong.
_HOLDS, _HOLD_SIZE, _HOLD_TONE = 3, (0.03, 0.07), (0.3, 0.8)
#: Of the four sides a sheet is held by, the first two are its left and right.
_UPRIGHT = 2
#: How wide the rubbed rim is, at its least and how much more where it is widest.
_RIM = (0.004, 0.012)
#: How much paler than the paper its rim is rubbed.
_RUBBED = 0.25


def age_edge(img: np.ndarray, sheet: Sheet, *, worn: float, tone: float) -> None:
    """Age a paper's edge, in place.

    Args:
        img: The paper, an `(h, w, 3)` array in 0 to 1.
        sheet: The sheet it is painted on, for its size, scale, seed and tooth.
        worn: How pale the rim is rubbed where it is, in 0 to 1.
        tone: How far the patches go toward tan: about 0.15 on a dark sheet and 0.25 on a
            pale one.
    """
    rng = keyed_rng(sheet.seed, "age")
    full = min(sheet.h, sheet.w) / sheet.scale
    stretch, patch, broken = (
        sheet.noise(full * cell, octaves, rng) for cell, octaves in (_STRETCH, _PATCH, _BREAK)
    )
    # In shares of the shorter side from here on.
    short = min(sheet.h, sheet.w)
    y = (np.arange(sheet.h, dtype=F32)[:, None] + F32(0.5)) / short
    x = (np.arange(sheet.w, dtype=F32)[None, :] + F32(0.5)) / short
    bottom, right = sheet.h / short, sheet.w / short
    edge = np.minimum(np.minimum(x, right - x), np.minimum(y, bottom - y))
    ragged = np.maximum(edge + 0.07 * (patch - 0.5) + 0.02 * (broken - 0.5), 0.0)
    aged = np.exp(-ragged / (_DEPTH[0] + _DEPTH[1] * stretch))
    aged *= np.clip(2.6 * stretch - 0.75, 0.0, 1.3)
    aged += 1.5 * _corners(x, y, (right, bottom), patch, rng)
    aged += _holds(x, y, (right, bottom), patch, rng)
    aged *= np.clip(0.1 + 1.3 * patch + 0.7 * (broken - 0.5), 0.0, 2.0) * (0.8 + 0.4 * sheet.paper)
    share = np.clip(tone * aged, 0.0, 0.9).astype(F32)
    img += share[..., None] * (AGED_TINT - img)
    rim = np.clip(1.0 - edge / (_RIM[0] + _RIM[1] * stretch) * (0.6 + 0.8 * broken), 0.0, 1.0)
    rubbed = (worn * rim * np.clip(4.0 * (patch - 0.45), 0.0, 1.0)).astype(F32)
    img += rubbed[..., None] * (np.minimum(img + F32(_RUBBED), 1.0) - img)


def _corners(
    x: np.ndarray,
    y: np.ndarray,
    far: tuple[float, float],
    patch: np.ndarray,
    rng: np.random.Generator,
) -> np.ndarray:
    """The tone of the four corners, each as strong and as deep as it is drawn."""
    tone = np.zeros(patch.shape, F32)
    for at_x in (0.0, far[0]):
        for at_y in (0.0, far[1]):
            strength, reach = rng.uniform(*_CORNER_TONE), rng.uniform(*_CORNER_REACH)
            away = np.maximum(np.hypot(x - F32(at_x), y - F32(at_y)) + 0.13 * (patch - 0.5), 0.0)
            tone = np.maximum(tone, strength * np.exp(-((away / reach) ** 1.6)))
    return tone


def _holds(
    x: np.ndarray,
    y: np.ndarray,
    far: tuple[float, float],
    patch: np.ndarray,
    rng: np.random.Generator,
) -> np.ndarray:
    """The tone of the places the sheet was held by, a thumb's width in from a side."""
    tone = np.zeros(patch.shape, F32)
    for _ in range(_HOLDS):
        side, along, inward = rng.integers(4), rng.uniform(0.3, 0.7), rng.uniform(0.0, 0.05)
        at_x = along * far[0] if side >= _UPRIGHT else abs(side * far[0] - inward)
        at_y = along * far[1] if side < _UPRIGHT else abs((side - _UPRIGHT) * far[1] - inward)
        long, broad = rng.uniform(*_HOLD_SIZE, 2)
        turn, strength = rng.uniform(0.0, np.pi), rng.uniform(*_HOLD_TONE)
        right, down = x - F32(at_x), y - F32(at_y)
        ahead = right * np.cos(turn) + down * np.sin(turn)
        aside = down * np.cos(turn) - right * np.sin(turn)
        away = (ahead / long) ** 2 + (aside / broad) ** 2
        tone = np.maximum(tone, strength * np.exp(3.0 * (patch - 0.5) - away))
    return tone
