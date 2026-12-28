"""The engraver's lines in the beds of `geological_section.py`: what each rock is made of, and how the old rock arches.

A line follows the foot of its bed. Close to it the lines are close together, and they open upward as the colour thins.
They break more often the deeper they go. The two oldest beds have no foot in sight, so theirs are a few thin lines bent
over between the bed's two sides, as an arch of old rock lies. Like the rest of what is under the ground, they are drawn
and not surveyed.
"""

from dataclasses import replace
from itertools import pairwise

import numpy as np
from data_by_hand_kit import noise
from section_beds import BEDS, Section

from pyntpot import charts
from pyntpot.ink import Pen, blurred

SEED = 1817
#: What each rock is drawn with: a dash and the gap after it, and the pen's width.
ROCKS = {
    "slate": ((), 1.3),
    "sandstone": ((2.4, 8.5), 2.6),
    "clay": ((46.0, 15.0), 1.3),
    "limestone": ((), 1.2),
    "chalk": ((11.0, 22.0), 1.5),
    "coal": ((), 2.6),
}
#: A bed thinner than this has no lines, a shorter piece of a line is left out, and this share of joints is cut.
THIN, SHORT, JOINTED = 2, 5, 0.85
#: The arches: the beds they are in, how far down each is let run, over the foot, to be clear of the bed's name.
ARCHED = {0: 190.0, 2: 200.0}
#: Each arch of a bed: how far in from its sides, and how far its crown is under the sea.
ARCHES = ((22, -40), (52, 24), (90, 92), (134, 168))
#: How much of an arch the engraver leaves out, 0 to 1 and roughly.
LIFTED = 0.36


def engraved(drawn: Section, sea: float) -> list[charts.Inked]:
    """Every line of the engraver's in the beds, by the pen it is ruled with; `sea` is how far down the page the sea is."""
    out = []
    over = np.cumsum(4.0 + 2.6 * np.arange(1, 9) ** 1.25)
    for n, bed in enumerate(BEDS[1:], start=1):
        dash, wide = ROCKS[bed.rock]
        lines = [
            line for m, up in enumerate(over.tolist()) for line in _pieces(drawn, n, up, 40 * n + m)
        ]
        pen = replace(Pen.ruling(wide), ink=0.62)
        out.append(charts.Inked(lines, pen, hand="exact", dash_px=dash, gives_way=True))
        if bed.rock == "limestone":
            joint = replace(Pen.ruling(1.2), ink=0.62)
            out.append(charts.Inked(_joints(drawn, n, over), joint, hand="exact"))
    feet = [line for n in range(1, len(BEDS)) for line in _pieces(drawn, n, 0.0, 700 + n)]
    arches = [line for n in ARCHED for line in _arches(drawn, n, sea)]
    return [
        *(inked for inked in out if inked.lines),
        charts.Inked(arches, replace(Pen.ruling(1.05), ink=0.50), hand="exact", gives_way=True),
        charts.Inked(feet, Pen.ruling(1.7), hand="exact", gives_way=True),
    ]


def _over(drawn: Section, n: int, up: float) -> tuple[np.ndarray, np.ndarray]:
    """A line so far over the foot of a bed, square to it, and where it is inside the bed and the section."""
    base, top = drawn.base[n], drawn.base[n + 1]
    y = base - up * blurred(np.hypot(1, np.gradient(base))[None].repeat(2, 0), 14)[0]
    return y, (y > top + (3 if up else 0)) & (y < drawn.foot - 3) & (base - top > THIN)


def _arches(drawn: Section, n: int, sea: float) -> list[np.ndarray]:
    """A few long lines bent over between the two sides of an old bed, in the pieces an engraver leaves them in."""
    x = np.arange(len(drawn.land), dtype=float)
    base, top = drawn.base[n], drawn.base[n + 1]
    high, low = sea + 90, drawn.foot - 20
    left, right = zip(*(_sides(top, base, y) for y in (high, low)), strict=True)
    out = []
    for m, (inset, under) in enumerate(ARCHES):
        down = (
            high + (x - (a + within)) * (low - high) / (b - a)
            for (a, b), within in ((left, inset), (right, -inset))
        )
        y = blurred(np.maximum(np.maximum(*down), sea + under)[None].repeat(2, 0), 26)[0]
        whole = (y > np.maximum(drawn.land + 16, top + 8)) & (y < drawn.foot - ARCHED[n])
        ruled = noise((2, len(x)), (2, 34), 900 + 10 * n + m)[0] > LIFTED
        out += _split(np.stack([x + drawn.left, y], 1), whole & ruled)
    return out


def _sides(top: np.ndarray, base: np.ndarray, y: float) -> tuple[int, int]:
    """Where the widest stretch of a bed begins and ends at a depth, in pixels across."""
    held = np.flatnonzero((top < y) & (base > y))
    widest = max(np.split(held, np.flatnonzero(np.diff(held) > 1) + 1), key=len)
    return int(widest[0]), int(widest[-1])


def _split(line: np.ndarray, kept: np.ndarray) -> list[np.ndarray]:
    """The pieces of a line that are kept, but for the shortest."""
    cuts = np.flatnonzero(np.diff(kept.astype(int))) + 1
    firsts = kept[np.concatenate([[0], cuts])]
    return [
        run
        for run, whole in zip(np.split(line, cuts), firsts, strict=True)
        if whole and len(run) > SHORT
    ]


def _pieces(drawn: Section, n: int, up: float, seed: int) -> list[np.ndarray]:
    """A line over the foot of a bed in the pieces it is in: broken more and more often as it goes down."""
    y, inside = _over(drawn, n, up)
    x = np.arange(len(y), dtype=float)
    deep = np.clip((y - drawn.land - 60) / 420, 0, 1)
    gone = noise((2, len(y)), (2, 26), seed)[0]
    here = inside & (gone > 0.10 + 0.46 * deep)
    return _split(np.stack([x + drawn.left, y], 1), here)


def _joints(drawn: Section, n: int, over: np.ndarray) -> list[np.ndarray]:
    """The joints of a limestone, short strokes from one of its lines to the next, by turns like bricks."""
    rng = np.random.default_rng(SEED + n)
    out = []
    for m, (low, high) in enumerate(pairwise(over.tolist())):
        (y0, in0), (y1, in1) = _over(drawn, n, low), _over(drawn, n, high)
        step, last = 26.0 + 5 * m, len(y0) - 12
        places = np.arange(step * (0.5 + 0.5 * (m % 2)), last, step)
        places = np.round(places + rng.normal(0, 2.5, len(places))).astype(int).clip(0, last)
        places = places[in0[places] & in1[places] & (rng.random(len(places)) < JOINTED)]
        for x, y, up in zip(places + drawn.left, y0[places], y1[places], strict=True):
            out.append(np.array([[x, y], [x + 0.35 * (y - up), up]]))
    return out
