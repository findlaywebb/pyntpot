"""A travel poster for Skye: the Cuillin at sunset, from the pier at Elgol.

The old railway posters were cut as flat shapes, each printed in one ink. This one is a single
raster of shapes, painted by `wash_cells` in one go, each with a pooled edge and a hair of bare
paper round it. The sky is rings round the sun; the sea is the same rings upside down, their
edges broken by waves that open out toward you; between them stand the hills.

The hills are the real ones. `data/cuillin.npz` holds how high they stand above the horizon from
the pier, worked out from NASA's heights in seven bands of distance, and each band that rises above
the sea is a shape here: pale and violet when it is far, dark when it is near. They are drawn twice as high as they
stand, as a poster would, and it says so. The sun is where the design wanted it.

The title is a wash too: `Hand.cover` fills the letters, and the wash in them is graded by a
field from the sea's colour to the sky's.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/skye_poster.py out/`; it writes `out/skye-poster.png`.
"""

from pathlib import Path

import numpy as np
from painting_kit import Page, layer, paint_from_command

from pyntpot.ink import PigmentLayer, WashOptions, filled, ramp, wash, wash_cells
from pyntpot.letters import FaceStyle, Hand, HandStyle, Setting

#: The picture's width in pixels, and its height as a share of it.
SIZE, HIGH = 1500, 1.47
SEED = 21
DATA = Path(__file__).parent / "data" / "cuillin.npz"
#: The picture's panel: its left, top, right and bottom, as shares of the width.
PANEL = (0.065, 0.065, 0.935, 1.045)
#: The horizon, the sun and the sun's size, as shares of the width.
HORIZON, SUN, SUN_R = 0.735, (0.585, 0.405), 0.068
#: How many times higher than they stand the hills are drawn.
STEEPER = 2.0
#: How far apart the title's letters are set, in em units.
TRACK = 0.06
#: The inks, in the order of the columns of a body table.
INKS = ("yellow_ochre", "quinacridone_rose", "ultramarine", "indigo", "perylene_maroon")
#: The rings of the sky from the sun out: the sun first, then the last ring to the corners.
SKY = np.array(
    [
        [0.10, 0.00, 0.00, 0.00, 0.0],
        [0.34, 0.02, 0.00, 0.00, 0.0],
        [0.52, 0.12, 0.00, 0.00, 0.0],
        [0.50, 0.30, 0.00, 0.00, 0.0],
        [0.34, 0.46, 0.00, 0.00, 0.0],
        [0.16, 0.54, 0.10, 0.00, 0.0],
        [0.04, 0.48, 0.30, 0.00, 0.0],
        [0.00, 0.34, 0.52, 0.06, 0.0],
        [0.00, 0.20, 0.70, 0.20, 0.0],
        [0.00, 0.10, 0.80, 0.42, 0.0],
        [0.00, 0.04, 0.78, 0.66, 0.0],
    ]
)
#: The hills from the farthest band to the nearest.
HILLS = np.array(
    [
        [0.10, 0.30, 0.34, 0.00, 0.0],
        [0.04, 0.28, 0.50, 0.06, 0.0],
        [0.00, 0.26, 0.62, 0.22, 0.0],
        [0.00, 0.22, 0.66, 0.42, 0.0],
        [0.00, 0.16, 0.62, 0.66, 0.0],
        [0.00, 0.10, 0.52, 0.86, 0.1],
        [0.00, 0.06, 0.50, 0.98, 0.2],
    ]
)
#: The boat, and the hills in the water.
BOAT = (0.00, 0.06, 0.40, 1.00, 0.2)
SHADOW = (0.02, 0.20, 0.66, 0.62, 0.0)
#: The farthest hills whose reflection shows, as a band of `HILLS`, and where a mask's edge lies.
MIRRORED, HALF = 3, 0.5
#: How many rings out from the sun the sea reaches its full depth of colour.
DEEPEN = 5


def _rings(across: np.ndarray, up: np.ndarray) -> np.ndarray:
    """Which ring round the sun a point is in, from its distance as shares of the width."""
    edges = SUN_R * 1.42 ** np.arange(len(SKY) - 1)
    return np.searchsorted(edges, np.hypot(across, up))


def _hill_at(page: Page, y_from_sea: np.ndarray) -> np.ndarray:
    """Which hill stands at each pixel, 1 for the farthest band, and 0 where there is none."""
    left, _, right, _ = (share * page.sheet.w for share in PANEL)
    with np.load(DATA) as data:
        skyline, azimuth = data["skyline"], data["azimuth"]
    a_degree = (right - left) / float(azimuth[-1] - azimuth[0])
    columns = np.clip((np.arange(page.sheet.w) - left) / (right - left), 0, 1) * (
        skyline.shape[1] - 1
    )
    standing = np.zeros(y_from_sea.shape, int)
    for rank, band in enumerate(skyline[::-1], 1):
        top = np.interp(columns, np.arange(len(band)), band) * a_degree * STEEPER
        standing[(y_from_sea >= 0) & (y_from_sea < top)] = rank
    return standing


def _boat(size: int) -> np.ndarray:
    """A mask of a small boat under sail."""
    x, y, s = 0.395 * size, 0.885 * size, 0.050 * size
    hull = np.array([[-1.0, 0.0], [1.0, 0.0], [0.72, 0.26], [-0.74, 0.26]])
    main_sail = np.array([[-0.02, -1.95], [-0.02, -0.12], [-0.86, -0.12], [-0.55, -0.9]])
    jib = np.array([[0.08, -1.75], [0.92, -0.12], [0.08, -0.12]])
    return filled(
        [part * s + (x, y) for part in (hull, main_sail, jib)], w=size, h=round(HIGH * size)
    )


def _scene(page: Page) -> tuple[np.ndarray, np.ndarray]:
    """The whole picture as labels and the table of their inks: sky, hills, sea and boat."""
    size = page.sheet.w
    x, y = page.grid()
    x, y = x / size, y / size
    inside = page.panel(*(share * size for share in PANEL)) > 0
    down = y - HORIZON
    sky = _rings(x - SUN[0], y - SUN[1])
    # Waves: the mirror is shaken sideways and up and down, more the nearer it is to you.
    near = np.clip(down, 0, None)
    swell = np.sin(near**0.62 * 105 + 1.6 * np.sin(x * 9))
    ripple = np.sin(near**0.62 * 190 + 2.0 * np.sin(x * 17 + 2))
    shaken = x + (0.010 + 0.13 * near) * (0.7 * swell + 0.45 * ripple)
    mirrored = down * 1.75 + 0.010 * swell
    sea = _rings(shaken - SUN[0], mirrored - (HORIZON - SUN[1]))
    hills = _hill_at(page, -down * size)
    reflected = _hill_at(page, (mirrored * 1.15 + 0.05 * near * swell) * size)
    labels = 1 + sky
    labels = np.where(hills > 0, len(SKY) + hills, labels)
    seas = len(SKY) + len(HILLS)
    labels = np.where(down >= 0, 1 + seas + sea, labels)
    labels = np.where((down >= 0) & (reflected >= MIRRORED), 1 + seas + len(SKY), labels)
    labels = np.where(_boat(size) > HALF, 2 + seas + len(SKY), labels)
    # The sea is the sky a shade deeper and bluer, but for the sun's own light on it.
    deeper = np.minimum(np.arange(len(SKY)) / DEEPEN, 1)[:, None] * (0.0, 0.03, 0.10, 0.08, 0.0)
    water = np.clip(SKY * 0.96 + deeper, 0, 1)
    return np.where(inside, labels, 0), np.vstack([SKY, HILLS, water, SHADOW, BOAT])


def _title(page: Page, k: float) -> list[PigmentLayer]:
    """The name filled with a wash that turns from the sky's colour to the sea's down the letters."""
    size, sheet = page.sheet.w, page.sheet
    hand = Hand(FaceStyle(), HandStyle())
    left, right, base = PANEL[0] * size, PANEL[2] * size, 1.352 * size
    px = 0.1 * size
    px *= 0.96 * (right - left) / hand.measure("SKYE", px, TRACK)[0]
    setting = Setting("SKYE", px, anchor=((left + right) / 2, base), align="middle", tracking=TRACK)
    letters = hand.cover(setting, hand.generator(SEED), w=sheet.w, h=sheet.h)
    _, y = page.grid()
    fall = ramp(y, base - 0.70 * px, base)
    options = WashOptions(rim_px=9 * k, gran=0.4, uneven=0.7, wobble=2.0)
    inks = (
        ("quinacridone_rose", 0.72 * (1 - fall), 0.20),
        ("yellow_ochre", 0.55 * np.exp(-(((fall - 0.25) / 0.3) ** 2)), 0.05),
        ("ultramarine", 0.80 * fall, 0.30),
        ("indigo", 0.62 * fall**2, 0.10),
    )
    return [
        layer(wash(letters, sheet, body=body, pool=pool, options=options), ink)
        for ink, body, pool in inks
    ]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the poster into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `skye-poster.png`.
    """
    k = size / SIZE
    page = Page.blank(size, round(HIGH * size), seed=SEED, wet_share=0.35)
    labels, body = _scene(page)
    options = WashOptions(wobble=1.2, dry=0.8, rim_px=6 * k, gran=0.24, uneven=0.35)
    washes = wash_cells(
        labels, page.sheet, body=body, pool_share=0.35, gap_px=1.3 * k, options=options
    )
    page = page.glaze([layer(dens, ink) for dens, ink in zip(washes, INKS, strict=True)])
    page = page.glaze(_title(page, k))
    middle = size / 2
    under = Setting(
        "the Cuillin from Elgol",
        40 * k,
        anchor=(middle, 1.414 * size),
        align="middle",
        tracking=0.10,
    )
    note = Setting(
        "hills from radar heights, drawn twice as steep",
        19 * k,
        anchor=(middle, 1.440 * size),
        align="middle",
        tracking=0.06,
    )
    page = page.letter([under], pen_px=2.2 * k).letter([note], pen_px=1.2 * k)
    return page.write(out_dir / "skye-poster.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
