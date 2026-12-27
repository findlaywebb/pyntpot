"""Jupiter's four moons for eight weeks of 1610, as threads down a sheet, and what Galileo drew of them.

Time runs down the sheet. The two brown lines are the sides of Jupiter, and each moon is a thread that
swings from one side of it to the other, drawn where the moon stood hour by hour. The threads pass
over and under one another as the moons did: a thread is broken where it goes behind another or behind
the planet, and it is drawn heavier the nearer the moon was to us. Which is nearer is worked out from
the way each moves, since one that goes west is on our side of Jupiter.

On the left, east to the left as Galileo drew it, is each night's first look: Jupiter as a ring and
every moon he saw as a star, set out from the distances he wrote down. On his first four nights
he gave no distances, and his stars are set where the moons stood. On the right are words of his.

The places are JPL's and the words Galileo's; `astronomy.toml` says where both are. It takes
`size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/four_moons.py out/`; it writes `out/four-moons.png`.
"""

import dataclasses
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from observatory_kit import GRAPHITE, POOLED_INK, THIN_INK, Folio, dots
from painting_kit import paint_from_command

from pyntpot.ink import Looseness, Pen, filled, misfit, redraw_line, resized, ruled, wash
from pyntpot.letters import Align, Setting

#: The picture's width and height in pixels.
SIZE, TALL = 1900, 3600
SEED = 1610
DATA = Path(__file__).parent / "data" / "astronomy" / "jupiter-1610.npz"
#: The first midnight and the last, and where they lie on the sheet.
FIRST, LAST, TOP, FOOT = datetime(1610, 1, 7), datetime(1610, 3, 3), 372, 3384  # noqa: DTZ001
#: The middle of the threads and of the drawings, and pixels to an arcminute in each.
THREADS, DRAWN, WIDE, SMALL = 1168, 548, 34.0, 17.0
#: The radius of Jupiter in the drawings, where he drew it larger than its scale.
RING = 11.0
#: How far either side of a crossing the thread behind is broken.
BREAK = 8.5
#: Each moon's two inks, thin and pooled, and its pen's width.
MOONS = {
    "Io": (("#c4603f", "#8e2c1c"), 2.7),
    "Europa": (("#5d7f96", "#233f58"), 2.8),
    "Ganymede": (("#a87b45", "#6b4320"), 3.7),
    "Callisto": ((THIN_INK, POOLED_INK), 4.6),
}
#: Galileo's first look each night: hours after sunset, then each moon's distance from Jupiter in minutes
#: of arc, east positive, with + or - after it for one he called larger or smaller than the rest.
#: The first four nights have places from the ephemeris, for he gave no distances.
LOOKS = """
01-07 0.7 9.1+ 2.2 -5.4+
01-08 1.0 -2.0 -3.1 -4.8
01-10 1.0 7.7 3.7
01-11 1.0 5.7+ 4.8
01-12 1.0 2+ -2
01-13 1.0 2 -1 -2 -3
01-15 3.0 -2- -4 -6 -10+
01-16 1.0 0.67 -0.67 -8
01-17 0.5 3+ -11
01-18 0.33 8+ -10
01-19 2.0 6 -5 -9
01-20 1.25 1- -1- -2-
01-21 0.5 0.83- 1.67 2.5 -4
01-22 2.0 5 -1- -1.67- -7
01-23 0.67 2.67 9.67 -3.33
01-24 1.0 2 2.5 11.5
01-25 1.67 6+ 11+
01-26 0.67 5.33 11.33 -3
01-27 1.0 7-
01-30 1.0 2.5 -3 -4-
01-31 2.0 2.33 2.83 -10-
02-01 2.0 6 0.33- -8
02-02 1.0 6 -4 -12
02-03 7.0 1.5 -2 -12
02-04 2.0 3.67 0.67- -4 -10
02-06 1.0 2 -3
02-07 1.0 1 2
02-08 1.0 1.33- 5.33+ 5.67-
02-09 0.5 7+ 11- -4-
02-10 1.5 10- 0.33-
02-11 1.0 4 12 -4
02-12 0.67 0.67- 10 -1- -8
02-13 0.5 2 6- -3.95- -4+
02-15 1.0 0.83- 1.17- 3.17+
02-16 6.0 7 -5 -8
02-17 1.0 3+ -10
02-18 1.0 3 -2 -10
02-19 0.67 -7+ -13+
02-21 1.5 2- -3- -10-
02-25 1.5 4 8 -2
02-26 0.5 10- -6
02-27 1.07 10+ 0.5- -2.5- -3.5+
02-28 1.0 9 -2
03-01 0.67 2 3 3.33+ 7.33-
03-02 0.67 7+ 6.5- -2-
"""
#: The nights he could not see, and what he wrote of them.
CLOUD = {
    "01-09": "“the sky was covered with clouds",
    "01-14": "cloudy",
    "01-28": "cloud",
    "01-29": "cloud",
    "02-05": "cloudy",
    "02-14": "covered with clouds",
    "02-20": "cloudy",
    "02-22": "overcast",
    "02-23": "overcast",
    "02-24": "overcast",
}
#: What stands in the margin: his words in the quotation marks, and what the threads say outside them.
NOTES = {
    "01-07": ("“three little stars, small", "but very bright”"),
    "01-08": ("“all west of Jupiter”. Callisto was", "10′ to the east. He did not see it"),
    "01-09": ("“the sky was covered with clouds", "in every direction”"),
    "01-10": ("“two only”: Io was before the planet",),
    "01-11": ("“three stars moving about Jupiter,", "as Venus and Mercury round the Sun”"),
    "01-13": ("“For the first time four", "satellites were in view”"),
    "01-17": ("the eastern one “twice as large”:", "it was two, Europa and Ganymede"),
    "01-27": ("“a single satellite only”", "The other three lay within 1′ of him"),
    "02-07": ("Europa and Callisto together,", "and taken for one"),
    "02-19": ("“Two satellites only”, Io and", "Europa too near the planet"),
    "02-26": ("“for the first time” he measures", "from a fixed star"),
    "03-01": ("“Four satellites, all on the east”",),
}
#: Where each moon is named, beside its own thread.
NAMED: list[tuple[str, tuple[float, float], Align]] = [
    ("Callisto", (824, 560), "end"),
    ("Ganymede", (1356, 352), "start"),
    ("Europa", (1030, 352), "end"),
    ("Io", (1236, 372), "start"),
]
MONTHS = {"01": "Jan.", "02": "Feb.", "03": "Mar."}


@dataclasses.dataclass(frozen=True)
class Moon:
    """One moon hour by hour: its place on the sheet, and how near it was, from -1 behind to 1 before."""

    name: str
    x: np.ndarray
    y: np.ndarray
    near: np.ndarray


def _depth(when: datetime) -> float:
    """How far down the sheet a time is."""
    return TOP + (FOOT - TOP) * ((when - FIRST) / (LAST - FIRST))


def _moons(
    data: dict[str, np.ndarray],
) -> tuple[list[Moon], np.ndarray]:
    """The four moons over the weeks drawn, and half Jupiter's width beside them, in pixels."""
    start = datetime.fromisoformat(str(data["time"][0]))
    hours = np.arange(len(data["time"]))
    y = np.array([_depth(start + timedelta(hours=int(h))) for h in hours])
    disc = np.interp(hours / 24, np.arange(len(data["day"])), data["jupiter_diameter_arcsec"])
    kept = (y >= TOP) & (y <= FOOT)
    moons = []
    for name, east in zip(data["moon"], data["east_arcsec"], strict=True):
        out = east / disc
        share = np.clip(out / np.abs(out).max(), -1, 1)
        near = -np.sign(np.gradient(out)) * np.sqrt(1 - share**2) * np.abs(out).max()
        moons.append(Moon(str(name), THREADS - east[kept] / 60 * WIDE, y[kept], near[kept]))
    return moons, disc[kept] / 120 * WIDE


def _pieces(moon: Moon, others: list[Moon], half: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
    """A moon's thread cut where it goes behind something and where it turns: each a line and its widths."""
    fine = np.linspace(0, len(moon.y) - 1, len(moon.y) * 4)
    at = np.arange(len(moon.y))
    x, y, near, side = (np.interp(fine, at, v) for v in (moon.x, moon.y, moon.near, half))
    run = np.append(0, np.cumsum(np.hypot(np.diff(x), np.diff(y))))
    shown = ~((np.abs(x - THREADS) < side + 2) & (near < 0))
    for other in others:
        there, how_near = (np.interp(fine, at, v) for v in (other.x, other.near))
        crossed = np.flatnonzero(np.diff(np.sign(x - there)) != 0)
        for n in crossed[how_near[crossed] > near[crossed]]:
            shown &= np.abs(run - run[n]) > BREAK
    turn = np.diff(np.sign(near), prepend=np.sign(near[0])) != 0
    cuts = np.flatnonzero(np.diff(shown, prepend=False, append=False) | np.append(turn, False))
    out = []
    for a, b in zip(cuts[:-1], cuts[1:], strict=True):
        if shown[a:b].all() and b - a > 3:  # noqa: PLR2004
            widths = 0.80 + 0.44 * near[a : b + 1] / np.abs(near).max()
            out.append((np.stack([x[a : b + 1], y[a : b + 1]], 1), widths))
    return out


def _threads(page: Folio, moons: list[Moon], half: np.ndarray) -> Folio:
    """Jupiter's two sides and the four threads."""
    y = moons[0].y
    sides = [np.stack([THREADS + s * half, y], 1) for s in (-1, 1)]
    k = page.sheet.scale
    band = filled([np.concatenate([sides[0], sides[1][::-1]]) * k], w=page.sheet.w, h=page.sheet.h)
    # The planet's own colour, brushed down the sheet in one go, and missing its lines here and there.
    band = misfit(band, miss_px=3.5, scale=k, seed=3)
    body = 0.30 * (0.55 + 0.9 * page.noise((190, 30), 5))
    page = page.glaze([(wash(band, page.sheet, body=body, pool=0.16), "#c08a45", 0.15)])
    loose = Looseness(sway_px=0.7, sway_cell_px=120, pull_px=620, pull_gap_px=3)
    limbs = [s for side in sides for s in redraw_line(side[::6], loose, seed=4)]
    page = page.ink(limbs, Pen.pointed(1.7), seed=5, body=0.8)
    for moon in sorted(moons, key=lambda m: list(MOONS).index(m.name)):
        ink, wide = MOONS[moon.name]
        pieces = _pieces(moon, [m for m in moons if m is not moon], half)
        drawn = [redraw_line(line[::3], Looseness(sway_px=0.55, sway_cell_px=45), seed=6)[0] for line, _ in pieces]
        pen = dataclasses.replace(Pen.pointed(wide), lift_px=5, lift_to=0.7, swell=0.2, dip_px=900, drain=0.4)
        page = page.ink(drawn, pen, ink=ink, seed=7, widths=[w for _, w in pieces], body=1.05)
    return page


def _star(at: tuple[float, float], reach: float, rng: np.random.Generator) -> list[np.ndarray]:
    """A star as he made it: three or four quick strokes across one another."""
    count = int(rng.integers(3, 5))
    turn = rng.uniform(0, np.pi)
    out = []
    for n in range(count):
        a = turn + np.pi * n / count + rng.normal(0, 0.13)
        way = np.array([np.cos(a), np.sin(a)]) * reach * rng.uniform(0.75, 1.2)
        way = way if way[1] > 0 else -way
        middle = np.array(at) + rng.normal(0, 0.10 * reach, 2)
        out.append(np.stack([middle - way, middle + rng.normal(0, 0.5, 2), middle + way]))
    return out


def _ring(at: tuple[float, float], rng: np.random.Generator) -> np.ndarray:
    """Jupiter as he made it: a ring drawn round once and a little more, not quite closed."""
    a = np.linspace(0, 2 * np.pi + rng.uniform(-0.25, 0.7), 40) + rng.uniform(-2.2, -1.2)
    r = RING * (1 + 0.07 * np.sin(2 * a + rng.uniform(0, 6)) + np.linspace(0, rng.uniform(-0.12, 0.12), 40))
    lean = rng.uniform(0.88, 1.1)
    return np.stack([at[0] + r * lean * np.cos(a), at[1] + r * np.sin(a)], 1)


def _looks() -> list[tuple[str, datetime, list[tuple[float, float]]]]:
    """Each night he looked: its month and day, the time, and each moon's distance and size."""
    out = []
    for line in LOOKS.split("\n"):
        if not line:
            continue
        night, after, *seen = line.split()
        month, day = map(int, night.split("-"))
        sunset = 15.8 + 1.15 * (datetime(1610, month, day) - FIRST).days / 54  # noqa: DTZ001
        when = datetime(1610, month, day) + timedelta(hours=sunset + float(after))  # noqa: DTZ001
        size = {"+": 1.32, "-": 0.72}
        out.append((night, when, [(float(s.rstrip("+-") if s[-1] in size else s), size.get(s[-1], 1.0)) for s in seen]))
    return out


def _drawings(page: Folio, moons: list[Moon]) -> Folio:
    """Galileo's nights on the left, a pencil line across from each, and a dot where it meets a thread."""
    rng = np.random.default_rng(SEED)
    rings, stars, dates, cross, meets = [], [], [], [], []
    for night, when, seen in _looks():
        y = _depth(when)
        month, day = night.split("-")
        row = y + rng.normal(0, 1.6)
        rings.append(_ring((DRAWN + rng.normal(0, 1.5), row), rng))
        for out, size in seen:
            # He measured from the planet's edge, and east is to the left.
            x = DRAWN - np.sign(out) * (RING + abs(out) * SMALL)
            stars += _star((x, row + rng.normal(0, 1.2)), 7.2 * size, rng)
        text = f"{MONTHS[month]} {int(day)}" if day == "01" or night == "01-07" else f"{int(day)}"
        dates.append(Setting(text, 30, anchor=(236 + rng.normal(0, 2.5), row + 9 + rng.normal(0, 1.2)), align="end"))
        cross.append(np.array([[THREADS - 372, y], [THREADS + 372, y]]))
        meets += [(float(np.interp(y, m.y, m.x)), y) for m in moons]
    pencil = ruled(cross, over_px=9, slack_px=0.8, seed=8)
    page = page.glaze([(0.55 * page.density(pencil, Pen.pencil(1.3), seed=9), GRAPHITE, 0.2)])
    strokes, widths = dots(np.array(meets), rng.uniform(2.5, 3.7, len(meets)), seed=10)
    page = page.ink(strokes, Pen(width_px=1, ink=0.95, ragged_px=0.5), widths=widths)
    nib = dataclasses.replace(Pen.pointed(2.3), blob=0.5, dip_px=520, drain=0.55, skip=0.35)
    page = page.ink(rings, nib, seed=11)
    page = page.ink(stars, dataclasses.replace(nib, width_px=2.5), seed=12)
    return page.letter(dates, "note", seed=13)


def _words(page: Folio) -> Folio:
    """The title, the names of the moons, the margin's notes and what the sheet shows."""
    rng = np.random.default_rng(SEED + 1)
    title = [
        Setting("Jupiter and his four moons", 74, anchor=(150, 158)),
        Setting("seen from Padua by Galileo, 7 January to 2 March 1610", 38, anchor=(154, 222)),
    ]
    heads = [
        Setting("East", 30, anchor=(DRAWN - 250, 320)),
        Setting("West", 30, anchor=(DRAWN + 250, 320), align="end"),
        Setting("East", 30, anchor=(THREADS - 345, 320)),
        Setting("West", 30, anchor=(THREADS + 345, 320), align="end"),
    ]
    # Each moon named beside its own thread, on the first night it stands clear of the rest.
    for name, spot, align in NAMED:
        heads.append(Setting(name, 31, anchor=spot, align=align))
    notes = []
    for night in NOTES | CLOUD:
        month, day = map(int, night.split("-"))
        y = _depth(datetime(1610, month, day, 17))  # noqa: DTZ001
        if night in CLOUD:
            notes.append(Setting(f"{day}", 30, anchor=(236, y + 9), align="end"))
            text = CLOUD[night].strip("“") if night != "01-09" else "cloud"
            notes.append(Setting(text, 27, anchor=(DRAWN - 60 + rng.normal(0, 24), y + 8)))
        lines = NOTES.get(night, ())
        notes += [
            Setting(line, 27, anchor=(1548 + 9 * n + rng.normal(0, 4), y + 2 + 29 * n)) for n, line in enumerate(lines)
        ]
    foot = [
        "The threads are where the moons stood hour by hour, by JPL’s ephemeris, heavier on our side of Jupiter and broken",
        "where they pass behind. The stars on the left are set out from the distances Galileo wrote down at his first look",
        "each night. On the first four nights he gave none, and they are set where the moons stood.",
    ]
    foot_words = [Setting(line, 27, anchor=(154, 3462 + 36 * n)) for n, line in enumerate(foot)]
    page = page.letter(title, "copperplate", seed=14).letter(heads, "italic", seed=15)
    return page.letter(notes, "note", seed=16).letter(foot_words, "note", seed=17)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the four moons into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `four-moons.png`.
    """
    with np.load(DATA) as file:
        data = {key: file[key] for key in file.files}
    moons, half = _moons(data)
    page = Folio.blank(SIZE, TALL, scale=size / SIZE, seed=SEED, tint="#efe3c8", laid=1.0)
    page = _threads(page, moons, half)
    page = _words(_drawings(page, moons))
    return page.aged(seed=SEED, wet=((0.93, 0.02, 420.0),)).write(out_dir / "four-moons.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
