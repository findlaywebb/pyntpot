"""People caught in the rain, for a print: an umbrella, a straw cape, two under one mat, and a raftsman.

Each is drawn on a `Drawing` of `block_print_kit.py`, the far parts first, with its feet at a place and its height
in full-size pixels. They are seen from behind and a little above, so that what they shelter under hides their faces.
None is anyone in particular.

It is a helper, not a picture.
"""

import dataclasses
import math
from itertools import pairwise

import numpy as np
from block_print_kit import Drawing, along, oval, ribbon


@dataclasses.dataclass(frozen=True)
class Walker:
    """Where someone's feet are, how tall they are, and which way they go: 1 for the right, -1 for the left."""

    x: float
    y: float
    tall: float
    way: int = 1

    def at(self, places: np.ndarray | list[tuple[float, float]]) -> np.ndarray:
        """Places on the body, as shares of its height from the feet, ahead and up."""
        across, up = np.asarray(places, float).T
        return np.stack([self.x + self.way * across * self.tall, self.y - up * self.tall], axis=1)


def legs(page: Drawing, who: Walker, stride: float) -> None:
    """Two bare legs, the far one bent, with a sandal under each."""
    for hip, foot, knee, lift in ((-0.03, -stride, -0.02, 0.05), (0.04, stride, 0.10, 0.0)):
        middle = (0.5 * (hip + foot) + knee, 0.21 + 0.5 * lift)
        line = along([tuple(p) for p in who.at([(hip, 0.44), middle, (foot, 0.03 + lift)])], 9)
        wide = who.tall * np.array([0.11, 0.105, 0.10, 0.085, 0.09, 0.09, 0.075, 0.055, 0.05])
        page.lay("bare", ribbon(line, wide))
        sole = who.at([(foot - 0.045, 0.045 + lift), (foot + 0.085, 0.022 + lift)])
        toe = who.at([(foot + 0.09, 0.0 + lift), (foot - 0.045, 0.012 + lift)])
        page.lay("timber", np.concatenate([sole, toe]))


def robe(page: Drawing, who: Walker, colour: str, hem: float) -> None:
    """A tucked-up robe with a sash, leaning into the weather."""
    page.lay(
        colour,
        who.at(
            [
                (0.02, 0.86),
                (0.17, 0.78),
                (0.19, 0.60),
                (0.15, 0.52),
                (0.20, hem + 0.05),
                (0.10, hem),
                (0.0, hem + 0.025),
                (-0.13, hem - 0.01),
                (-0.15, 0.50),
                (-0.12, 0.62),
                (-0.10, 0.80),
            ]
        ),
    )
    page.lay("timber", who.at([(-0.135, 0.57), (0.165, 0.60), (0.155, 0.53), (-0.145, 0.50)]))
    for ahead, falls in ((-0.06, -0.09), (0.04, 0.03), (0.10, 0.14)):
        page.score(
            who.at([(ahead, 0.49), (0.5 * (ahead + falls) + 0.01, 0.42), (falls, hem + 0.05)])
        )


def umbrella(page: Drawing, who: Walker, colour: str, tilt: float) -> None:
    """An oiled-paper umbrella held low: a shallow cone, its rim in scallops between the ribs."""
    turn, half, ribs = who.way * tilt, 0.47 * who.tall, 11
    middle = who.at([(0.06, 0.80)])[0]
    angle = np.linspace(math.pi, 0, ribs)
    rim = np.stack([half * np.cos(angle), 0.30 * half * np.sin(angle)], axis=1)
    under = []
    for near, far in pairwise(rim):
        under += [near, 0.5 * (near + far) - np.array([0.0, 0.035 * half])]
    peak = np.array([0.0, -0.62 * half])
    left = along([(-half, 0.0), (-0.55 * half, -0.36 * half), (0.0, float(peak[1]))], 10)
    right = left[::-1] * np.array([-1.0, 1.0])
    spin = np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]])
    page.score(
        (np.array([[0.0, -0.2 * half], [0.02 * half, 0.85 * half]]) @ spin) + middle, wide=5.0
    )
    outline = np.concatenate([left, right[1:], np.array([rim[-1], *under[::-1]])])
    page.lay(colour, outline @ spin + middle)
    for end in rim[1:-1]:
        bow = 0.5 * (peak + end) + np.array([0.10 * end[0], -0.05 * half])
        line = along([tuple(peak), tuple(bow), tuple(end)], 8)
        page.score(line @ spin + middle, wide=2.4)
    cap = oval(0, float(peak[1]) + 2, 0.13 * half, 0.10 * half, 8)
    page.lay("timber", cap @ spin + middle)


def cape(page: Drawing, who: Walker, rng: np.random.Generator) -> None:
    """A cape of straw and a wide hat."""
    hem = np.linspace(-0.27, 0.26, 17)
    ragged = [
        (float(a), 0.36 + 0.035 * (n % 2) + rng.uniform(-0.015, 0.015)) for n, a in enumerate(hem)
    ]
    page.lay("straw", who.at([(0.05, 0.92), (-0.13, 0.84), *ragged, (0.18, 0.80)]))
    for ahead in np.linspace(-0.2, 0.2, 8):
        starts = rng.uniform(0.60, 0.78)
        page.score(
            who.at([(0.55 * ahead + 0.02, starts), (ahead, rng.uniform(0.42, 0.5))]), wide=2.4
        )
    page.lay(
        "straw",
        who.at(
            [(-0.27, 0.82), (-0.10, 0.93), (0.05, 1.03), (0.18, 0.94), (0.33, 0.84), (0.03, 0.79)]
        ),
    )
    for ahead in (-0.14, -0.02, 0.09, 0.20):
        page.score(who.at([(0.05, 1.01), (ahead, 0.82)]), wide=2.2)


def under_an_umbrella(
    page: Drawing, who: Walker, colours: tuple[str, str], *, stride: float = 0.17, tilt: float = 0.2
) -> None:
    """Someone in a robe hurrying under an umbrella; `colours` are the robe's and the umbrella's."""
    legs(page, who, stride)
    robe(page, who, colours[0], 0.33)
    umbrella(page, who, colours[1], tilt)


def in_a_cape(
    page: Drawing, who: Walker, rng: np.random.Generator, *, stride: float = 0.15
) -> None:
    """Someone in straw."""
    legs(page, who, stride)
    cape(page, who, rng)


def under_a_mat(page: Drawing, who: Walker) -> None:
    """Two people running under one mat, which hides them to the waist."""
    behind = dataclasses.replace(who, x=who.x - 0.40 * who.way * who.tall, y=who.y + 6)
    for one, colour, stride in ((who, "robe", 0.18), (behind, "wear", 0.14)):
        legs(page, one, stride)
        robe(page, one, colour, 0.34)
    page.lay(
        "straw",
        who.at(
            [
                (-0.72, 0.74),
                (-0.60, 0.96),
                (-0.15, 1.05),
                (0.22, 0.98),
                (0.34, 0.76),
                (0.12, 0.70),
                (-0.30, 0.73),
            ]
        ),
    )
    for up in (0.79, 0.85, 0.91):
        bend = 0.05 * (up - 0.7)
        page.score(who.at([(-0.68, up), (-0.2, up + 0.06 + bend), (0.28, up + 0.01)]), wide=2.2)


def raft(page: Drawing, who: Walker, rng: np.random.Generator) -> None:
    """A raft of logs, seen from above and behind, and the man in straw who poles it."""
    for n in range(5):
        y = who.y - 34 + 13 * n
        ends = np.array([-190 + 9 * n, 175 + 6 * n]) + rng.uniform(-14, 14, 2)
        log = np.array([(ends[0], y + 14), (ends[1], y - 14)]) + np.array([who.x, 0.0])
        page.lay("timber", ribbon(np.linspace(log[0], log[1], 6), 12.5))
    pole = who.at([(-0.62, 1.22), (0.75, -0.55)])
    in_a_cape(page, who, rng, stride=0.1)
    page.lay("timber", ribbon(np.linspace(pole[0], pole[1], 6), 6.0), line=2.0)
