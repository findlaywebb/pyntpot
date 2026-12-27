"""How the mountains of the comparative plate are washed.

`paint_mountains` lays the colour: a sky that darkens beside the summits, a tint for each row that thins to mist at its
foot, green in the valleys, and three washes of shadow, with the snow left as paper.

It is a helper, not a picture.
"""

import numpy as np
from data_by_hand_kit import Plate, noise
from mountain_kit import NOWHERE
from mountain_view import Page, View

from pyntpot.ink import WashOptions, blurred, edge_distance, ramp, wash

#: What each row is tinted, from the farthest, and what its shadows are.
TINTS = ("#8d8fa8", "#a08d92", "#a98d76", "#a58a58", "#8f8450", "#7f8a4e", "#74843f")
SHADES = ("#5d6f96", "#5c6586", "#5a5670", "#54485a", "#4e4038", "#46402c", "#3d3a24")
SNOW_SHADE, SKY, VALLEY = "#7388ab", "#8fa9ba", "#8f9a62"
#: How strong the tint, the first shadow and the second are, row by row.
STRENGTH = (
    (0.10, 0.20, 0.16),
    (0.12, 0.23, 0.18),
    (0.15, 0.25, 0.20),
    (0.20, 0.28, 0.24),
    (0.24, 0.30, 0.26),
    (0.28, 0.32, 0.28),
    (0.34, 0.34, 0.30),
)
#: How the washes dry.
FLAT = WashOptions(wobble=2.2, dry=1.4, rim_px=5.0, gran=0.34, uneven=0.40, tooth=0.40)
SHADOW = WashOptions(wobble=1.8, dry=1.5, rim_px=3.4, gran=0.30, uneven=0.34, tooth=0.40)
AIR = WashOptions(wobble=3.0, dry=1.6, rim_px=7.0, gran=0.40, uneven=0.55, tooth=0.30)


def paint_mountains(plate: Plate, view: View, room: np.ndarray) -> Plate:
    """The plate with its sky and its mountains washed in, thinner where `room` says that a name will stand."""
    k, shape = plate.sheet.scale, plate.shape
    owner = view.seen.owner
    standing = view.on_page(view.row != NOWHERE)
    edge = np.zeros(view.row.shape, np.float32)
    edge[:, 1:] += owner[:, 1:] != owner[:, :-1]
    edge[1:] += owner[1:] != owner[:-1]
    gap = view.on_page(ramp(blurred(np.minimum(edge, 1), 1.6), 0.12, 0.34))
    broken = ramp(noise(shape, (26 * k, 34 * k), 9), 0.34, 0.58)
    cover = np.clip(standing * (1 - 0.92 * gap * broken), 0, 1)
    plate = plate.paint([(_sky(plate, standing, view.page), SKY, 0.12)])
    wobble = 0.09 * (noise(shape, (10 * k, 12 * k), 11) - 0.5)
    wobble += 0.13 * (noise(shape, (44 * k, 52 * k), 12) - 0.5)
    dark = view.on_page(view.dark) + wobble
    flat = wash(cover, plate.sheet, body=0.5, pool=0.16, options=FLAT) * 2
    first = (
        wash(cover * ramp(dark, 0.46, 0.53), plate.sheet, body=0.5, pool=0.22, options=SHADOW) * 2
    )
    second = (
        wash(cover * ramp(dark, 0.74, 0.80), plate.sheet, body=0.5, pool=0.20, options=SHADOW) * 2
    )
    half = flat * ramp(dark, 0.22, 0.29)
    snow, clear = view.on_page(view.snow), view.on_page(view.clear)
    layers = []
    for row, (tint, shade, strong) in enumerate(zip(TINTS, SHADES, STRENGTH, strict=True)):
        here = view.on_page(view.row == row) * clear
        lit = 0.72 + 0.55 * np.clip(dark, 0, 1)
        layers.append((flat * here * lit * (1 - 0.94 * snow) * strong[0], tint, 0.14))
        bare = here * (1 - snow)
        layers.append(
            ((0.30 * strong[1] * half + first * strong[1] + second * strong[2]) * bare, shade, 0.10)
        )
    low = view.on_page((1 - ramp(view.up, 70, 210)) * (view.row >= 0) * (view.row < len(TINTS) - 2))
    layers.append((flat * low * 0.22, VALLEY, 0.14))
    layers = [(density * (1 - 0.72 * room), tint, clear) for density, tint, clear in layers]
    white = snow * clear * view.on_page(view.row != NOWHERE)
    layers.append(((0.085 * half + 0.19 * first + 0.18 * second) * white, SNOW_SHADE, 0.10))
    return plate.paint(layers)


def _sky(plate: Plate, standing: np.ndarray, page: Page) -> np.ndarray:
    """A thin wash of air, darkest beside the summits so that the snow stands white against it, and gone a hand's breadth off."""
    k, shape = plate.sheet.scale, plate.shape
    y = (np.arange(shape[0], dtype=np.float32) / k)[:, None]
    x = (np.arange(shape[1], dtype=np.float32) / k)[None]
    away = -edge_distance(standing) / k
    cloud = noise(shape, (90 * k, 260 * k), 21) * 0.6 + noise(shape, (34 * k, 90 * k), 22) * 0.4
    reach = 240 + 420 * (cloud - 0.5)
    near = 0.6 * np.exp(-np.maximum(away - 3, 0) / 90) + 0.5 * (1 - ramp(away / reach, 0.55, 1.0))
    inside = (
        ramp(away, 1.0, 4.0)
        * ramp(x, page[0] - 60, page[0] + 40)
        * (1 - ramp(x, page[2] - 40, page[2] + 40))
    )
    inside *= 1 - ramp(y, page[3] - 40, page[3])
    soft = noise(shape, (150 * k, 210 * k), 23)
    cover = np.clip(
        inside * np.clip((near - 0.13) / (0.012 + 0.16 * ramp(soft, 0.42, 0.68)), 0, 1), 0, 1
    ).astype(np.float32)
    body = (0.30 * near * (0.55 + 0.9 * cloud)).astype(np.float32)
    return wash(cover, plate.sheet, body=body, pool=0.10 * near, options=AIR)
