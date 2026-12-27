"""What each hair of a brush does along a stroke: where it marks, how much of the paper and how dark.

Key names: `Hairs`, one stroke's hairs and what each was dealt; `HairRows`, all of them over some
steps of the stroke; `HairFeet`, each at a step of its own.

A mark is a row of hairs dragged behind a hand. Each has a *reach*, the share of the paper's tooth
it touches: over 1 floods it, and as it falls the hollows are missed first. That share falls as
the hair runs dry, as the hand goes faster, and at the belly of a brush that leans, and it stops when the
hair leaves the paper. Each also has a *tone*, the density it lays.

It marks no paper: `pyntpot.ink.tuft_marking` does. It works at full size.

Invariants: a hair's draws do not depend on how many hairs there are or how finely the stroke is
sampled; a hair's reach is at most 1.3.
"""

from dataclasses import dataclass

import numpy as np

from pyntpot.ink.noise import F32
from pyntpot.ink.tuft import BrushStroke
from pyntpot.ink.tuft_noise import Weave, wander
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


@dataclass(frozen=True, eq=False)
class HairRows:
    """Every hair at some steps of a stroke. Each field is `(steps, hairs)`, `float32`.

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
    """What each hair does at a step of its own.

    Attributes:
        step: Which step of the path, one a hair, as are the rest.
        across: The hair's place across the brush, in half widths.
        reach: Its reach.
        tone: Its tone.
    """

    step: np.ndarray
    across: np.ndarray
    reach: np.ndarray
    tone: np.ndarray


class Hairs:
    """One stroke's hairs, and what each was dealt.

    Attributes:
        place: Each hair's place across the brush, from -1 to 1.
        back: How far toward the tip it marks, as a share of the trail: 1 in the middle, 0 at
            the edges.
        bow: The same for a brush whose tip is tucked under it: a round end, not a point.
    """

    def __init__(
        self, stroke: BrushStroke, path: HandPath, count: int, rng: np.random.Generator
    ) -> None:
        """Deal the hairs.

        Args:
            stroke: The stroke.
            path: Its hand, sampled.
            count: How many hairs the brush is drawn with.
            rng: The generator they are dealt from.
        """
        self._stroke, self._path = stroke, path
        width = stroke.tuft.width_px
        self.place = np.linspace(-1, 1, count, dtype=F32)
        self.back = 1 - np.abs(self.place) ** F32(_POINT)
        self.bow = np.sqrt(1 - self.place**2)
        where = np.linspace(0, 1, count, dtype=F32)
        self._dealt = _dealt(where, _DEALT, _DEALT_WEIGHT, rng)
        ragged = 0.5 + 0.5 * _dealt(where, _RAGGED, _RAGGED_WEIGHT, rng)
        self._late, self._early = _LATE * width * ragged, _EARLY * width * ragged[::-1]
        self._streaks = [
            (weight, Weave(where * width / px, long * width, rng)) for px, long, weight in _STREAKS
        ]
        self._lifted = [
            (weight, Weave(where * cells, long * width, rng)) for cells, long, weight in _LIFTED
        ]
        self._lifted.append((0.45, Weave(where * width / 2.6, 2.0 * width, rng)))
        self._slow = Weave(where * 11, 0.8 * width, rng)
        self._cloud = Weave(where * 2.2, 0.55 * width, rng)
        clumps = max(round(_FEWEST_CLUMPS + width / _CLUMP_PX), _FEWEST_CLUMPS)
        split = np.sort(rng.random(clumps - 1)) * 2 - 1
        clump = np.searchsorted(split, self.place)
        size = np.maximum(np.bincount(clump, minlength=clumps), 1)
        middle = np.bincount(clump, self.place, clumps) / size
        self._inward = (middle[clump] - self.place).astype(F32)
        self._parting = Weave(clump.astype(F32), 2.2 * width, rng)
        #: The steps last asked for and what the hairs do there, which is asked for again.
        self._last: tuple[slice, HairRows] | None = None

    def rows(self, steps: slice) -> HairRows:
        """Every hair at some steps of the stroke."""
        stroke, path = self._stroke, self._path
        width, wet, split = stroke.tuft.width_px, stroke.dip.wet, stroke.tuft.split
        run = path.run[steps]
        press = path.press[steps].astype(F32)[:, None]
        spent = (run / (stroke.dip.carry * width)).astype(F32)[:, None]
        left = np.clip(wet * (1 + 0.25 * self._dealt) - spent * (1 + 0.5 * self._dealt), 0, 1)
        streak = _woven(self._streaks, run)
        slow = self._slow.at(run)
        reach = 0.46 + 0.95 * left + 0.30 * (np.minimum(press, 1) - 0.6)
        reach -= 0.34 * path.speed[steps].astype(F32)[:, None] * (1 - 0.6 * left)
        unlike = 0.96 - 0.48 * stroke.tuft.grain
        reach += unlike * (1 - left) ** F32(1.4) * (1.1 * self._dealt + 0.6 * slow + 1.5 * streak)
        lean = np.abs(path.lean[steps]).astype(F32)[:, None]
        reach -= 0.55 * lean * (1 - 0.6 * wet) * (1 - self.back)
        # Each hair leaves the paper at a pressure of its own, so a lifting brush thins out.
        leaves = 0.95 * split * (1 - 0.35 * wet) * (0.42 + 0.85 * _woven(self._lifted, run))
        lifted = np.clip((leaves - press * (0.55 + 0.6 * left)) / 0.10 + 0.5, 0, 1)
        reach = np.minimum(reach, _MOST_REACH) * (1 - lifted)
        # The last hair of an edge has no neighbour to share the paper with.
        inside = (1 - np.abs(self.place)) * path.half[steps].astype(F32)[:, None] + 0.35
        reach *= np.clip(0.6 + 0.3 * left + 0.45 * inside, 0, 1)
        dry = np.clip(spent * (1 + 0.7 * self._dealt), 0, 1.6)
        # Water holds the hairs together, so a wet brush comes to one point.
        drawn = split * (0.9 * (1 - 0.75 * wet) * np.maximum(1 - press, 0) + 0.35 * dry)
        opening = np.clip(0.55 + 0.9 * self._parting.at(run), 0, 1.2)
        across = self.place + self._inward * np.clip(np.clip(drawn, 0, 0.8) * opening, 0, 0.8)
        tone = self._tone(steps, dry) * (
            1 + 0.10 * slow + 0.42 * (1 - 0.6 * wet) * streak + 0.10 * self._cloud.at(run)
        )
        rows = HairRows(across.astype(F32), reach.astype(F32), tone.astype(F32))
        self._last = steps, rows
        return rows

    def touching(self) -> tuple[np.ndarray, np.ndarray]:
        """The first and the last step at which each hair touches, or none when nothing does.

        A brush set down full, or lifted full, does not set or lift its hairs evenly.
        """
        path = self._path
        pressed = np.flatnonzero(path.press > _UNTOUCHED)
        if not len(pressed):
            return pressed, pressed
        first, last = int(pressed[0]), int(pressed[-1])
        run, most = path.run, _MOST_OF_STROKE * path.run[-1]
        late = np.minimum(self._late * min(1.5 * path.press[0], 1), most)
        early = np.minimum(self._early * min(1.5 * path.press[-1], 1), most)
        lands = np.clip(np.searchsorted(run, late), first, last)
        leaves = np.searchsorted(run, run[-1] - early, side="right") - 1
        return lands, np.clip(leaves, lands, last)

    def feet(self, step: np.ndarray) -> HairFeet:
        """What each hair does at a step of its own."""
        low, high = int(step.min()), int(step.max()) + 1
        kept = self._last
        if kept is None or low < kept[0].start or high > kept[0].stop:
            kept = slice(low, high), self.rows(slice(low, high))
        steps, rows = kept
        each = step - steps.start, np.arange(len(step))
        return HairFeet(step, rows.across[each], rows.reach[each], rows.tone[each])

    def _tone(self, steps: slice, dry: np.ndarray) -> np.ndarray:
        """The density each hair was dipped to, less what it has lost, before it is made uneven."""
        dip = self._stroke.dip
        belly = dip.ink if dip.belly is None else dip.belly
        tone = belly + (dip.ink - belly) * np.minimum(1.15 * (1 - np.abs(self.place)), 1)
        tone = tone * (1 + dip.edge * self.place) * (1 - 0.18 * np.minimum(dry, 1))
        if dip.ends:
            tone = tone * (1 + dip.ends * np.exp(-(self._from_ends(steps) ** 2)))
        return tone

    def _from_ends(self, steps: slice) -> np.ndarray:
        """How far each hair's own mark is from the nearer of its ends, over the reach of an end."""
        path = self._path

        def gone(at: slice | int) -> np.ndarray:
            behind = path.trail[at] * (1 - np.abs(path.lean[at]))
            return np.asarray(path.run[at])[..., None] - np.asarray(behind)[..., None] * self.back

        near = np.minimum(gone(steps) - gone(0), gone(-1) - gone(steps))
        return near / (_ENDS * self._stroke.tuft.width_px)


def _dealt(
    where: np.ndarray, cells: tuple[int, ...], weights: tuple[float, ...], rng: np.random.Generator
) -> np.ndarray:
    """One number a hair, alike in neighbours, from noises of several sizes across the brush."""
    parts = [
        weight * wander(where * count, rng, count + 2)
        for count, weight in zip(cells, weights, strict=True)
    ]
    return np.sum(parts, axis=0, dtype=F32)


def _woven(weaves: list[tuple[float, Weave]], run: np.ndarray) -> np.ndarray:
    """Several weaves added by their weights."""
    total = np.zeros((len(run), 1), F32)
    for weight, weave in weaves:
        total = total + F32(weight) * weave.at(run)
    return total
