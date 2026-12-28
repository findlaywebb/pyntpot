"""The lettering of `people_in_circles.py`: its title and key, and a name for every disc that has room for one, or room beside it.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np

from pyntpot import charts
from pyntpot.ink import Box
from pyntpot.letters import Setting, measure_setting, paragraph

ROMAN, ITALIC, SCRIPT = "engraver-roman", "engraver-italic", "copperplate"

TITLE = (
    ("The People", 84.0, SCRIPT, 0.0),
    ("of the World", 84.0, SCRIPT, 92.0),
    ("IN EVERY COUNTRY", 26.0, ROMAN, 66.0),
    ("in the years", 28.0, ITALIC, 46.0),
    ("1950 AND 2025", 36.0, ROMAN, 52.0),
)
SENTENCE = "Where one person lived in 1950, more than three live now, and in Africa nearly seven."
TOLD = (
    "Each circle has the size of a country's people in 2025, and stands as near its place on the map as the others let it. The "
    "dark circle within it has the size of its people in 1950: where it nearly fills the other, few have been added.\n"
    "The figures are millions: for 1950 in the dark circle, for 2025 in the pale one. Those of 2025 are a forecast from 2023. The "
    "borders are today's. A country of under half a million people has no circle."
)
CREDIT = "Data: United Nations, World Population Prospects 2024, CC BY 3.0 IGO."
IMPRINT = (
    "In the manner of William Playfair's Statistical Breviary, 1801. Painted with pyntpot, 2026."
)

#: The smallest type for a name, and the largest, in full-size pixels.
_LEAST, _MOST = 15.5, 30.0
#: How large a circle has its name in capitals, and a figure, by its radius.
_LARGE = 62.0
#: How far off its circle a name may stand, and how near one of the lines to them may come to another, in full-size pixels.
_LONGEST_LEAD, _LEAD_ROOM = 110, 12.0


@dataclasses.dataclass(frozen=True)
class Circle:
    """A country as two circles about one middle: its people at two dates."""

    name: str
    middle: np.ndarray
    now: float
    before: float
    people_now: float
    people_before: float


def lettered(circles: Sequence[Circle], also: Sequence[Box]) -> charts.Drawn:
    """The names, in the circles or beside them, and the figures of those with room for them.

    A name goes in its circle when it fits there in type that can be read; else beside it, where no other circle, name or box
    of `also` is; else a little way off on bare paper, with a fine line to its circle; else it is left out.
    """
    words: list[Setting] = []
    taken = [np.array(box) for box in also]
    left = []
    for circle in sorted(circles, key=lambda each: -each.now):
        rows = _within(circle)
        if rows:
            words += rows
        else:
            left.append(circle)
    middles, radii = (
        np.array([each.middle for each in circles]),
        np.array([each.now for each in circles]),
    )
    far = []
    for circle in left:
        word = _beside(circle, middles, radii, taken)
        if word is None:
            far.append(circle)
        else:
            words.append(word)
            taken.append(_box_of(word))
    leads: list[np.ndarray] = []
    for circle in far:
        led = _led(circle, middles, radii, taken, leads)
        if led is not None:
            words.append(led[0])
            leads.append(led[1])
            taken.append(_box_of(led[0]))
    return charts.Drawn(lines=[charts.Inked(leads, "hair", "exact")], words=words)


def _within(circle: Circle) -> list[Setting]:
    """A name in its circle, in capitals in a large one, and the figures that have room: 1950's in the dark, 2025's in the pale."""
    x, y = circle.middle
    kinds = [(circle.name, ITALIC, 0.0)]
    if circle.now > _LARGE:
        kinds.insert(0, (circle.name.upper(), ROMAN, 0.08))
    for name, face, wide in kinds:
        rows = name.split(" ")
        pattern = Setting("", 20.0, anchor=(0.0, 0.0), face=face, tracking=wide)
        longest = max(measure_setting(dataclasses.replace(pattern, text=row))[0] for row in rows)
        size = min(20.0 * 1.68 * circle.now / longest, circle.now / (1.1 + 0.5 * len(rows)), _MOST)
        if size >= (_LEAST if face == ITALIC else 1.2 * _LEAST):
            break
    else:
        return []
    before, now = (f"{people / 1e6:,.0f}" for people in (circle.people_before, circle.people_now))
    if circle.before > 1.3 * size and circle.now > 1.4 * _LARGE:
        rows.append(before)
    out = _stacked([(row, size) for row in rows], (x, y), face, wide)
    high, pale = min(size, 24.0), circle.now - circle.before
    low = y + max(circle.before + pale / 2, 0.6 * size * len(rows) + 0.7 * high)
    if circle.now > _LARGE and pale > 1.3 * high and low + 0.55 * high < y + circle.now:
        out.append(Setting(now, high, anchor=(x, low + 0.36 * high), align="middle", face=ROMAN))
    return out


def _stacked(
    rows: Sequence[tuple[str, float]], at: tuple[float, float], face: str, wide: float
) -> list[Setting]:
    """Rows of words about a middle."""
    x, y = at
    high = 1.12 * rows[0][1]
    top = y - high * (len(rows) - 1) / 2 + 0.36 * rows[0][1]
    return [
        Setting(
            text,
            size,
            anchor=(x, top + high * n),
            align="middle",
            face=ROMAN if text[0].isdigit() else face,
            tracking=0.0 if text[0].isdigit() else wide,
        )
        for n, (text, size) in enumerate(rows)
    ]


def _beside(
    circle: Circle, middles: np.ndarray, radii: np.ndarray, taken: Sequence[np.ndarray]
) -> Setting | None:
    """The name beside its circle, on the first side with room for it."""
    x, y = circle.middle
    off = circle.now + 9
    pattern = Setting(circle.name, 20.0, anchor=(0.0, 0.0), face=ITALIC)
    for place, align in (
        ((x + off, y + 6), "start"),
        ((x - off, y + 6), "end"),
        ((x, y - off), "middle"),
        # A pixel more than its room: just enough would be decided by a last bit, which differs from machine to machine.
        ((x, y + off + 13), "middle"),
    ):
        word = dataclasses.replace(pattern, anchor=place, align=align)
        if _clear(word, middles, radii + 3, taken):
            return word
    return None


def _led(
    circle: Circle,
    middles: np.ndarray,
    radii: np.ndarray,
    taken: Sequence[np.ndarray],
    leads: Sequence[np.ndarray],
) -> tuple[Setting, np.ndarray] | None:
    """The name on bare paper near its circle and the line between them, as short as it can be; None if it would cross anything."""
    others = np.hypot(*(middles - circle.middle).T) > 1
    pattern = Setting(circle.name, 20.0, anchor=(0.0, 0.0), face=ITALIC)
    for long in range(16, _LONGEST_LEAD, 6):
        for turn in np.arange(0, 2 * np.pi, np.pi / 18):
            way = np.array([np.cos(turn), np.sin(turn)])
            line = circle.middle + way * np.linspace(circle.now + 2, circle.now + long, 24)[:, None]
            x, y = line[-1] + 5 * way
            align = "start" if way[0] > 0.3 else "end" if way[0] < -0.3 else "middle"  # noqa: PLR2004 - nearly upright
            down = 6 if align != "middle" else 14 * (way[1] > 0)
            word = dataclasses.replace(pattern, anchor=(x, y + down), align=align)
            free = _apart(line, middles[others]) > radii[others] + 4
            crossed = any((_apart(line, lead) < _LEAD_ROOM).any() for lead in leads)
            under = any(_inside(line, box) for box in taken)
            clear = _clear(word, middles, radii + 7, taken)
            if free.all() and clear and not crossed and not under:
                return word, line
    return None


def _clear(
    word: Setting, middles: np.ndarray, radii: np.ndarray, taken: Sequence[np.ndarray]
) -> bool:
    """Whether a word meets no circle, however much larger `radii` makes them, and no box."""
    left, top, right, foot = box = _box_of(word)
    near = np.stack([middles[:, 0].clip(left, right), middles[:, 1].clip(top, foot)], axis=1)
    free = (np.hypot(*(near - middles).T) > radii).all()
    return bool(free) and not any(_meet(box, other) for other in taken)


def _apart(line: np.ndarray, points: np.ndarray) -> np.ndarray:
    """How far each point is from the nearest one of a line."""
    return np.hypot(*(line[:, None] - points[None]).transpose(2, 0, 1)).min(axis=0)


def _inside(line: np.ndarray, box: np.ndarray) -> bool:
    """Whether any of a line is in a box."""
    return bool(((line > box[:2]) & (line < box[2:])).all(axis=1).any())


def _box_of(word: Setting) -> np.ndarray:
    """The box a word fills: its left, top, right and foot."""
    wide, _ = measure_setting(word)
    x, y = word.anchor or (0.0, 0.0)
    left = x - wide * {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align]
    return np.array([left - 4, y - 0.75 * word.size - 3, left + wide + 4, y + 0.25 * word.size + 3])


def _meet(one: np.ndarray, other: np.ndarray) -> bool:
    """Whether two boxes overlap."""
    return bool((one[:2] < other[2:]).all() and (other[:2] < one[2:]).all())


def title(at: tuple[float, float]) -> charts.Drawn:
    """The title, its rows about the middle of a place, with a rule under them."""
    x, y = at
    words = []
    for text, size, face, down in TITLE:
        y += down
        words.append(
            Setting(
                text, size, anchor=(x, y), align="middle", face=face, tracking=0.08 * text.isupper()
            )
        )
    rule = np.array([(x - 110, y + 28), (x + 110, y + 28)])
    return charts.Drawn(lines=[charts.Inked([rule], "outline", "exact")], words=words)


def told(box: Box) -> charts.Drawn:
    """What the plate says and how to read it, in a box."""
    left, top, right, _ = box
    said = paragraph(
        Setting(SENTENCE, 30.0, anchor=(left, top + 30), face=ITALIC), right - left, leading=1.25
    )
    foot = said[-1].anchor or (left, top)
    notes = Setting(TOLD, 22.0, anchor=(left, foot[1] + 44), face=ITALIC)
    return charts.Drawn(words=[*said, *paragraph(notes, right - left, leading=1.27, hang=1.3)])


def foot_of(size: tuple[int, int]) -> list[Setting]:
    """Whose figures they are and what it is after, at the foot of the plate."""
    w, h = size
    credit = Setting(CREDIT, 23.0, anchor=(130.0, h - 96.0), face=ITALIC)
    return [
        credit,
        dataclasses.replace(credit, text=IMPRINT, anchor=(w - 130.0, h - 96.0), align="end"),
    ]
