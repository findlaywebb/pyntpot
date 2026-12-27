"""The deaths about the Broad Street pump in 1854, after the map John Snow printed in 1855.

Every bar is a death from cholera, laid at the door of the house it was in, and every ring is a pump. The
wash is ours. It covers the houses that had a shorter walk to the pump in Broad Street than to any other, and
has another coat for each hundred yards less to walk. Snow drew the edge of it as a dotted line.

The streets are walked, not measured as the crow flies: `walks` goes out from a pump along the middle lines in the
file. The kerbs are the edge of all the streets at once, found by `edge_distance` after `misfit` has shaken
it, so that they join at every corner as one pen would leave them. The names are single strokes, spaced out along
their streets, and the paper is folded in eight, as the map is in the book.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/broad_street.py out/`; it writes `out/broad-street.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from block_letters import Capitals, ruled_capitals, spread
from data_by_hand_kit import BLACK, Folds, Plate, noise, turned
from painting_kit import paint_from_command
from snow_plate import (
    BOUNDARY,
    BROAD_STREET,
    FRAME,
    HANOVER_SQUARE,
    INCH,
    LARGER,
    NAMES,
    PUMP_WORDS,
    PUMPS,
    WORKHOUSE,
    WORKHOUSE_DEATHS,
    YARDS,
    on_page,
    on_plate,
)
from snow_walks import DATA, Streets, walks

from pyntpot.ink import (
    Pen,
    WashOptions,
    blurred,
    box_lines,
    dashes,
    edge_distance,
    filled,
    misfit,
    ramp,
    resized,
    ruled,
    wash,
)
from pyntpot.letters import ENGRAVED, Setting

#: The picture's width in pixels, and its height.
SIZE, HEIGHT = 3200, 3150
SEED = 1854
#: The paper, and the four coats of the wash, the widest first.
PAPER = "#efe8d8"
COATS = ("#d5a48d", "#c78a72", "#b7705a", "#a55c48")
#: How far there is to walk where each coat but the widest ends, in yards.
WALKS = (300, 200, 100)
#: A death's bar, long and thick, and how near the next one in a pile is, in inches of the map.
BAR, PILED = (0.112, 0.026), 0.05
#: A pile lies square to its street if it is within this of it, as a cosine.
SQUARE = 0.8
#: How near its edge a pixel is on it, and how far apart the dots along it are, in pixels.
NEAR, DOTS = 0.8, 11.5
#: Half the width of the widest slit between two streets that is closed, in pixels.
SLIT = 3.0
#: How much of the ground about it a closed slit fills at least, and a corner never does.
CORNER = 0.09
#: The five deaths in the workhouse, which the file has in the lane beside it.
IN_THE_LANE = (11.60, 13.55, 11.80, 13.68)


def colour(plate: Plate, streets: Streets) -> tuple[Plate, list[np.ndarray]]:
    """The wash, a coat for each hundred yards, and the dots along the edge of the widest."""
    h, w = plate.shape
    left, top, right, foot = FRAME
    x, y = np.arange(left, right + 1, 5.0), np.arange(top, foot + 1, 5.0)
    grid = np.stack(np.meshgrid(x, y), -1).reshape(-1, 2)
    ours, others = (field.reshape(len(y), len(x)) for field in walks(streets, grid))
    corner, across = on_page([(left, top)])[0], 5.0 * LARGER * plate.sheet.scale
    x0, y0 = (round(float(c) * plate.sheet.scale) for c in corner)
    wide, tall = round(len(x) * across), round(len(y) * across)
    layers, covers = [], []
    for n, field in enumerate(
        [others - ours, *(np.minimum(others - ours, far - ours) for far in WALKS)]
    ):
        inside = np.zeros((h, w), np.float32)
        big = resized(np.clip(field, -60, 60).astype(np.float32), w=wide, h=tall)
        inside[y0 : y0 + tall, x0 : x0 + wide] = ramp(big, -1.0, 1.0)[: h - y0, : w - x0]
        covers.append(inside)
        loose = misfit(inside, miss_px=4.0, scale=plate.sheet.scale, seed=SEED + n)
        drift = 0.72 + 0.56 * noise((h, w), (420 * plate.sheet.scale, 520 * plate.sheet.scale), n)
        how = WashOptions(rim_px=8.0, uneven=0.35, gran=0.34, wobble=4.5)
        laid = wash(loose, plate.sheet, body=0.17 * drift, pool=0.21 * drift, options=how)
        layers.append((laid, COATS[n], 0.75))
    return plate.paint(layers), _dotted(covers[0], plate.sheet.scale)


def _dotted(inside: np.ndarray, k: float) -> list[np.ndarray]:
    """Round dots at even steps along the edge of a shape, in full-size pixels."""
    rows, columns = np.nonzero(np.abs(edge_distance(inside)) < NEAR)
    left = np.stack([columns, rows], 1) / k
    here, dots = left[0], []
    turn = np.linspace(0, 2 * np.pi, 9)[:-1]
    rng = np.random.default_rng(SEED)
    while len(left):
        size = rng.normal(2.1, 0.25)
        dots.append(here + size * np.stack([np.cos(turn), np.sin(turn)], 1) + rng.normal(0, 0.4, 2))
        away = np.hypot(*(left - here).T)
        left, away = left[away > DOTS], away[away > DOTS]
        if len(left):
            here = left[np.argmin(away)]
    return dots


def kerbs(plate: Plate, streets: Streets) -> Plate:
    """Both sides of every street in one thin line, thicker and thinner as the pen went."""
    h, w = plate.shape
    k = plate.sheet.scale
    paved = filled(plate.scaled([on_page(piece) for piece in streets.paved()]), w=w, h=h)
    # Two streets that meet leave a slit between them, which would be ruled as a spur. The same step fills a little
    # of every corner, which is given back.
    wider = (edge_distance(paved) > -SLIT * k).astype(np.float32)
    filled_in = (edge_distance(wider) > SLIT * k) & (paved < NEAR)
    slits = filled_in & (blurred(filled_in.astype(np.float32), SLIT * k) > CORNER)
    paved = np.maximum(paved, slits.astype(np.float32))
    left, top, right, foot = (round(float(v) * k) for v in on_page([FRAME[:2], FRAME[2:]]).ravel())
    away = np.abs(edge_distance(misfit(paved, miss_px=1.6, scale=k, seed=SEED)))
    press = noise((h, w), (30 * k, 30 * k), SEED) * 0.6 + noise((h, w), (240 * k, 240 * k), 5) * 0.4
    half = k * (0.55 + 0.55 * press)
    line = np.clip(half - away + 0.5, 0, 1) * np.clip(0.42 + 0.75 * press, 0, 0.95)
    inside = np.zeros((h, w), np.float32)
    inside[top:foot, left:right] = 1
    plate = plate.cover(line.astype(np.float32) * inside, BLACK)
    yards = [on_page(WORKHOUSE), on_page(HANOVER_SQUARE)]
    return plate.ink(
        ruled(yards, over_px=2, slack_px=0.8, seed=2),
        dataclasses.replace(Pen.ruling(1.4), skip=0.1),
        seed=2,
    )


def deaths(streets: Streets) -> list[np.ndarray]:
    """A bar for each death on the scan, as long as the street it stands along, piled back from the kerb."""
    places = np.load(DATA)["death"].astype(float)
    left, low, right, high = IN_THE_LANE
    moved = (places[:, 0] > left) & (places[:, 0] < right)
    moved &= (places[:, 1] > low) & (places[:, 1] < high)
    at = on_plate(places)
    starts = np.concatenate([line[:-1] for line in streets.lines])
    ways = np.concatenate([np.diff(line, axis=0) for line in streets.lines])
    long = np.maximum(np.hypot(*ways.T), 1e-6)
    ways = ways / long[:, None]
    rng = np.random.default_rng(SEED)
    streetwise = []
    for place in at:
        off = place - starts
        along = np.clip((off * ways).sum(1), 0, long)
        way = ways[np.argmin(np.hypot(*(off - along[:, None] * ways).T))]
        streetwise.append(way)
    bars = [np.empty(0)] * len(at)
    for pile in _piles(at):
        way = streetwise[pile[0]]
        middle = at[pile].mean(axis=0)
        if len(pile) > 1:
            back = np.linalg.svd(at[pile] - middle)[2][0]
            across = np.array([-back[1], back[0]])
            if abs(across @ way) < SQUARE:
                way = across
            # The file's places wander by a bar's thickness. He piled his straight, a hair apart.
            back = np.array([-way[1], way[0]])
            deep = (at[pile] - middle) @ back
            even = np.linspace(deep.min(), deep.max(), len(pile))[np.argsort(np.argsort(deep))]
            places = middle + (0.3 * deep + 0.7 * even)[:, None] * back
            places += 0.25 * ((at[pile] - middle) @ way)[:, None] * way
        else:
            places = at[pile]
        for which, place in zip(pile, places, strict=True):
            bars[which] = _bar(place, way, rng)
    # Snow drew these five inside the house, one behind another.
    middle, way = np.array(WORKHOUSE_DEATHS, float), np.array([0.38, -0.925])
    for n, which in enumerate(np.flatnonzero(moved)):
        bars[which] = _bar(middle + np.array([0.925, 0.38]) * (n - 2) * 3.3, way, rng)
    return bars


def _piles(at: np.ndarray) -> list[np.ndarray]:
    """Which deaths are piled together: each one's places in the list."""
    left, piles = set(range(len(at))), []
    while left:
        pile, new = set(), {min(left)}
        while new:
            pile |= new
            near = np.hypot(*(at[:, None] - at[sorted(new)]).T).min(axis=0) < PILED * INCH
            new = set(np.flatnonzero(near).tolist()) - pile
        left -= pile
        piles.append(np.array(sorted(pile)))
    return piles


def _bar(place: np.ndarray, way: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """One short thick stroke of the pen, never quite square."""
    long, thick = (v * INCH / 2 for v in BAR)
    side = np.array([-way[1], way[0]])
    a, b = way * long * rng.normal(1, 0.05), side * thick * rng.normal(1, 0.08)
    corners = np.stack([-a - b, a - b, a + b, -a + b])
    return place + corners + rng.normal(0, 0.16, (4, 2))


def names(plate: Plate) -> Plate:
    """The names of the streets, their letters spread from one end to the other."""
    for high, pen in ((3.4, 1.15), (4.5, 1.3), (5.8, 1.5), (7.0, 1.7)):
        strokes = []
        for n, (text, tall, line) in enumerate(NAMES):
            if tall != high:
                continue
            path = on_page(line)
            how = Capitals(high=1.12 * high * LARGER, pen=pen, rounding=0.36, unsure=0.02)
            span = float(np.hypot(*np.diff(path, axis=0).T).sum()) + 0.6 * how.high
            how = spread(text, how, span)
            strokes += ruled_capitals(text, how, _under(path, how.high), align="middle", seed=n)
        plate = plate.ink(
            strokes, dataclasses.replace(Pen.pointed(pen), skip=0.05), seed=round(high)
        )
    return plate


def _under(path: np.ndarray, high: float) -> np.ndarray:
    """The line the letters stand on, half their height under the one through their middles, and longer."""
    ways = np.gradient(path, axis=0)
    ways /= np.hypot(*ways.T)[:, None]
    path = path + np.stack([-ways[:, 1], ways[:, 0]], 1) * high / 2
    return np.concatenate([path[:1] - ways[:1] * 90, path, path[-1:] + ways[-1:] * 90])


def pumps(plate: Plate) -> Plate:
    """A dot in a ring for each pump, with its word beside it."""
    turn = np.linspace(0, 2 * np.pi, 25)
    rings, dots, words = [], [], []
    for n, (x, y) in enumerate(PUMPS):
        middle = on_page([(x, y)])[0]
        big = 1.35 if n == BROAD_STREET else 1.0
        circle = np.stack([np.cos(turn), np.sin(turn)], 1)
        rings.append(middle + 9.0 * big * circle)
        dots.append(middle + 5.6 * big * circle)
        dx, dy, reads = PUMP_WORDS[n]
        at = on_page([(x + dx, y + dy + 2.6)])[0]
        word = Setting("PUMP", 19, (float(at[0]), float(at[1])), face="engraver-roman")
        word = dataclasses.replace(word, tracking=0.12)
        if reads:
            x_off, y_off = np.cos(np.radians(reads)), np.sin(np.radians(reads))
            half = 1.6 * word.size
            at = (float(at[0] + half * x_off), float(at[1] + half * y_off))
            word = turned(dataclasses.replace(word, anchor=at), reads)
        # Struck twice, a hair apart, for the weight of a fat face.
        words += [word, _shifted(word, 0.9)]
    h, w = plate.shape
    plate = plate.cover(filled(plate.scaled(dots), w=w, h=h), BLACK)
    return plate.ink(rings, Pen.pointed(2.0), seed=8).letter(words, ENGRAVED, seed=8)


def _shifted(word: Setting, by: float) -> Setting:
    if word.anchor is None:
        return dataclasses.replace(word, path=np.asarray(word.path) + np.array([by, 0.2]))
    return dataclasses.replace(word, anchor=(word.anchor[0] + by, word.anchor[1] + 0.2))


def foot(plate: Plate, streets: Streets, bars: list[np.ndarray]) -> Plate:
    """The title, whose map it is after, what the marks mean, and a scale."""
    left, y = float(on_page([FRAME[:2]])[0, 0]), float(on_page([FRAME[2:]])[0, 1])
    ours, others = walks(streets, np.array([bar.mean(axis=0) for bar in bars]))
    within = int((ours < others).sum())
    roman, italic = "engraver-roman", "engraver-italic"
    title = Setting("Deaths from Cholera about Broad Street, 1854", 62, (left, y + 92), face=roman)
    lines = (
        "After the map in John Snow, On the Mode of Communication of Cholera, 1855. Each bar is a death.",
        f"Inside the dotted line the Broad Street pump is the nearest on foot: {within} of the {len(ours)} deaths are there.",
        "The wash is ours, with another coat at 300, 200 and 100 yards from that pump, by the streets. 100 yards are 91 metres.",
    )
    words = [dataclasses.replace(title, small_caps=True, tracking=0.05)]
    words += [Setting(t, 33, (left, y + 142 + 42 * n), face=italic) for n, t in enumerate(lines)]
    long = 200 / YARDS * INCH * LARGER
    x, level = float(on_page([FRAME[2:]])[0, 0]) - long, y + 150
    rule = [[(x, level), (x + long, level)], [(x, level + 7), (x + long, level + 7)]]
    rule += [
        [(x + part * long, level - 13), (x + part * long, level + 7)] for part in (0, 0.25, 0.5, 1)
    ]
    plate = plate.ink(
        ruled(rule, over_px=2, slack_px=0.8, seed=4),
        dataclasses.replace(Pen.ruling(2.0), skip=0.1),
        seed=4,
    )
    marks = (("0", 0.0), ("50", 0.25), ("100", 0.5), ("200 yards", 1.0))
    words += [
        Setting(
            t,
            29,
            (x + part * long, level - 24),
            align="end" if part == 1 else "middle",
            face=italic,
        )
        for t, part in marks
    ]
    return plate.letter(words, ENGRAVED, seed=SEED)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Draw the deaths about Broad Street into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `broad-street.png`.
    """
    plate = Plate.blank(SIZE, HEIGHT, scale=size / SIZE, seed=SEED, tint=PAPER)
    h, w = plate.shape
    k = plate.sheet.scale
    streets = Streets.read()
    plate, dots = colour(plate, streets)
    plate = kerbs(plate, streets)
    bars = deaths(streets)
    dead = filled(plate.scaled([on_page(bar) for bar in bars]), w=w, h=h)
    dotted = filled(plate.scaled(dots), w=w, h=h)
    plate = plate.cover(0.97 * misfit(dead, miss_px=0.7, scale=k, seed=3), BLACK)
    plate = plate.cover(0.85 * dotted, BLACK)
    parish = dashes([on_page(BOUNDARY)], pattern_px=(20, 7, 3, 7), vary=0.1, seed=4)
    plate = plate.ink(parish, dataclasses.replace(Pen.ruling(2.3), skip=0.1), seed=4)
    plate = pumps(names(plate))
    corners = tuple(float(v) for v in on_page([FRAME[:2], FRAME[2:]]).ravel())
    for grow, pen in ((0, 1.6), (9, 9.0), (18, 1.6)):
        box = (corners[0] - grow, corners[1] - grow, corners[2] + grow, corners[3] + grow)
        plate = plate.ink(
            ruled(box_lines(box), over_px=1, slack_px=0.8, seed=grow),
            dataclasses.replace(Pen.ruling(pen), skip=0.1),
        )
    plate = foot(plate, streets, bars)
    folds = Folds(across=(0.24, 0.49, 0.75), down=(0.5,))
    return plate.age(seed=SEED, folds=folds).write(out_dir / "broad-street.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
