"""What is lettered on the godwits' year: the title, the names of places, a few birds' days and distances, and what the lines are.

`words` gives every setting and the leaders from a note to its line. The figures in the notes are read from the table; the
sentences were worked out from it, and `examples/pictures/data/atlas/README.md` has how. It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np

from pyntpot import atlas
from pyntpot.letters import PENNED, Setting, leader, paragraph

SEPIA = "#3a2a1f"
ITALIC, ROMAN, SCRIPT, NOTES = (
    "engraver-italic",
    "engraver-roman",
    "copperplate",
    "notebook-cursive",
)
HAND = dataclasses.replace(PENNED, wander=0.6, fade=0.26, breaks=0.08, mottle=0.10)

TITLE = "The Godwits\u2019 Year"
KIND = "kuaka, Limosa lapponica"
STORY = (
    "Eighteen bar-tailed godwits carried a recorder of daylight from New Zealand, in 2013 or in 2014. In March they flew north "
    "to the Yellow Sea and fed there, most of them for six or seven weeks. In May they were in Alaska, to nest. Seventeen "
    "were followed home. Sixteen of those crossed the whole ocean with no stop recorded: fifteen in seven to eleven days, "
    "and one in nineteen, which may have rested on the way."
)
CAVEAT = (
    "The recorders tell roughly where a bird stopped, and not the road it flew between. Each line is drawn the "
    "shortest way over the Earth, and that is ours."
)
CREDIT = (
    "Battley PF, Lisovski S, Conklin JR. 2024. Data from: Study \u201cBar-tailed Godwit geolocator tracking New Zealand 2013-2014\u201d. "
    "Movebank Data Repository, doi 10.5441/001/1.327, CC BY 4.0. Coasts: Natural Earth. Drawn in 2026."
)


@dataclasses.dataclass(frozen=True)
class Told:
    """A bird whose days and distance are lettered, and where: at a place, or along its own line.

    `along` is how far along its way home its line is met, as a share. With no `at` the note is written along the line, from there on and
    `off` pixels to the left of the way it reads.
    """

    bird: str
    along: float
    says: str
    at: tuple[float, float] | None = None
    off: float = 0.0


YELLOW_SEA = ("Yellow Sea", 40, (430, 560))
#: What is said of each. The kilometres and the days are filled in from the table.
TOLD = (
    Told("6RWRY", 0.14, "{km} km in {days} days, the quickest", at=(1690, 745)),
    Told("6RWBB", 0.27, "{km} km in {days} days", at=(1660, 985)),
    Told("R3BRYY", 0.52, "{km} km in {days} days, the farthest", off=-44),
    Told("6YBRY", 0.42, "by way of Sydney, and thirty-eight days there", off=24),
)


def _flat(text: str, size: float, at: tuple[float, float], **how: object) -> Setting:
    """A setting on an anchor, in the italic unless another face is named."""
    return dataclasses.replace(Setting(text, size, anchor=at, face=ITALIC, ink=SEPIA), **how)


def _noted(text: str, size: float, at: tuple[float, float]) -> Setting:
    """A note in the naturalist's own round hand."""
    return Setting(text, size, anchor=at, face=NOTES, ink=SEPIA, word_space=0.16)


def _lifted(line: np.ndarray, start: float, stop: float, off: float) -> np.ndarray:
    """A stretch of a line, by the shares of its length it begins and ends at, moved so many pixels to its left."""
    gone = np.append(0, np.cumsum(np.hypot(*np.diff(line, axis=0).T)))
    at = np.linspace(start, stop, 40) * gone[-1]
    out = np.stack([np.interp(at, gone, line[:, k]) for k in (0, 1)], 1)
    way = np.gradient(out, axis=0)
    way /= np.hypot(*way.T)[:, None]
    return out + off * np.stack([way[:, 1], -way[:, 0]], 1)


def _between(
    on: atlas.MapPanel, first: tuple[float, float], last: tuple[float, float]
) -> np.ndarray:
    """The shortest way between two places, as pixels."""
    return np.concatenate(on.lines([first, last]))


def _outermost(lines: Sequence[np.ndarray], side: int, along: tuple[float, float]) -> np.ndarray:
    """The edge of a bundle of lines that run down the sheet between two heights: the right one for a `side` of 1, the left for -1."""
    y = np.linspace(*along, 60)
    every = [np.interp(y, *line[np.argsort(line[:, 1])].T[::-1]) for line in lines]
    return np.stack([side * np.max(side * np.array(every), axis=0), y], 1)


def seasons(
    ways: Sequence[Sequence[np.ndarray]], inks: Sequence[str], on: atlas.MapPanel
) -> list[Setting]:
    """What each ink is, beside the flights it draws: those of March, of May and of September."""
    march, _, home = ways
    may = _lifted(_between(on, (123.0, 40.1), (-163.0, 66.5)), 0.16, 0.72, 46)
    beside = [
        _lifted(_outermost(march, 1, (840, 1520)), 0, 1, 18),
        may,
        _lifted(_outermost(home, 1, (880, 1700)), 0, 1, 16),
    ]
    said = ("March, to the Yellow Sea", "May, to Alaska", "September, home")
    return [
        Setting(text, 46, path=line, align="middle", face=ITALIC, ink=ink, tracking=0.03)
        for text, line, ink in zip(said, beside, inks, strict=True)
    ]


def places(on: atlas.MapPanel) -> list[Setting]:
    """The names of the few places a reader needs."""
    ocean = _between(on, (-158, 10), (-104, 1))
    return [
        Setting(
            "PACIFIC OCEAN", 62, path=ocean, align="middle", face=ROMAN, ink=SEPIA, tracking=0.42
        ),
        _flat(*YELLOW_SEA, align="end"),
        _flat("Alaska", 46, (1720, 250)),
        _flat("New Zealand", 44, (1345, 2330)),
        _flat("Australia", 44, (560, 1960), align="middle"),
        _flat("Japan", 36, (838, 668)),
    ]


def birds(
    on: atlas.MapPanel, table: dict[str, np.ndarray]
) -> tuple[list[Setting], list[np.ndarray]]:
    """The notes that tell of one bird each, and the line from each that stands off to its flight home."""
    settings, leaders = [], []
    leaders += leader(_flat(*YELLOW_SEA, align="end"), (548, 545), gap_px=14, bend_px=-6).lines
    first, at = table["flight_from"].astype(int), table["stop_at"].astype(float)
    for told in TOLD:
        whose = table["stop_bird"][first] == list(table["bird"]).index(told.bird)
        row = int(np.flatnonzero(whose & (at[first, 1] > 0) & (at[first + 1, 1] < 0))[0])
        way = np.concatenate(on.lines(at[first[row] : first[row] + 2]))
        km, days = round(float(table["flight_km"][row]), -1), float(table["flight_days"][row])
        text = told.says.format(km=f"{km:,.0f}", days=f"{days:.0f}")
        if told.at is None:
            line = _lifted(way, told.along, 1.0, told.off)
            settings.append(Setting(text, 29, path=line, face=NOTES, ink=SEPIA, word_space=0.16))
            continue
        to = _lifted(way, told.along, 1.0, 0)[0]
        led = leader(_noted(text, 29, told.at), (float(to[0]), float(to[1])), gap_px=12, bend_px=10)
        leaders += list(led.lines)
        settings += led.words
    return settings, leaders


def text(left: float, top: float, width: float) -> list[Setting]:
    """The title, the story, and what the lines are."""
    rows = [
        Setting(TITLE, 132, anchor=(1980, 300), face=SCRIPT, ink=SEPIA),
        _flat(KIND, 44, (2200, 384)),
    ]
    story = paragraph(_noted(STORY, 33, (left, top)), width, leading=1.5)
    rows += story
    foot = story[-1].anchor
    caveat = paragraph(_noted(CAVEAT, 33, (left, (foot or (0, top))[1] + 66)), width, leading=1.5)
    rows += caveat
    rows.append(_noted("a male in his breeding dress", 28, (2350, 2806)))
    return rows + list(paragraph(_flat(CREDIT, 24, (left, 2890)), 2620, leading=1.3))
