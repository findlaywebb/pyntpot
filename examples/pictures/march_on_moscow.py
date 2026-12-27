"""The march on Moscow, after the chart Charles Joseph Minard drew in 1869.

A band as wide as the army goes east in flesh pink and comes home in black. 422,000 men crossed
the Niémen in June 1812; 10,000 crossed back. Under the road home hangs the cold it was walked in, in
degrees Réaumur.

It is a drawing on stone. The pink is a flat tint that `misfit` lets stray off its band, with crayon rubbed over
it along the way they marched, harder on some stretches than on others. The black is filled with a brush, and
`brush_marks` says where the bristles show and where the brush ran dry. The rules overshoot, and the rivers are one
nervous pen. White body colour falls on the coldest of the road home. Last, the sheet is folded in four and
left for a century and a half.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/march_on_moscow.py out/`; it writes `out/march-on-moscow.png`.
"""

import itertools
import json
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import numpy as np
from data_by_hand_kit import (
    BLACK,
    Brushing,
    Folds,
    Line,
    Plate,
    brush_marks,
    noise,
)
from minard_plate import (
    ADVANCE,
    COLD_AT,
    DEGREE,
    LARGER,
    LEFT,
    MEN_PX,
    NORTH_BACK,
    NORTH_OUT,
    POLOTZK_BACK,
    POLOTZK_OUT,
    RETREAT,
    RIVERS,
    RULE,
    TOP,
    ZERO,
    on_page,
)
from minard_words import foot, names, table_words, title
from painting_kit import paint_from_command

from pyntpot.ink import (
    Looseness,
    Pen,
    blurred,
    box_lines,
    brace,
    filled,
    hatch,
    ink_lines,
    line_distances,
    misfit,
    ramp,
    redraw_line,
    ruled,
    spatter,
    tint,
)
from pyntpot.letters import ENGRAVED, Setting

#: The picture's width in pixels, and its height.
SIZE, HEIGHT = 3400, 1760
SEED = 1869
DATA = Path(__file__).parent / "data" / "history" / "minard.json"
#: The paper, the two pinks that make the tint, and the white of the snow.
PAPER, FLESH, ROSE, SNOW = "#f1e9d8", "#e9b89e", "#cf8a70", "#f7f6f0"
#: The pencil, and the grey-blue of the cold and of a drift's shade.
GRAPHITE, COLD = "#77726c", "#7d919f"
#: Where the retreat's rows part from the corps that joined them: the rows at Bobr and at the Bérésina.
BOBR, BERESINA, LAST = 9, 11, 16
#: How full a band's own neighbourhood is where it counts as broad, and the longest side of a stretch too short to rule.
BROAD, SHORT = 0.35, 40
#: How wide the pen is that rules round the black, in pixels.
OUTLINE = 1.5


def band(
    road: Sequence[tuple[float, float]], men: Sequence[float], *, pen_px: float = 0.0
) -> list[np.ndarray]:
    """A road as wide as the men on it: a strip for each stretch, stepped where their number changes.

    Two stretches meet along the line that halves their corner, as Minard's do. A band to be ruled round is
    drawn narrower by the pen, half of whose line falls outside it on each side.
    """
    points = on_page(road)
    ways = np.diff(points, axis=0)
    ways /= np.hypot(*ways.T)[:, None]
    normals = np.stack([-ways[:, 1], ways[:, 0]], 1)
    corners = [normals[0]]
    for before, after in itertools.pairwise(normals):
        middle = before + after
        corners.append(middle * 2 / (middle @ middle))
    corners.append(normals[-1])
    strips = []
    for n in range(len(ways)):
        half = (men[n] / 1e5 * MEN_PX * LARGER - pen_px) / 2
        strips.append(
            np.array(
                [
                    points[n] + corners[n] * half,
                    points[n + 1] + corners[n + 1] * half,
                    points[n + 1] - corners[n + 1] * half,
                    points[n] - corners[n] * half,
                ]
            )
        )
    return strips


def armies() -> tuple[list[list[np.ndarray]], list[list[np.ndarray]]]:
    """The strips of each corps going, and of each coming back, as wide as the table's numbers."""
    troops = json.loads(DATA.read_text(encoding="utf-8"))["troops"]
    rows = zip(troops["direction"], troops["group"], troops["survivors"], strict=True)
    men: dict[tuple[str, int], list[int]] = {}
    for way, corps, number in rows:
        men.setdefault((way, corps), []).append(number)
    back, joined, north = men["R", 1], men["R", 2], men["R", 3]
    # From Bobr the two corps walk together; past the Bérésina the plate gives one number for both.
    home = [*back[:BOBR], *(a + b for a, b in zip(back[BOBR:BERESINA], joined[1:], strict=False))]
    home += [joined[-1], *back[BERESINA + 1 : LAST], *(n + north[0] for n in back[LAST:])]
    going = [
        band(ADVANCE, men["A", 1]),
        band(POLOTZK_OUT, men["A", 2]),
        band(NORTH_OUT, men["A", 3]),
    ]
    coming = [
        band(RETREAT, home, pen_px=OUTLINE),
        band(POLOTZK_BACK, joined),
        band(NORTH_BACK, north),
    ]
    return going, coming


def going_out(plate: Plate, going: list[list[np.ndarray]]) -> tuple[Plate, np.ndarray]:
    """The advance: a flat tint that strays off its band, and a crayon taken along the way they marched."""
    h, w = plate.shape
    k = plate.sheet.scale
    main, *corps = going
    army = filled(plate.scaled(main), w=w, h=h)
    others = filled(plate.scaled([strip for strips in corps for strip in strips]), w=w, h=h)
    cover = np.minimum(army + others, 1)
    # A narrow band strays less, or its width would no longer be its number.
    loose = misfit(army, miss_px=6.5, shift_px=(1.8, -1.6), scale=k, seed=SEED)
    loose = np.minimum(loose + misfit(others, miss_px=2.6, scale=k, seed=SEED + 1), 1)
    way, press = _marching(plate, going)
    where = line_distances(on_page(ADVANCE) * k, w=w, h=h)
    lanes, _ = brush_marks(where.off / k, where.along / k, Brushing(34, 900, 1.0), seed=SEED + 2)
    uneven = np.clip(press * (0.35 + 0.65 * lanes), 0.25, 1.5)
    rubbed = tint(np.clip(0.44 * loose * uneven, 0, 1), plate.sheet, angle=0.2, seed=SEED)
    flat = 0.33 * loose * (0.7 + 0.3 * press)
    plate = plate.paint([(flat, FLESH, 0.5), (0.46 * rubbed, ROSE, 0.4)])
    how = {"spacing_px": (13 * k, 58 * k), "length_px": 250 * k}
    strokes = hatch(np.clip(0.5 * loose * uneven**1.5, 0, 1), angle=way, **how, seed=SEED)
    side = replace(Pen.crayon(17.0), ink=0.25, vary=0.3, lift_px=90.0, lift_to=0.2)
    marks = ink_lines(strokes, side, plate.sheet, seed=SEED) * np.maximum(loose, 0.35 * cover)
    return plate.paint([(marks, ROSE, 0.4)]), cover


def _marching(plate: Plate, going: list[list[np.ndarray]]) -> tuple[np.ndarray, np.ndarray]:
    """Which way the crayon runs over each stretch, in radians, and how hard he leant on it there."""
    h, w = plate.shape
    k = plate.sheet.scale
    rng = np.random.default_rng(SEED)
    across, down, press = (np.zeros((h, w), np.float32) for _ in range(3))
    for strip in [strip for strips in going for strip in strips]:
        # A little past the stretch, so that the crayon has a way to run where it goes over the edge.
        middle = strip.mean(0)
        fresh = filled(plate.scaled([middle + (strip - middle) * 1.12]), w=w, h=h) * (press == 0)
        ahead = strip[1] + strip[2] - strip[0] - strip[3]
        angle = np.arctan2(ahead[1], ahead[0]) + rng.normal(0, 0.05)
        across += fresh * np.cos(angle)
        down += fresh * np.sin(angle)
        press += fresh * rng.uniform(0.62, 1.30)
    soft = 22 * k
    drift = 0.24 * (noise((h, w), (240 * k, 240 * k), SEED + 8) - 0.5)
    share = np.maximum(blurred((press > 0).astype(np.float32), soft), 0.05)
    return np.arctan2(blurred(down, soft), blurred(across, soft)) + drift, blurred(
        press, soft
    ) / share


def coming_home(plate: Plate, coming: list[list[np.ndarray]], pink: np.ndarray) -> Plate:
    """The retreat: a pen round it, then a full brush that wanders at the edge and runs dry."""
    h, w = plate.shape
    k = plate.sheet.scale
    main, *others = coming
    # Minard breaks off the road from Polotzk where it goes under the army's.
    under = [filled(plate.scaled(strips), w=w, h=h) * (1 - pink) for strips in others]
    cover = np.maximum.reduce([filled(plate.scaled(main), w=w, h=h), *under])
    where = line_distances(on_page(RETREAT) * k, w=w, h=h)
    thick, dry = brush_marks(where.off / k, where.along / k, Brushing(14, 380, 0.6), seed=SEED)
    # A brush does not get into a corner: the sharp ones are rounded off, and a narrow road is left alone.
    broad = blurred(cover, 9 * k) > BROAD
    laid = np.where(broad, ramp(blurred(cover, 3.2 * k), 0.38, 0.62), cover).astype(np.float32)
    laid = misfit(laid, miss_px=2.0, scale=k, seed=SEED + 11) * np.clip(
        0.70 + 0.24 * thick, 0, 0.985
    )
    tooth = noise((h, w), (2.4 * k, 3.4 * k), SEED + 13)
    laid *= 1 - 0.85 * ramp(tooth + 0.42 * dry, 1.00, 1.14)
    plate = plate.cover(laid, BLACK)
    hand = Looseness(sway_px=0.9, sway_cell_px=70, tremor_px=0.25, ends_px=5, corner_px=3)
    edges = []
    for n, strip in enumerate(main):
        if np.ptp(strip, axis=0).max() > SHORT:
            edges += redraw_line(np.concatenate([strip, strip[:1]]), hand, seed=SEED + n)
    return plate.ink(edges, replace(Pen.pointed(OUTLINE), skip=0.45), seed=SEED)


def snow(plate: Plate, degrees: np.ndarray) -> Plate:
    """Snow where the table is coldest: a breath of the cold's own blue, and white flecks falling in it."""
    h, w = plate.shape
    k = plate.sheet.scale
    x = np.arange(w)
    road = line_distances(on_page(RETREAT) * k, w=w, h=h)
    # They fall round the road from the Bérésina back to the Niémen, and nowhere else.
    left, right = (float(on_page([(at, 0)])[0, 0]) * k for at in (76, 496))
    within = ramp(x, left - 40 * k, left + 50 * k) * (1 - ramp(x, right - 60 * k, right + 40 * k))
    near = np.exp(-((road.off / (62 * k)) ** 2)) * within * ramp(_cold(plate, degrees), 13, 30)
    air = near * (0.35 + 0.65 * noise((h, w), (60 * k, 150 * k), SEED + 21))
    plate = plate.paint([(0.6 * tint(0.42 * air, plate.sheet, angle=1.1, seed=31), COLD, 0.5)])
    drops = spatter(w=w, h=h, count=620, size_px=(1.0 * k, 4.6 * k), seed=SEED, at=near**1.4)
    flecks = misfit(drops, miss_px=0.9, scale=k, seed=33)
    return plate.cover(0.94 * flecks * (0.75 + 0.25 * plate.sheet.paper), SNOW)


def _cold(plate: Plate, degrees: np.ndarray) -> np.ndarray:
    """How far below zero it was over each column of the picture, in degrees Réaumur."""
    order = np.argsort(COLD_AT)
    places = on_page([(at, 0) for at in np.asarray(COLD_AT)[order]])[:, 0]
    return np.interp(np.arange(plate.shape[1]) / plate.sheet.scale, places, -degrees[order])


def lines_of_the_table(plate: Plate, degrees: np.ndarray) -> Plate:
    """The rules, the drop from each place to its cold, and the cold itself with its little hatches."""
    frame = box_lines((LEFT, TOP - 82, LEFT + 1305 * LARGER, TOP + 594 * LARGER))
    rules = [_level(RULE), _level(RULE + 2.6), _level(ZERO, 1, 1231)]
    fine = [_level(ZERO + d * DEGREE, 355, 1235) for d in (10, 20, 30)]
    fine += [on_page([(1231, ZERO), (1231, 570)]), on_page([(67, 281), (66, ZERO + 19)])]
    fine += [on_page([(1231, ZERO + d * DEGREE), (1235, ZERO + d * DEGREE)]) for d in (5, 15, 25)]
    cold = np.stack([COLD_AT, ZERO - degrees * DEGREE], 1)
    tops = np.interp([*COLD_AT[2:]], *np.asarray(sorted(RETREAT)).T)
    fine += [
        on_page([(x, top + 3), (x, foot)]) for (x, foot), top in zip(cold[2:], tops, strict=True)
    ]
    fine += [on_page([(1231, 219), (1231, ZERO)])]
    plate = plate.ink(ruled(frame, over_px=7, slack_px=1.2, seed=1), Pen.ruling(3.0), seed=1)
    plate = plate.ink(ruled(rules, over_px=6, slack_px=1.6, seed=2), Pen.ruling(2.4), seed=2)
    plate = plate.ink(ruled(fine, over_px=5, slack_px=1.0, seed=3), Pen.ruling(1.5), seed=3)
    line = on_page(cold)
    h, w = plate.shape
    hung = np.concatenate([line, on_page([(cold[-1, 0], ZERO)])])
    under = filled(plate.scaled([hung]), w=w, h=h)
    here = np.maximum(_cold(plate, degrees), 0.5)
    deep = (np.arange(h)[:, None] / plate.sheet.scale - TOP) / LARGER - ZERO
    down = np.clip(deep / (here * DEGREE), 0, 1)
    tone = under * np.clip(0.03 + 0.66 * (here / 30) ** 1.6 * (0.30 + 0.70 * down), 0, 1)
    chill = tint(tone.astype(np.float32), plate.sheet, angle=1.2, seed=6)
    plate = plate.paint([(0.75 * chill, COLD, 0.5)])
    plate = plate.ink(
        redraw_line(line, Looseness(sway_px=0.8, ends_px=2), seed=4), Pen.ruling(3.2), seed=4
    )
    return plate.ink(_hatches(line), Pen.pointed(1.5), seed=5)


def _level(y: float, left: float = 1.0, right: float = 1304.0) -> np.ndarray:
    """A level rule across the plate, from one place on it to another."""
    return on_page([(left, y), (right, y)])


def _hatches(line: np.ndarray) -> list[np.ndarray]:
    """The short slant strokes that hang under the line of the cold, no two alike."""
    rng = np.random.default_rng(SEED)
    steps = np.hypot(*np.diff(line, axis=0).T)
    along = np.concatenate([[0], np.cumsum(steps)])
    at = np.cumsum(rng.normal(6.4, 0.9, int(along[-1] / 6.4)))
    at = at[at < along[-1]]
    feet = np.stack([np.interp(at, along, line[:, n]) for n in (0, 1)], 1)
    reach = np.stack([rng.normal(-5.5, 1.0, len(at)), rng.normal(9.5, 1.5, len(at))], 1)
    return [np.stack([a, a + b]) for a, b in zip(feet, reach, strict=True)]


def rivers(plate: Plate) -> Plate:
    """The four rivers, each one line of a pen that shakes, with a second bank here and there."""
    lines = []
    for n, course in enumerate(RIVERS):
        how = Looseness(sway_px=1.6, sway_cell_px=22, tremor_px=0.7, tremor_cell_px=7, pull_px=170)
        lines += redraw_line(on_page(course), how, seed=n)
    return plate.ink(lines, Pen.pointed(2.0), seed=6)


def scale_of_men(plate: Plate) -> Plate:
    """How wide a hundred thousand men are, going and coming, where Minard has his scale of leagues."""
    h, w = plate.shape
    left, top, wide = 2640.0, 1136.0, 150.0
    deep = MEN_PX * LARGER
    box = np.array([(left, top), (left + wide, top), (left + wide, top + deep), (left, top + deep)])
    cover = filled(plate.scaled([box]), w=w, h=h)
    plate = plate.paint(
        [(0.30 * cover, FLESH, 0.5), (0.46 * tint(0.5 * cover, plate.sheet, seed=8), ROSE, 0.4)]
    )
    side = brace((left + wide + 10, top), (left + wide + 10, top + deep), -14)
    plate = plate.ink(side, Pen.pointed(1.8), seed=8)
    word = Setting(
        "100.000 hommes", 31, (left + wide + 36, top + deep / 2 + 10), face="engraver-italic"
    )
    return plate.letter([word], ENGRAVED, seed=8)


def guides(plate: Plate) -> Plate:
    """The pencil lines the title was lettered between, never quite rubbed out."""
    lines: list[Line] = [[(200, y), (2700, y + 2)] for y in (92, 151, 180, 214)]
    lines += [on_page([(1130, 72), (1262, 71)]), on_page([(1130, 82.5), (1262, 82)])]
    return plate.ink(
        ruled(lines, over_px=60, slack_px=1.5, seed=9), Pen.pencil(1.3), GRAPHITE, seed=9
    )


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Draw the march on Moscow into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `march-on-moscow.png`.
    """
    degrees = np.asarray(
        json.loads(DATA.read_text(encoding="utf-8"))["temperatures"]["temp"], float
    )
    plate = Plate.blank(SIZE, HEIGHT, scale=size / SIZE, seed=SEED, tint=PAPER)
    going, coming = armies()
    plate = guides(plate)
    plate, pink = going_out(plate, going)
    plate = lines_of_the_table(plate, degrees)
    plate = coming_home(plate, coming, pink)
    plate = snow(plate, degrees)
    plate = rivers(plate)
    plate = scale_of_men(plate)
    plate = plate.letter([*title(), *names(), *table_words(), *foot()], ENGRAVED, seed=SEED)
    plate = plate.age(seed=SEED, folds=Folds(across=(0.5,), down=(0.5,)))
    return plate.write(out_dir / "march-on-moscow.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
