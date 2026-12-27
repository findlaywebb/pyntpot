"""Jupiter's four moons for eight weeks of 1610, as threads down a sheet, and what Galileo drew of them.

Time runs down the sheet. The two brown lines are the sides of Jupiter, and each moon is a thread that
swings from one side of it to the other, drawn where the moon stood hour by hour. The threads pass
over and under one another as the moons did: a thread is broken where it goes behind another or behind
the planet, and it is drawn heavier the nearer the moon was to us. Which is nearer is worked out from
the way each moves, since one that goes west is on our side of Jupiter.

On the left, east to the left as Galileo drew it, is each night's first look: Jupiter as a ring and
every moon he saw as a star, set out from the distances he wrote down. On his first four nights
he gave no distances, and his stars are set where the moons stood. On the right are words of his. At the head one night
is drawn at six times the size.

The places are JPL's and the words Galileo's; `astronomy.toml` says where both are. It takes
`size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/four_moons.py out/`; it writes `out/four-moons.png`.
"""

import dataclasses
import itertools
import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from galileo_nights import CLOUD, LOOKS, NOTES
from observatory_kit import POOLED_INK, THIN_INK, Folio, dots
from painting_kit import paint_from_command

from pyntpot.ink import Looseness, Pen, WashOptions, filled, misfit, ramp, redraw_line, ruled, wash
from pyntpot.letters import Align, Setting, paragraph

#: The picture's width and height in pixels.
SIZE, TALL = 2100, 3600
SEED = 1610
DATA = Path(__file__).parent / "data" / "astronomy" / "jupiter-1610.npz"
#: The first midnight and the last, and where they lie on the sheet.
FIRST, LAST, TOP, FOOT = datetime(1610, 1, 7), datetime(1610, 3, 3), 540, 3376  # noqa: DTZ001
#: The middle of the threads and of the drawings, and pixels to an arcminute in each.
THREADS, DRAWN, WIDE, SMALL = 1168, 548, 34.0, 17.0
#: The radius of Jupiter in the drawings, where he drew it larger than its scale.
RING = 11.0
#: How far either side of a crossing the thread behind is broken.
BREAK = 6.5
#: Each moon's two inks, thin and pooled, and its pen's width.
MOONS = {
    "Io": (("#c4603f", "#8e2c1c"), 2.7),
    "Europa": (("#5d7f96", "#233f58"), 2.8),
    "Ganymede": (("#a87b45", "#6b4320"), 3.7),
    "Callisto": ((THIN_INK, POOLED_INK), 4.6),
}
#: The night drawn large at the head, where it is, and how many times the threads' size.
LARGE, LARGE_AT, TIMES = "01-13", (1452.0, 210.0), 6.0
#: Where each moon is named, beside its own thread.
NAMED: list[tuple[str, tuple[float, float], Align]] = [
    ("Callisto", (816, 620), "end"),
    ("Ganymede", (1386, 616), "start"),
    ("Europa", (1052, 534), "end"),
    ("Io", (1240, 534), "start"),
]
#: Jupiter's belts: how far down the disc each is, how deep, and how dark. South is at the foot.
BELTS = ((-0.62, 0.05, 0.22), (-0.24, 0.10, 0.55), (0.21, 0.13, 0.62), (0.56, 0.05, 0.26))
FOOT_WORDS = (
    "The threads are where the moons stood hour by hour, from a modern ephemeris: heavier on our side of Jupiter, and broken where they pass "
    "behind. The left column is drawn from the distances Galileo wrote down at his first look each night, and not copied from his sketches; on the "
    "first four nights he gave none, and the stars are set where the moons stood. At the head, one night at six times the size. His glass did not show the belts."
)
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


def _pieces(
    moon: Moon, others: list[Moon], half: np.ndarray
) -> list[tuple[np.ndarray, np.ndarray]]:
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
    for a, b in itertools.pairwise(cuts):
        if shown[a:b].all() and b - a > 3:  # noqa: PLR2004
            widths = 0.86 + 0.36 * near[a : b + 1] / np.abs(near).max()
            out.append((np.stack([x[a : b + 1], y[a : b + 1]], 1), widths))
    return out


def _threads(page: Folio, moons: list[Moon], half: np.ndarray) -> Folio:
    """Jupiter's two sides and the four threads."""
    y = moons[0].y
    sides = [np.stack([THREADS + s * half, y], 1) for s in (-1, 1)]
    k = page.sheet.scale
    band = filled([np.concatenate([sides[0], sides[1][::-1]]) * k], w=page.sheet.w, h=page.sheet.h)
    # The planet's own colour, brushed down the sheet: loaded, spent and loaded again, and off its lines in places.
    band = misfit(band, miss_px=5.5, scale=k, seed=3)
    spent = 0.35 + 1.0 * page.noise((330, 60), 5) + 0.45 * (page.noise((46, 9), 6) - 0.5)
    body = 0.34 * np.clip(spent * (0.8 + 0.4 * page.noise((14, 30), 7)), 0.15, 1.5)
    laid = wash(
        band, page.sheet, body=body, pool=0.22, options=WashOptions(rim_px=5, gran=0.3, uneven=0.3)
    )
    page = page.glaze(
        [(laid, "#c08a45", 0.15), (0.35 * laid * page.noise((90, 40), 8), "#8a4b2a", 0.1)]
    )
    loose = Looseness(sway_px=0.7, sway_cell_px=120, pull_px=620, pull_gap_px=3)
    limbs = [s for side in sides for s in redraw_line(side[::6], loose, seed=4)]
    page = page.ink(limbs, Pen.pointed(1.7), seed=5, body=0.8)
    for moon in sorted(moons, key=lambda m: list(MOONS).index(m.name)):
        ink, wide = MOONS[moon.name]
        pieces = _pieces(moon, [m for m in moons if m is not moon], half)
        drawn = [
            redraw_line(line[::3], Looseness(sway_px=0.55, sway_cell_px=45), seed=6)[0]
            for line, _ in pieces
        ]
        pen = dataclasses.replace(
            Pen.pointed(wide), lift_px=5, lift_to=0.7, swell=0.2, dip_px=900, drain=0.4
        )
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
    r = RING * (
        1 + 0.09 * np.sin(2 * a + rng.uniform(0, 6)) + np.linspace(0, rng.uniform(-0.12, 0.12), 40)
    )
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
        out.append(
            (
                night,
                when,
                [
                    (float(s.rstrip("+-") if s[-1] in size else s), size.get(s[-1], 1.0))
                    for s in seen
                ],
            )
        )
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
            stars += _star((x, row + rng.normal(0, 1.2)), 9.5 * size, rng)
        text = f"{MONTHS[month]} {int(day)}" if day == "01" or night == "01-07" else f"{int(day)}"
        dates.append(
            Setting(
                text,
                50,
                anchor=(236 + rng.normal(0, 2.5), row + 9 + rng.normal(0, 1.2)),
                align="end",
            )
        )
        cross.append(np.array([[THREADS - 372, y], [THREADS + 372, y]]))
        meets += [(float(np.interp(y, m.y, m.x)), y) for m in moons]
    page = page.pencil(ruled(cross, over_px=9, slack_px=0.8, seed=8), strength=0.34, seed=9)
    strokes, widths = dots(np.array(meets), np.exp(rng.normal(0.95, 0.2, len(meets))), seed=10)
    page = page.ink(strokes, Pen(width_px=1, ink=0.95, ragged_px=0.5), widths=widths)
    nib = dataclasses.replace(Pen.pointed(2.3), blob=0.5, dip_px=520, drain=0.55, skip=0.35)
    page = page.ink(rings, nib, seed=11)
    page = page.ink(stars, dataclasses.replace(nib, width_px=1.8, lift_px=4), seed=12)
    return page.letter(dates, "quick", seed=13)


def _large(page: Folio, data: dict[str, np.ndarray]) -> tuple[Folio, list[Setting]]:
    """One night at six times the size: the planet with its belts, its four moons, and their names."""
    when = next(when for night, when, _ in _looks() if night == LARGE)
    hour = (when - datetime.fromisoformat(str(data["time"][0]))).total_seconds() / 3600
    hours, days = np.arange(len(data["time"])), np.arange(len(data["day"]))
    half = float(np.interp(hour / 24, days, data["jupiter_diameter_arcsec"])) / 120 * WIDE * TIMES
    turn = -math.radians(float(np.interp(hour / 24, days, data["jupiter_pole_angle_deg"])))
    k, (cx, cy) = page.sheet.scale, LARGE_AT
    a = np.linspace(0, 2 * np.pi, 180)

    def tilted(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        """Points across and down the planet, turned with its pole and put on the sheet."""
        return np.stack(
            [cx + u * np.cos(turn) - v * np.sin(turn), cy + u * np.sin(turn) + v * np.cos(turn)], 1
        )

    flat = 0.935 * half
    disc = filled([tilted(half * np.cos(a), flat * np.sin(a)) * k], w=page.sheet.w, h=page.sheet.h)
    x, y = page.grid()
    down = (-(x - cx) * np.sin(turn) + (y - cy) * np.cos(turn)) / flat
    down += 0.10 * (page.noise((14, 40), 80) - 0.5) + 0.06 * (page.noise((4, 13), 86) - 0.5)
    belts = sum(deep * ramp(1.15 - np.abs(down - at) / wide, 0.0, 0.3) for at, wide, deep in BELTS)
    away = np.hypot(x - cx, (y - cy) / 0.935) / half
    cover = misfit(disc, miss_px=3, scale=k, seed=81)
    limb = np.clip(away, 0, 1) ** 5
    brushed = 0.45 + 0.7 * page.noise((7, 46), 82) + 0.5 * page.noise((3, 9), 87)
    page = page.glaze(
        [
            (wash(cover, page.sheet, body=0.26 * brushed, pool=0.12), "#c99a55", 0.15),
            (wash(cover * belts, page.sheet, body=0.95 * brushed, pool=0.3), "#8c4a2b", 0.1),
            (0.14 * cover * limb * brushed, "#5b4030", 0.1),
        ]
    )
    lines = []
    for n, at in enumerate(np.linspace(-0.86, 0.90, 26)):
        # Short strokes along the belts and round the shaded side, as an engraver would follow the ball.
        reach = math.sqrt(1 - at**2)
        dark = max(deep * math.exp(-(((at - middle) / wide) ** 4)) for middle, wide, deep in BELTS)
        start = 0.55 - 1.45 * min(dark, 0.6) + 0.12 * math.sin(2.3 * n)
        u = np.linspace(start, 0.985, 12) * reach
        lines.append(tilted(half * u, flat * (at + 0.03 * (1 - (u / reach) ** 2))))
    fine = dataclasses.replace(Pen.pointed(1.3), lift_px=18, lift_to=0.3)
    page = page.ink(
        [redraw_line(s, Looseness(sway_px=0.5, sway_cell_px=30), seed=83)[0] for s in lines],
        fine,
        body=0.7,
        seed=83,
    )
    edge = tilted(half * np.cos(a - 2), flat * np.sin(a - 2))
    page = page.ink(
        redraw_line(edge, Looseness(sway_px=0.8, sway_cell_px=50, ends_px=9), seed=84),
        Pen.pointed(2.4),
        seed=84,
    )
    rng = np.random.default_rng(SEED + 2)
    stars: list[np.ndarray] = []
    words: list[Setting] = []
    for name, east, north in zip(
        data["moon"], data["east_arcsec"], data["north_arcsec"], strict=True
    ):
        out, up = (float(np.interp(hour, hours, v)) / 60 * WIDE * TIMES for v in (east, north))
        stars += _star((cx - out, cy - up), 17, rng)
        words.append(Setting(str(name), 40, anchor=(cx - out, cy - up + 62), align="middle"))
    page = page.ink(stars, dataclasses.replace(Pen.pointed(2.9), dip_px=420, drain=0.5), seed=85)
    words.append(Setting("13 January,", 48, anchor=(cx - 410, cy + 92)))
    words.append(Setting("the first night he saw four", 48, anchor=(cx - 384, cy + 136)))
    return page, words


def _words(page: Folio, large: list[Setting]) -> Folio:
    """The title, the names of the moons, the margin's notes and what the sheet shows."""
    rng = np.random.default_rng(SEED + 1)
    title = [
        Setting("Jupiter and his four moons", 80, anchor=(150, 180)),
        Setting("seen from Padua by Galileo,", 42, anchor=(154, 250)),
        Setting("7 January to 2 March 1610", 42, anchor=(214, 304)),
    ]
    heads = [
        Setting("East", 38, anchor=(DRAWN - 236, 486)),
        Setting("West", 38, anchor=(DRAWN + 236, 486), align="end"),
        Setting("East", 38, anchor=(THREADS - 368, 486)),
        Setting("West", 38, anchor=(THREADS + 368, 486), align="end"),
    ]
    # Each moon is named beside its own thread, where it stands clear of the rest.
    heads += [Setting(name, 40, anchor=spot, align=align) for name, spot, align in NAMED]
    notes, last = [], 0.0
    for night in sorted(NOTES | CLOUD):
        month, day = map(int, night.split("-"))
        y = _depth(datetime(1610, month, day, 17))  # noqa: DTZ001
        if night in CLOUD:
            notes.append(Setting(f"{day}", 50, anchor=(236, y + 9), align="end"))
            notes.append(Setting(CLOUD[night], 46, anchor=(DRAWN - 60 + rng.normal(0, 24), y + 8)))
        if night in NOTES:
            # A note goes beside its night, or under the last one where that is still in the way.
            y = max(y + 8, last + 56)
            pattern = Setting(
                NOTES[night], 47, anchor=(1572 + rng.normal(0, 4), y), face="quick-cursive"
            )
            rows = paragraph(pattern, 440, leading=0.76)
            last = y + 0.76 * 47 * (len(rows) - 1)
            notes += rows
    said = Setting(FOOT_WORDS, 47, anchor=(154, 3456), face="quick-cursive")
    page = page.letter(title, "copperplate", seed=14).letter(heads, "copperplate", seed=15)
    return page.letter([*large, *notes, *paragraph(said, 1790, leading=0.86)], "quick", seed=16)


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
    page, large = _large(_drawings(page, moons), data)
    page = _words(page, large)
    return page.aged(seed=SEED, wet=((0.93, 0.02, 420.0),)).write(out_dir / "four-moons.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
