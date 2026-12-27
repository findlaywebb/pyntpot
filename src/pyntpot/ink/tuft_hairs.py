"""What each hair of a brush does along a stroke: where it marks, how much of the paper and how dark.

Key names: `Hairs`, the hairs of some strokes and what each was dealt; `HairRows`, all of them over
some steps; `HairFeet`, each at a step of its own.

A mark is a row of hairs dragged behind a hand. Each has a *reach*, the share of the paper's tooth
it touches: over 1 floods it, and as it falls the hollows are missed first. That share falls as
the hair runs dry, as the hand goes faster, and at the belly of a brush that leans, and it stops when the
hair leaves the paper. Each also has a *tone*, the density it lays.

Strokes with one number of hairs and of steps are worked together, a stroke to a row. It marks no
paper: `pyntpot.ink.tuft_setting` does. It works at full size.

Invariants: a hair's draws do not depend on how many hairs there are, how finely the stroke is
sampled or which strokes it is worked with; a hair's reach is at most 1.3.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.noise import F32
from pyntpot.ink.tuft import BrushStroke
from pyntpot.ink.tuft_noise import Generators, Weave, wander
from pyntpot.ink.tuft_path import HandPath

#: How the row bends back from the tip: hairs lie at `1 - |q| ** _POINT` of the trail.
_POINT = 1.6
#: What a hair is dealt for the whole stroke: its cells across the brush, and their weights.
_DEALT, _DEALT_WEIGHT = (7, 19, 47), (0.5, 0.35, 0.25)
#: How raggedly hairs land and leave: cells across the brush, and their weights.
_RAGGED, _RAGGED_WEIGHT = (6, 17, 40), (0.5, 0.3, 0.3)
#: A streak's width in pixels, its length in widths of the brush, and its weight.
_STREAKS = ((1.7, 1.6, 0.50), (4.0, 2.6, 0.45), (11.0, 4.0, 0.30))
#: How a lifting brush lets hairs go: cells across the brush, their length in widths, their weight.
_LIFTED = ((6.0, 2.5, 0.5), (17.0, 3.0, 0.45))
#: How late a hair lands and how early it leaves, in widths, and the most of a short stroke either takes.
_LATE, _EARLY, _MOST_OF_STROKE = 0.10, 0.13, 0.25
#: A stroke pressed less than this touches nothing.
_UNTOUCHED = 0.004
#: The most a hair floods the paper.
_MOST_REACH = 1.3
#: How near the ends, in widths, `Dip.ends` is felt.
_ENDS = 0.30
#: One hair in a clump for each of these pixels of width, and the fewest clumps.
_CLUMP_PX, _FEWEST_CLUMPS = 9.0, 5
#: Two steps this near, as a share of one, are the same step.
_NEAR = 1e-9


@dataclass(frozen=True, eq=False)
class HairRows:
    """Every hair at some steps of each stroke. Each field is `(strokes, steps, hairs)`, `float32`.

    Attributes:
        across: The hair's place across the brush, in half widths, after its clump drew it in.
        reach: The share of the paper's tooth it touches.
        tone: The density it lays.
    """

    across: np.ndarray
    reach: np.ndarray
    tone: np.ndarray


@dataclass(frozen=True, eq=False)
class HairFeet:
    """What each hair of some brushes does at a step of its own. Each field but `who` is `(brushes, hairs)`.

    Attributes:
        who: Which stroke each brush is making.
        step: Which step of its path each hair is at.
        across: The hair's place across the brush, in half widths.
        reach: Its reach.
        tone: Its tone.
    """

    who: np.ndarray
    step: np.ndarray
    across: np.ndarray
    reach: np.ndarray
    tone: np.ndarray


class Hairs:
    """The hairs of some strokes, and what each was dealt.

    Attributes:
        place: Each hair's place across a brush, from -1 to 1, the same in every stroke.
        back: How far toward the tip it marks, as a share of the trail: 1 in the middle, 0 at
            the edges.
        bow: The same for a brush whose tip is tucked under it: a round end, not a point.
    """

    def __init__(
        self, strokes: Sequence[BrushStroke], path: HandPath, count: int, rngs: Generators
    ) -> None:
        """Deal the hairs.

        Args:
            strokes: The strokes.
            path: Their hands, sampled.
            count: How many hairs each brush is drawn with.
            rngs: The generators they are dealt from, one a stroke.
        """
        self._strokes, self._path = strokes, path
        self._width = width = np.array([stroke.tuft.width_px for stroke in strokes])
        self.place = np.linspace(-1, 1, count, dtype=F32)
        self.back = 1 - np.abs(self.place) ** F32(_POINT)
        self.bow = np.sqrt(1 - self.place**2)
        where = np.broadcast_to(np.linspace(0, 1, count, dtype=F32), (len(strokes), count))
        wide = width[:, None]
        self._dealt = _dealt(where, _DEALT, _DEALT_WEIGHT, rngs)
        ragged = 0.5 + 0.5 * _dealt(where, _RAGGED, _RAGGED_WEIGHT, rngs)
        self._late, self._early = _LATE * wide * ragged, _EARLY * wide * ragged[:, ::-1]
        self._streaks = [
            (weight, Weave(where * wide / px, long * width, rngs)) for px, long, weight in _STREAKS
        ]
        self._lifted = [
            (weight, Weave(where * cells, long * width, rngs)) for cells, long, weight in _LIFTED
        ]
        self._lifted.append((0.45, Weave(where * wide / 2.6, 2.0 * width, rngs)))
        self._slow = Weave(where * 11, 0.8 * width, rngs)
        self._cloud = Weave(where * 2.2, 0.55 * width, rngs)
        clump = self._clumped(rngs)
        self._parting = Weave(clump, 2.2 * width, rngs)

    def _clumped(self, rngs: Generators) -> np.ndarray:
        """Which clump each hair is in, once each hair knows the way to the middle of its own."""
        clump = np.empty((len(rngs), len(self.place)), np.int64)
        self._inward = np.empty(clump.shape, F32)
        counts = np.maximum(np.round(_FEWEST_CLUMPS + self._width / _CLUMP_PX), _FEWEST_CLUMPS)
        for one, (rng, count) in enumerate(zip(rngs, counts.astype(int).tolist(), strict=True)):
            split = np.sort(rng.random(count - 1)) * 2 - 1
            clump[one] = own = np.searchsorted(split, self.place)
            size = np.maximum(np.bincount(own, minlength=count), 1)
            self._inward[one] = (np.bincount(own, self.place, count) / size)[own] - self.place
        return clump

    def rows(self, steps: slice) -> HairRows:
        """Every hair at some steps of each stroke."""
        path, dealt = self._path, self._dealt[:, None]
        wet, split, grain = (
            self._each(ask)
            for ask in (lambda s: s.dip.wet, lambda s: s.tuft.split, lambda s: s.tuft.grain)
        )
        run = path.run[:, steps]
        press = path.press[:, steps].astype(F32)[..., None]
        carry = self._each(lambda s: s.dip.carry * s.tuft.width_px)
        spent = run.astype(F32)[..., None] / carry
        left = np.clip(wet * (1 + 0.25 * dealt) - spent * (1 + 0.5 * dealt), 0, 1)
        streak = _woven(self._streaks, run)
        slow = self._slow.at(run)
        reach = 0.46 + 0.95 * left + 0.30 * (np.minimum(press, 1) - 0.6)
        reach -= 0.34 * path.speed[:, steps].astype(F32)[..., None] * (1 - 0.6 * left)
        unlike = 0.96 - 0.48 * grain
        reach += unlike * (1 - left) ** F32(1.4) * (1.1 * dealt + 0.6 * slow + 1.5 * streak)
        lean = np.abs(path.lean[:, steps]).astype(F32)[..., None]
        reach -= 0.55 * lean * (1 - 0.6 * wet) * (1 - self.back)
        # Each hair leaves the paper at a pressure of its own, so a lifting brush thins out.
        leaves = 0.95 * split * (1 - 0.35 * wet) * (0.42 + 0.85 * _woven(self._lifted, run))
        lifted = np.clip((leaves - press * (0.55 + 0.6 * left)) / 0.10 + 0.5, 0, 1)
        reach = np.minimum(reach, _MOST_REACH) * (1 - lifted)
        # The last hair of an edge has no neighbour to share the paper with.
        inside = (1 - np.abs(self.place)) * path.half[:, steps].astype(F32)[..., None] + 0.35
        reach *= np.clip(0.6 + 0.3 * left + 0.45 * inside, 0, 1)
        dry = np.clip(spent * (1 + 0.7 * dealt), 0, 1.6)
        # Water holds the hairs together, so a wet brush comes to one point.
        drawn = split * (0.9 * (1 - 0.75 * wet) * np.maximum(1 - press, 0) + 0.35 * dry)
        opening = np.clip(0.55 + 0.9 * self._parting.at(run), 0, 1.2)
        inward = np.clip(np.clip(drawn, 0, 0.8) * opening, 0, 0.8)
        across = self.place + self._inward[:, None] * inward
        tone = self._tone(steps, dry) * (
            1 + 0.10 * slow + 0.42 * (1 - 0.6 * wet) * streak + 0.10 * self._cloud.at(run)
        )
        return HairRows(across.astype(F32), reach.astype(F32), tone.astype(F32))

    def touching(self) -> tuple[np.ndarray, np.ndarray]:
        """The first and the last step at which each hair touches, `(strokes, hairs)`.

        A brush set down full, or lifted full, does not set or lift its hairs evenly. The hairs of
        a stroke that never touches leave before they land.
        """
        path = self._path
        steps = path.run.shape[1]
        pressed = path.press > _UNTOUCHED
        first, last = pressed.argmax(axis=1), steps - 1 - pressed[:, ::-1].argmax(axis=1)
        first, last = first[:, None], last[:, None]
        length = path.run[:, -1:]
        step = length / (steps - 1)
        late, early = (
            np.minimum(own * np.minimum(1.5 * path.press[:, [end]], 1), _MOST_OF_STROKE * length)
            for own, end in ((self._late, 0), (self._early, -1))
        )
        lands = np.clip(np.ceil(late / step - _NEAR).astype(np.int64), first, last)
        leaves = np.floor((length - early) / step + _NEAR).astype(np.int64)
        leaves = np.maximum(np.minimum(leaves, last), lands)
        return lands, np.where(pressed.any(axis=1)[:, None], leaves, lands - 1)

    def feet(self, who: np.ndarray, step: np.ndarray, rows: HairRows, start: int) -> HairFeet:
        """What each hair of some brushes does at a step of its own.

        Args:
            who: Which stroke each brush is making.
            step: The step each hair is at, `(brushes, hairs)`.
            rows: Every hair at some steps, those among them.
            start: The first of those steps.
        """
        each = who[:, None], step - start, np.arange(step.shape[1])
        return HairFeet(who, step, rows.across[each], rows.reach[each], rows.tone[each])

    def _each(self, ask: Callable[[BrushStroke], float]) -> np.ndarray:
        """One number of each stroke's, to work with what is `(strokes, steps, hairs)`."""
        return np.array([ask(stroke) for stroke in self._strokes], F32)[:, None, None]

    def _tone(self, steps: slice, dry: np.ndarray) -> np.ndarray:
        """The density each hair was dipped to, less what it has lost, before it is made uneven."""
        ink = self._each(lambda s: s.dip.ink)
        belly = self._each(lambda s: s.dip.ink if s.dip.belly is None else s.dip.belly)
        edge, ends = self._each(lambda s: s.dip.edge), self._each(lambda s: s.dip.ends)
        tone = belly + (ink - belly) * np.minimum(1.15 * (1 - np.abs(self.place)), 1)
        tone = tone * (1 + edge * self.place) * (1 - 0.18 * np.minimum(dry, 1))
        if ends.any():
            tone = tone * (1 + ends * np.exp(-(self._from_ends(steps) ** 2)))
        return tone

    def _from_ends(self, steps: slice) -> np.ndarray:
        """How far each hair's own mark is from the nearer of its ends, over the reach of an end."""
        path = self._path

        def gone(at: slice) -> np.ndarray:
            behind = path.trail[:, at] * (1 - np.abs(path.lean[:, at]))
            return path.run[:, at, None] - behind[..., None] * self.back

        near = np.minimum(gone(steps) - gone(slice(0, 1)), gone(slice(-1, None)) - gone(steps))
        return near / (_ENDS * self._width[:, None, None])


def _dealt(
    where: np.ndarray, cells: tuple[int, ...], weights: tuple[float, ...], rngs: Generators
) -> np.ndarray:
    """One number a hair, alike in neighbours, from noises of several sizes across the brush."""
    parts = [
        weight * wander(where * count, rngs, count + 2)
        for count, weight in zip(cells, weights, strict=True)
    ]
    return np.sum(parts, axis=0, dtype=F32)


def _woven(weaves: list[tuple[float, Weave]], run: np.ndarray) -> np.ndarray:
    """Several weaves added by their weights."""
    total = np.zeros((), F32)
    for weight, weave in weaves:
        total = total + F32(weight) * weave.at(run)
    return total
