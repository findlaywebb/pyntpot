"""What is written on the comparative plate: the names and heights, the two scales, the title and the key.

`labels` sets every name; `room_for` is a soft mask of where they stand, so that a wash is thinner and the hatching stops under them.
`letter` writes them all, and rules the scales.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np
from data_by_hand_kit import Plate, in_a_line
from height_table import BRITISH, CALLED, WORLD
from history_kit import brush_line, graver, inked
from mountain_kit import Peak
from river_paint import BLACK, NAMED, TINTS, River

from pyntpot.ink import blurred, ruled
from pyntpot.letters import ENGRAVED, Setting, measure_setting

#: The row of hills whose names are under them, in the sea.
_NEAREST = 6

type Box = tuple[float, float, float, float]


def labels(peaks: Sequence[Peak], foot: float, metre: float) -> list[Setting]:
    """Each mountain's name and, under it, its height in metres."""
    places = WORLD | BRITISH
    out: list[Setting] = []
    for peak in peaks:
        dx, dy = places[peak.name].aside
        great = peak.name in WORLD
        size = 34 if great else 23
        x, y = peak.x + dx, foot - peak.high + dy
        y = foot + 30 if peak.rank == _NEAREST else y - (46 if great else 34)
        name = Setting(
            CALLED.get(peak.name, peak.name),
            size,
            anchor=(x, y),
            align="middle",
            face="engraver-italic",
        )
        tall = Setting(
            str(round(peak.high / metre)),
            0.74 * size,
            anchor=(x, y + 0.80 * size),
            align="middle",
            face="engraver-roman",
            tracking=0.04,
        )
        out += [name, tall]
    return out


def room_for(words: Sequence[Setting], plate: Plate) -> np.ndarray:
    """Where words stand, 0 to 1, soft at the edge."""
    k, (h, w) = plate.sheet.scale, plate.shape
    rings = []
    for word in words:
        wide, _ = measure_setting(word)
        x, y = word.anchor or (0.0, 0.0)
        half, up, down = wide / 2 + 7, 0.80 * word.size, 0.16 * word.size
        rings.append(
            np.array(
                [(x - half, y - up), (x + half, y - up), (x + half, y + down), (x - half, y + down)]
            )
            * k
        )
    mask = np.zeros((h, w), np.float32)
    for ring in rings:
        left, top = np.maximum(np.floor(ring.min(0)).astype(int), 0)
        right, foot = np.minimum(np.ceil(ring.max(0)).astype(int), (w, h))
        mask[top:foot, left:right] = 1
    return np.clip(blurred(mask, 5 * k), 0, 1)


def _river_names(rivers: Sequence[River], shore: float) -> list[Setting]:
    """Each river's name and length: up the left of a great one, below the source of a small one."""
    out = []
    for river in rivers:
        text = f"{CALLED.get(river.name, river.name)}  {round(river.km)}"
        end = shore + river.long
        if river.great:
            x, low, high = river.x - 24, end - 6, end - NAMED - 200
            size, align = 31, "start"
        else:
            x, low, high = river.x + 7, end + 260, end + 12
            size, align = 23, "end"
        path = np.array([(x, low), (x, high)])
        out.append(Setting(text, size, path=path, align=align, face="engraver-italic"))
    return out


def letter(
    plate: Plate, peaks: Sequence[Peak], rivers: Sequence[River], frame: Box, scale: Box
) -> Plate:
    """The plate with everything written on it; `scale` is the two seas' levels and the two scales' pixels."""
    shore, foot, metre, _ = scale
    plate, figures = _scales(plate, frame, scale)
    words = labels(peaks, foot, metre) + _river_names(rivers, shore) + figures
    plate, key = _key(plate, frame)
    return plate.letter(
        [*words, *key, *_title(frame)], dataclasses.replace(ENGRAVED, ink=BLACK), seed=5
    )


def _scales(plate: Plate, frame: Box, scale: Box) -> tuple[Plate, list[Setting]]:
    """Metres up the left-hand side and kilometres down the right, ruled and figured."""
    shore, foot, metre, kilometre = scale
    left, right = frame[0] + 102, frame[2] - 102
    fine: list[list[tuple[float, float]]] = []
    out: list[Setting] = []
    heavy = [
        [(left, foot), (left, foot - 9100 * metre)],
        [(right, shore), (right, shore + 7050 * kilometre)],
    ]
    for high in range(0, 9001, 100):
        y = foot - high * metre
        long = 24 if high % 1000 == 0 else 15 if high % 500 == 0 else 7
        fine.append([(left - long, y), (left + 1, y)])
        if high % 1000 == 0 and high:
            out.append(
                Setting(
                    str(high), 25, anchor=(left - 29, y + 8), align="end", face="engraver-roman"
                )
            )
    for far in range(0, 7001, 100):
        y = shore + far * kilometre
        long = 24 if far % 1000 == 0 else 15 if far % 500 == 0 else 7
        fine.append([(right - 1, y), (right + long, y)])
        if far % 1000 == 0 and far:
            out.append(Setting(str(far), 25, anchor=(right + 29, y + 8), face="engraver-roman"))
    for n, x in enumerate((left, right)):
        groups = [
            ([line for line in ruled(some, seed=71) if abs(line[0][0] - x) < 40], times)  # noqa: PLR2004 - this scale's
            for some, times in ((fine, 0.64), (heavy, 1.0))
        ]
        pen = dataclasses.replace(graver(2.2), lift_px=8)
        plate = plate.cover(inked(plate, groups, pen, seed=71 + n), BLACK)
    out += [
        Setting("Metres", 27, anchor=(left - 74, foot - 9100 * metre - 22), face="engraver-italic"),
        Setting(
            "Kilometres",
            27,
            anchor=(frame[2] - 30, shore + 7050 * kilometre + 34),
            align="end",
            face="engraver-italic",
        ),
    ]
    return plate, out


def _title(frame: Box) -> list[Setting]:
    """The title under the frame, in the engraver's three hands, and what the plate does and does not measure."""
    middle, foot = (frame[0] + frame[2]) / 2, frame[3]
    small = Setting(
        "The Heights of ", 60, anchor=(middle, foot + 84), align="middle", face="copperplate"
    )
    large = dataclasses.replace(small, size=62, face="engraver-roman", tracking=0.08)
    title = in_a_line(
        [
            small,
            dataclasses.replace(large, text="MOUNTAINS"),
            dataclasses.replace(small, text="  and the Lengths of "),
            dataclasses.replace(large, text="RIVERS"),
        ]
    )
    note = "Heights in metres, above the sea at the foot. Lengths in kilometres, straight down from the sea at the head. The British hills are the two rows in front. Shapes and bends are the painter's."
    return [
        *title,
        Setting(note, 28, anchor=(middle, foot + 138), align="middle", face="engraver-italic"),
    ]


def _key(plate: Plate, frame: Box) -> tuple[Plate, list[Setting]]:
    """A dab of each continent's tint with its name, at the right under the frame."""
    out: list[Setting] = []
    x, y = frame[2] - 330, frame[3] + 42
    for n, (land, tint) in enumerate(TINTS.items()):
        at = np.array([x + 168 * (n % 2), y + 34 * (n // 2)])
        dab = brush_line(
            plate, at + np.array([(0, 0), (22, -2), (44, 1)]), 19, body=0.34, seed=80 + n
        )
        plate = plate.paint([(dab, tint, 0.12)])
        out.append(Setting(land, 24, anchor=(at[0] + 56, at[1] + 7), face="engraver-italic"))
    return plate, out
