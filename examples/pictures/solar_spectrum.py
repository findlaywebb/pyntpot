"""The lines of the Sun's spectrum, lettered as Fraunhofer lettered them, with other stars' under it.

Joseph Fraunhofer mapped the dark lines in 1814, red at the left, with a curve of the brightness over
them. Here the band is tinted by hand and its lines are ruled where the measured light of the Sun dips: a
line is broader and blacker where the dip is deeper and wider. The curve is the same light. A letter stands only
over a line that the measured light confirms. His A and B are left out: they are the
oxygen of our own air, and this light was gathered above it.

The file has the Sun's light every 10 ångströms, and every 20 in the red, so a line stands as much as 9 from its true
place: C is ruled at 6572 and lettered 6563. The plate says so.

Under the band are the lines five elements give in a laboratory, and then the spectra of seven kinds of star, hot to
cool, laid to the same scale: dark where each star gives less light, and ruled in the same way.

The spectra are the Space Telescope Science Institute's and the elements' lines NIST's; `astronomy.toml` says
where they are. It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/solar_spectrum.py out/`; it writes `out/solar-spectrum.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from observatory_kit import THICK_PRINT, THIN_PRINT, Folio
from painting_kit import paint_from_command

from pyntpot.ink import (
    Looseness,
    Pen,
    WashOptions,
    blurred,
    grid_lines,
    misfit,
    redraw_line,
    ruled,
    wash,
)
from pyntpot.letters import Setting

#: The picture's width and height in pixels.
SIZE, TALL = 3600, 2420
SEED = 1814
DATA = Path(__file__).parent / "data" / "astronomy" / "spectra.npz"
#: Where the reddest and the most violet light lie, and those wavelengths in angstroms.
LEFT, RIGHT, REDDEST, BLUEST = 392, 3420, 7700.0, 3800.0
#: The foot of the curve and its height, and the top and foot of the Sun's band.
CURVE_FOOT, CURVE_TALL, BAND = 830, 380, (850, 1160)
#: The first of the elements' rows, and how far apart they are.
ELEMENTS_TOP, ELEMENT_STEP = 1330, 46
#: The first of the stars' bands, how deep each is and how far apart.
STARS_TOP, STAR_DEEP, STAR_STEP = 1610, 70, 88
#: Fraunhofer's letters and their wavelengths: each has to be a dip in the Sun's light, or it is not lettered.
LETTERS = {
    "A": (7594,),
    "B": (6867,),
    "C": (6563,),
    "D": (5890, 5896),
    "E": (5270,),
    "b": (5184,),
    "F": (4861,),
    "G": (4308,),
    "H": (3968,),
    "K": (3934,),
}
#: How near its letter's wavelength a dip has to lie, in angstroms, and how deep it has to be.
NEAR, DEEP = 10.0, 0.08
#: The elements in the rows, by the names in the file.
ELEMENTS = {
    "hydrogen": ("H I",),
    "sodium": ("Na I",),
    "magnesium": ("Mg I",),
    "calcium": ("Ca I", "Ca II"),
    "iron": ("Fe I",),
}
#: The stars shown, by type, and what colour each looks.
STARS = {
    "B3V": "blue-white",
    "A0V": "white",
    "F5V": "yellow-white",
    "G2V": "yellow, the Sun's kind",
    "K5V": "orange",
    "M0V": "red",
    "M5V": "red",
}
#: The tints, as a colourist lays them: each a colour, the wavelength it is fullest at, how far it runs to
#: the red and to the violet of that, and its strength.
TINTS = (
    ("#a11a1f", 7050, 900, 480, 0.60),
    ("#c8372b", 6520, 420, 330, 0.72),
    ("#e07b2c", 6090, 260, 210, 0.78),
    ("#edc33a", 5790, 210, 230, 0.86),
    ("#8fae3f", 5480, 190, 190, 0.66),
    ("#3f8f5c", 5190, 210, 190, 0.72),
    ("#2f86a3", 4880, 170, 190, 0.70),
    ("#2c55a5", 4560, 210, 230, 0.76),
    ("#4b3a94", 4230, 230, 260, 0.70),
    ("#5d3478", 3940, 230, 300, 0.62),
)
PRINT = (THIN_PRINT, THICK_PRINT)
#: How deep a dip is ruled at its lowest, how deep it is filled all across, and what counts as its lowest.
SEEN, FILLED, HALFWAY = 0.018, 0.35, 0.5


def _across(wavelength: np.ndarray | float) -> np.ndarray:
    """Where a wavelength lies along the plate: red at the left, as Fraunhofer had it."""
    return LEFT + (RIGHT - LEFT) * (REDDEST - np.asarray(wavelength, np.float64)) / (
        REDDEST - BLUEST
    )


def _dips(light: np.ndarray, reach: int = 24) -> np.ndarray:
    """How far each sample falls below the light on either side of it, 0 to 1."""
    padded = np.pad(light.astype(np.float64), reach, mode="edge")
    around = np.lib.stride_tricks.sliding_window_view(padded, 2 * reach + 1)
    level = np.quantile(around, 0.86, axis=1)
    level = np.convolve(np.pad(level, 6, mode="edge"), np.ones(13) / 13, "valid")
    return np.clip(1 - light / level, 0, 1)


def confirmed(wavelength: np.ndarray, light: np.ndarray) -> dict[str, float]:
    """The letters that are a dip in the light, each with the wavelength where the dip is lowest."""
    dips = _dips(light)
    found = {}
    for letter, places in LETTERS.items():
        near = np.flatnonzero(np.abs(wavelength - np.mean(places)) <= NEAR)
        lowest = near[np.argmax(dips[near])]
        inside = (
            near[0] < lowest < near[-1]
            or dips[lowest] >= dips[max(lowest - 1, 0) : lowest + 2].max()
        )
        if dips[lowest] >= DEEP and inside:
            found[letter] = float(wavelength[lowest])
    return found


def _ruled_lines(
    wavelength: np.ndarray, light: np.ndarray, top: float, foot: float
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """The dark lines of a band as strokes, each with its width: one at each dip, more where it is broad."""
    dips = _dips(light)
    rng = np.random.default_rng(SEED + int(top))
    fine = np.arange(BLUEST, REDDEST, 1.9)
    deep = np.interp(fine, wavelength, dips)
    lowest = np.interp(fine, wavelength, (dips >= np.roll(dips, 1)) & (dips > np.roll(dips, -1)))
    strokes, widths = [], []
    for at, d, low in zip(fine, deep, lowest, strict=True):
        # A dip is one line; where it is broad and deep the engraver fills it with more beside it.
        bottom = low > HALFWAY
        if not (bottom and d > SEEN) and d <= FILLED:
            continue
        x = float(_across(at)) + rng.normal(0, 0.3)
        head, end = top + rng.normal(0, 1.4), foot + rng.normal(0, 1.4)
        strokes.append(np.array([[x, head], [x + rng.normal(0, 0.4), end]]))
        wide = 0.55 + 4.6 * min(d, 0.45) if bottom else 0.5 + 3.4 * min(d, 0.5)
        widths.append(np.full(2, wide))
    return strokes, widths


def _tinted(whole: Folio, top: float, foot: float, light: np.ndarray, seed: int) -> Folio:
    """One band coloured by hand, colour by colour, each run into the last while it is wet."""
    page, first = whole.rows(top - 24, foot + 24, seed=seed)
    k = page.sheet.scale
    x, y = page.grid()
    y += first / k
    wave = REDDEST - (x - LEFT) / (RIGHT - LEFT) * (REDDEST - BLUEST)
    cover = ((x > LEFT) & (x < RIGHT) & (y > top) & (y < foot)).astype(np.float32)
    cover = misfit(cover, miss_px=4.5, scale=k, seed=seed)
    # A brush pulled down the band leaves it streaked, and wet colour runs where it likes.
    streak = 0.62 + 0.5 * page.noise((900, 17), seed + 1) + 0.28 * page.noise((260, 5), seed + 2)
    runs = 60 * (page.noise((70, 160), seed + 3) - 0.5)
    options = WashOptions(wobble=0.4, dry=0.6, rim_px=4, gran=0.28, tooth=0.16, uneven=0.16)
    # A band is masked at its edges, so they are crisp, and only its colours run.
    dry = dataclasses.replace(page.sheet, damp=0.2)
    layers = []
    for n, (colour, fullest, to_red, to_blue, body) in enumerate(TINTS):
        off = wave - fullest + runs
        bell = np.exp(-(np.abs(off / np.where(off > 0, to_red, to_blue)) ** 2.4))
        density = np.clip(cover * bell * streak, 0, 1)
        laid = wash(density, dry, body=0.9 * body, pool=0.10 if n % 2 else 0.05, options=options)
        layers.append((laid, colour, 0.12))
    page = page.glaze(layers)
    # Where a star gives less light its band is glazed darker, in a neutral tint.
    lost = np.clip(1 - light / np.quantile(light, 0.995), 0, 1) ** 1.25
    dark = (
        np.interp(wave, np.linspace(BLUEST, REDDEST, len(light)), lost).astype(np.float32) * cover
    )
    dark = blurred(dark, 2 * k) * (0.7 + 0.5 * streak)
    return whole.put_back(page.glaze([(0.66 * dark, "#2f2c3a", 0.1)]), first)


def _smooth(light: np.ndarray, many: int) -> np.ndarray:
    """A spectrum without its lines, for the shade of a band."""
    return np.convolve(
        np.pad(light, many, mode="edge"), np.ones(2 * many + 1) / (2 * many + 1), "valid"
    )


def _curve(page: Folio, wavelength: np.ndarray, light: np.ndarray) -> Folio:
    """The brightness of the Sun's light over its band, in pen, hatched below where it dips."""
    x = _across(wavelength)
    height = CURVE_FOOT - CURVE_TALL * light / light.max()
    line = np.stack([x, height], 1)[::-1]
    loose = Looseness(sway_px=0.35, sway_cell_px=70, pull_px=700, pull_gap_px=4)
    drawn = redraw_line(line, loose, seed=1)
    level = CURVE_FOOT - CURVE_TALL * _smooth(light, 22) / light.max()
    ways = np.arange(LEFT + 5, RIGHT - 3, 10.5)
    rng = np.random.default_rng(SEED)
    hatch = []
    for a in ways:
        upper = float(np.interp(a, x[::-1], np.maximum(level, height)[::-1])) + 7
        hatch.append(
            np.array(
                [
                    [a, upper],
                    [
                        a + rng.normal(0, 0.8),
                        min(upper + (CURVE_FOOT - upper) * rng.uniform(0.30, 0.46), CURVE_FOOT - 3),
                    ],
                ]
            )
        )
    fine = dataclasses.replace(Pen.pointed(1.15), lift_px=46, lift_to=0.1)
    page = page.ink(hatch, fine, ink=PRINT, body=0.62, seed=2)
    page = page.ink(drawn, Pen.pointed(2.3), ink=PRINT, seed=3)
    edges = grid_lines(
        (LEFT, CURVE_FOOT - CURVE_TALL, RIGHT, CURVE_FOOT), (LEFT, RIGHT), (CURVE_FOOT,)
    )
    return page.ink(ruled(edges, over_px=6, seed=4), Pen.ruling(1.8), ink=PRINT, seed=4)


def _rules(page: Folio, data: dict[str, np.ndarray]) -> tuple[Folio, list[Setting]]:
    """The dark lines, the outlines, the elements' rows and the scale, and the words beside them."""
    wave = data["wavelength_angstrom"]
    kinds = [str(kind) for kind in data["star_type"]]
    bands = [(BAND, data["sun"])]
    names = []
    for n, (kind, looks) in enumerate(STARS.items()):
        top = STARS_TOP + STAR_STEP * n
        bands.append(((top, top + STAR_DEEP), data["star"][kinds.index(kind)]))
        names.append(Setting(kind.removesuffix("V"), 46, anchor=(LEFT - 30, top + 36), align="end"))
        names.append(Setting(looks, 27, anchor=(LEFT - 30, top + 64), align="end"))
    for n, ((top, foot), light) in enumerate(bands):
        strokes, widths = _ruled_lines(wave, light, top, foot)
        nib = Pen(
            width_px=1,
            vary=0.12,
            blob=0.3,
            lift_px=6,
            lift_to=0.6,
            ink=0.95,
            dip_px=1700,
            drain=0.3,
            skip=0.25,
            ragged_px=0.4,
        )
        page = page.ink(strokes, nib, ink=PRINT, seed=5 + n, widths=widths)
        sides = grid_lines((LEFT, top, RIGHT, foot), (LEFT, RIGHT), (top, foot))
        page = page.ink(
            ruled(sides, over_px=5, slack_px=0.7, seed=20 + n),
            Pen.ruling(2.4 if n == 0 else 1.6),
            ink=PRINT,
            seed=20 + n,
        )
    marks, weights = [], []
    for n, (name, held) in enumerate(ELEMENTS.items()):
        y = ELEMENTS_TOP + ELEMENT_STEP * n
        names.append(Setting(name, 36, anchor=(LEFT - 30, y + 10), align="end"))
        for at, kind, strength in zip(
            data["line_angstrom"], data["line_element"], data["line_strength"], strict=True
        ):
            if str(kind) in held:
                x, tall = float(_across(float(at))), 8 + 9 * float(strength) ** 0.5
                marks.append(np.array([[x, y - tall], [x, y + tall]]))
                weights.append(np.full(2, 0.8 + 1.7 * float(strength) ** 0.7))
    page = page.ink(
        marks,
        Pen(width_px=1, vary=0.2, blob=0.4, lift_px=5, lift_to=0.5, ink=0.95, ragged_px=0.4),
        ink=("#a5482f", "#6e2217"),
        seed=30,
        widths=weights,
    )
    foot = STARS_TOP + STAR_STEP * len(STARS) + 6
    level = [np.array([[LEFT, foot], [RIGHT, foot]])]
    ticks = [
        np.array(
            [[float(_across(v)), foot], [float(_across(v)), foot + (24 if v % 500 == 0 else 12)]]
        )
        for v in range(3800, 7701, 100)
    ]
    page = page.ink(
        ruled([*level, *ticks], over_px=3, seed=31), Pen.ruling(1.7), ink=PRINT, seed=31
    )
    names += [
        Setting(f"{v}", 34, anchor=(float(_across(v)), foot + 60), align="middle")
        for v in range(4000, 7501, 500)
    ]
    names.append(Setting("ångströms", 34, anchor=(LEFT - 30, foot + 34), align="end"))
    return page, names


def _lettered(page: Folio, data: dict[str, np.ndarray], names: list[Setting]) -> Folio:
    """Fraunhofer's letters with their wavelengths, the title and the notes."""
    found = confirmed(data["wavelength_angstrom"], data["sun"])
    capitals, small, drops = [], [], []
    for letter in found:
        x = float(np.mean(_across(np.array(LETTERS[letter]))))
        # H and K, and E and b, stand too near for their figures to go under them level.
        aside = {"H": -34, "K": 30, "E": -40, "b": 40}.get(letter, 0)
        capitals.append(Setting(letter, 66, anchor=(x + aside * 0.5, BAND[1] + 74), align="middle"))
        text = " and ".join(str(v) for v in LETTERS[letter])
        small.append(Setting(text, 30, anchor=(x + aside * 1.25, BAND[1] + 112), align="middle"))
        drops += [
            np.array(
                [[float(_across(v)), BAND[1] + 3], [float(_across(v)) + aside * 0.2, BAND[1] + 20]]
            )
            for v in LETTERS[letter]
        ]
    page = page.ink(drops, Pen.pointed(1.7), ink=PRINT, seed=40)
    title = [
        Setting(
            "THE DARK LINES IN THE LIGHT OF THE SUN", 86, anchor=(LEFT - 200, 190), tracking=0.09
        )
    ]
    under = [
        Setting(
            "lettered as Joseph Fraunhofer lettered them in 1814, and the same lines in the light of other stars",
            46,
            anchor=(LEFT - 196, 262),
        ),
        Setting(
            "the brightness of the light", 34, anchor=(LEFT + 30, CURVE_FOOT - CURVE_TALL + 10)
        ),
    ]
    left_out = [name for name in LETTERS if name not in found]
    notes = []
    if left_out == ["A", "B"]:
        notes = [
            Setting(
                "His A and B, in the red, are not here: they are the",
                41,
                anchor=(LEFT + 60, CURVE_FOOT - 76),
            ),
            Setting(
                "oxygen of our own air, and this light was gathered above it.",
                41,
                anchor=(LEFT + 60, CURVE_FOOT - 24),
            ),
        ]
    feet = [
        "The lines are ruled where the measured light dips, broader where the dip is deeper. Under them, where five elements have their lines in a laboratory: hydrogen is C and F, sodium D,",
        "magnesium b, calcium H and K, iron E. Below, seven kinds of star from the hottest to the coolest; dark is where each gives less light. Figures are ångströms: the Sun is sampled every 10 or 20, so a line may stand 9 off.",
    ]
    words = [
        Setting(line, 31, anchor=(LEFT - 196, TALL - 92 + 40 * n)) for n, line in enumerate(feet)
    ]
    page = page.letter(title, "engraved", seed=41).letter(
        [*under, *small, *names, *words], "italic", seed=42
    )
    page = page.letter(capitals, "engraved", seed=43)
    return page.letter(notes, "pencil", seed=44) if notes else page


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the solar spectrum into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `solar-spectrum.png`.
    """
    with np.load(DATA) as file:
        data = {key: file[key] for key in file.files}
    page = Folio.blank(SIZE, TALL, scale=size / SIZE, seed=SEED, tint="#f0e7d1")
    guides = grid_lines(
        (LEFT - 40, BAND[0], RIGHT + 60, STARS_TOP + STAR_STEP * len(STARS)),
        (LEFT, RIGHT),
        (BAND[0] - 1, BAND[1] + 1),
    )
    page = page.pencil(ruled(guides, over_px=30, slack_px=1.5, seed=50), 1.8, seed=50)
    page = _tinted(page, *BAND, _smooth(data["sun"], 8), 60)
    kinds = [str(kind) for kind in data["star_type"]]
    for n, kind in enumerate(STARS):
        top = STARS_TOP + STAR_STEP * n
        page = _tinted(
            page, top, top + STAR_DEEP, _smooth(data["star"][kinds.index(kind)], 5), 70 + 5 * n
        )
    page = _curve(page, data["wavelength_angstrom"], data["sun"])
    page, names = _rules(page, data)
    page = _lettered(page, data, names)
    return page.aged(seed=SEED, wet=((0.0, 0.0, 330.0),)).write(out_dir / "solar-spectrum.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
