"""Seaweeds grown by rules: a forked ribbon, a comb of combs and a jointed thread.

A plant is a list of `Strand`s, each one run of it from a fork to the next: a line, a width all along it, and
the clump it belongs to. Strands of one clump are one flat piece; two clumps that cross lie one over the other
and stop the light twice. `forked` grows a plant that divides in two again and again, as Dictyota and
Ceramium do, and `combed` one whose branches stand in groups to one side and then the other, as in Plocamium.
Every length, turn and width is drawn for the branch it belongs to, so no two are alike.

It is a helper, not a picture: it knows nothing of light or of paper.
"""

import dataclasses
import math

import numpy as np

#: How many points a strand's line has.
_POINTS = 14
#: The forks at which a branch becomes a piece of its own, to lie over the others or under them.
_PARTS = (3, 5, 7)
#: The share of a comb's teeth that have been broken off.
_LOST = 0.07


@dataclasses.dataclass(frozen=True, eq=False)
class Strand:
    """One run of a plant: its line, `(n, 2)`, its width at each point, its clump and how many forks it is from the foot.

    `bearer` is the clump it grew out of, for the first run of a clump of its own.
    """

    line: np.ndarray
    width: np.ndarray
    clump: int
    order: int
    bearer: int | None = None


@dataclasses.dataclass(frozen=True, kw_only=True)
class Habit:
    """How a forking plant grows. Lengths are full-size pixels and angles degrees.

    `reach` is the first run's length and `shrink` what each later one is of the one before. `spread` is the least and
    the most a branch turns away at a fork. `broad` is the width at the foot, in the middle and at the tips.
    `orders` is the most forks from foot to tip, and `stops` how likely a branch is to end early.
    `pincers` turns each last pair of tips towards each other.
    """

    reach: float
    shrink: float
    spread: tuple[float, float]
    broad: tuple[float, float, float]
    orders: int
    stops: float = 0.05
    pincers: bool = False


def bent(start: np.ndarray, heading: float, turned: float, length: float) -> np.ndarray:
    """A line that sets off one way and comes round to another, over a length."""
    t = np.linspace(0, 1, _POINTS)
    ease = np.clip(t / 0.7, 0, 1)
    way = heading + turned * ease * ease * (3 - 2 * ease)
    step = length / (_POINTS - 1)
    moves = np.stack([np.cos(way), np.sin(way)], axis=1)[1:] * step
    return np.concatenate([[start], start + np.cumsum(moves, axis=0)])


def forked(
    foot: tuple[float, float], heading_deg: float, habit: Habit, rng: np.random.Generator
) -> list[Strand]:
    """A plant that divides in two at the end of every run, never quite evenly."""
    out: list[Strand] = []
    waiting = [(np.array(foot, float), math.radians(heading_deg), 0.0, None, 0, 1.0, 1.0)]
    clumps = 0
    while waiting:
        at, heading, turn, borne, clump, vigour, stout = waiting.pop()
        order = 0 if borne is None else borne.order + 1
        bearer = None
        if clump < 0:
            clumps += 1
            clump, bearer = clumps, borne.clump if borne else 0
        length = habit.reach * habit.shrink**order * vigour * rng.uniform(0.7, 1.3)
        last = order >= habit.orders or (order > _PARTS[0] and rng.random() < habit.stops * order)
        line = bent(at, heading, turn + rng.normal(0, 0.10), length)
        run = np.linspace(order, order + 1, _POINTS) / (habit.orders + 1)
        ends = float(np.clip(stout * rng.uniform(0.84, 1.15), 0.72, 1.3))
        width = np.interp(run, [0, 0.45, 1], habit.broad) * np.linspace(stout, ends, _POINTS)
        if last:
            width = width * np.sqrt(np.clip(1 - np.linspace(0, 1, _POINTS) ** 5, 0.02, 1))
        if borne is not None:
            # Two branches share the end of the one they leave, so each begins half as wide.
            width = width * (
                0.52 + 0.48 * np.sin(np.clip(np.linspace(0, 2.4, _POINTS), 0, 1) * np.pi / 2)
            )
        run_here = Strand(line, width, clump, order, bearer)
        out.append(run_here)
        if last:
            continue
        way = math.atan2(*(line[-1] - line[-2])[::-1])
        out_of_true = rng.uniform(-0.35, 0.35)
        near_tip = habit.pincers and order == habit.orders - 1
        over = rng.choice([-1, 1]) if order + 1 in _PARTS else 0
        for side in rng.permutation([-1, 1]):
            a = math.radians(rng.uniform(*habit.spread)) * (1 + side * out_of_true)
            # A branch leaves from its own side of the fork, so the angle between two is round.
            aside = np.array([-math.sin(way), math.cos(way)]) * side * width[-1] * 0.24
            start = line[-3] + aside * 0.8
            strong = vigour * (1 + side * out_of_true * 0.5)
            begins, turns = (way + side * a, -2.6 * side * a) if near_tip else (way, side * a)
            waiting.append(
                (
                    start,
                    begins,
                    turns,
                    run_here,
                    -1 if side == over else clump,
                    float(np.clip(strong, 0.6, 1.25)),
                    ends,
                )
            )
    return out


def turned_over(strands: list[Strand]) -> list[Strand]:
    """A plant laid on its other face: left for right about its foot."""
    x = strands[0].line[0, 0]
    return [
        dataclasses.replace(one, line=np.stack([2 * x - one.line[:, 0], one.line[:, 1]], axis=1))
        for one in strands
    ]


@dataclasses.dataclass(frozen=True, kw_only=True)
class Comb:
    """How a combed plant grows.

    It has `teeth` branches to a side before it changes sides, `gap` pixels apart, and `orders` of comb on comb, each
    `share` of the length of the one that bears it. `broad` is the width of its main stem.
    """

    teeth: int
    gap: float
    share: float
    orders: int
    broad: float


def combed(
    foot: tuple[float, float],
    heading_deg: float,
    length: float,
    comb: Comb,
    rng: np.random.Generator,
) -> list[Strand]:
    """A plant whose branches stand in groups, three or four to one side and then as many to the other."""
    out: list[Strand] = []
    waiting = [(np.array(foot, float), math.radians(heading_deg), length, 0, 0)]
    while waiting:
        at, heading, long, order, clump = waiting.pop()
        wide = comb.broad * 0.60**order
        if order == comb.orders:
            long = float(np.clip(long, comb.gap * 0.5, comb.gap * rng.uniform(1.1, 1.9)))
        turn = rng.normal(0, 0.30) if order == 0 else rng.uniform(0.15, 0.6) * rng.choice([-1, 1])
        n = max(int(long / (comb.gap * 0.7**order)), 2)
        line = _wavering(at, heading, turn, long, rng)
        width = wide * np.linspace(1, 0.3, len(line)) ** 0.8 * rng.uniform(0.85, 1.15)
        out.append(Strand(line, width, clump, order))
        if order >= comb.orders:
            continue
        side = rng.choice([-1, 1])
        teeth = comb.teeth
        for k in range(1, n):
            share = k / n + rng.normal(0, 0.12) / n
            place = share * (len(line) - 1)
            i = min(int(place), len(line) - 2)
            here = line[i] + (line[i + 1] - line[i]) * (place - i)
            way = math.atan2(*(line[i + 1] - line[i])[::-1])
            nth = (k - 1) % teeth
            if nth == 0 and k > 1:
                side = -side
                teeth = comb.teeth + int(rng.integers(-1, 2))
            if rng.random() < _LOST:
                continue
            grown = (0.35 + 0.65 * (nth + 1) / teeth) * (1 - 0.72 * share) * rng.uniform(0.75, 1.2)
            leaves = way + side * math.radians(rng.uniform(34, 58))
            longer = long * comb.share * grown
            if order == 0:
                clump = len(out)
            deeper = comb.orders if nth == 0 else order + 1
            waiting.append((here, leaves, longer, deeper, clump))
    return out


def _wavering(
    at: np.ndarray, heading: float, turn: float, length: float, rng: np.random.Generator
) -> np.ndarray:
    """A stem that bends one way as a whole and wavers as it goes."""
    n = max(int(length / 9), 5)
    t = np.linspace(0, 1, n)
    waver = 0.10 * np.sin(t * rng.uniform(5, 11) + rng.uniform(0, 7)) * min(length / 300, 1)
    way = heading + turn * t + waver
    moves = np.stack([np.cos(way), np.sin(way)], axis=1)[1:] * length / (n - 1)
    return np.concatenate([[at], at + np.cumsum(moves, axis=0)])


def ribbon(strand: Strand, ragged: float) -> np.ndarray:
    """The outline of a strand, its two edges each straying a little by themselves, and always the same way."""
    rng = np.random.default_rng(round(float(np.abs(strand.line).sum()) * 100))
    ends = np.linspace(0, 1, len(strand.line))
    steps = max(int(np.hypot(*np.diff(strand.line, axis=0).T).sum() / 7), 8)
    t = np.linspace(0, 1, steps)
    line = np.stack([np.interp(t, ends, strand.line[:, i]) for i in (0, 1)], axis=1)
    half = np.interp(t, ends, strand.width) / 2
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.hypot(*way.T), 1e-6)[:, None]
    across = np.stack([-way[:, 1], way[:, 0]], axis=1)
    rough = rng.normal(0, 1, (2, steps))
    rough = (rough + np.roll(rough, 1, axis=1) + np.roll(rough, 2, axis=1)) / 3 * ragged
    left = line + across * (half + rough[0])[:, None]
    right = line - across * (half + rough[1])[:, None]
    return np.concatenate([left, right[::-1]])
