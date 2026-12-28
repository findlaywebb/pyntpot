"""How a bar-tailed godwit is made: its outline, its bill and legs, and every feather that shows, in units of its own.

The bird is a male in his breeding dress, walking to the left, drawn for this picture from what photographs of many of them have in
common and from none of them. It is 1,000 units from the tip of the bill to the tips of the wings; x runs to the right and y
down. `BODY` is its outline without the bill or legs. `feathers` gives a `Feather` for each one that shows, those behind first, because on a bird the
feathers nearer the head lie over those behind them.

It is a helper, not a picture: `godwit_study` paints it.
"""

import dataclasses
import math

import numpy as np

#: The outline: from over the bill, over the crown and down the back to the wing tips, and home under the belly.
BODY = (
    (256, -288), (272, -322), (306, -346), (346, -340), (378, -304), (398, -250), (430, -196), (486, -160),
    (560, -136), (640, -106), (730, -70), (820, -34), (905, -2), (985, 28), (930, 44), (872, 60),
    (810, 82), (744, 106), (670, 132), (590, 146), (508, 134), (436, 96), (380, 36), (346, -36),
    (328, -108), (314, -172), (298, -216), (276, -240), (252, -256),
)  # fmt: skip
#: What is red: the head, the neck, the breast and all that is below the wing.
RED = (
    (252, -256), (256, -288), (272, -322), (306, -346), (346, -340), (378, -304), (398, -250), (430, -196),
    (466, -168), (446, -138), (418, -96), (424, -46), (474, 6), (548, 48), (650, 70), (752, 74), (838, 58),
    (872, 60), (810, 82), (744, 106), (670, 132), (590, 146), (508, 134), (436, 96), (380, 36), (346, -36),
    (328, -108), (314, -172), (298, -216), (276, -240),
)  # fmt: skip
#: The bill's upper edge and its lower one, from the face to the tip: a long bill that turns up a very little.
BILL = (
    ((262, -286), (206, -262), (148, -238), (86, -214), (18, -193)),
    ((250, -258), (200, -240), (144, -221), (84, -204), (18, -190)),
)
#: The eye.
EYE = (298, -296)
#: The two legs, from the belly down: the thigh, the joint that bends backward, and the foot.
LEGS = (((562, 143), (588, 234), (560, 396)), ((636, 139), (690, 222), (668, 372)))
#: The toes of either foot, as long as they are and which way they point, in degrees with y down.
TOES = (
    ((560, 396), ((66, 176), (62, 158), (56, 196), (16, 12))),
    ((668, 372), ((60, 132), (58, 152), (48, 112), (15, 38))),
)


@dataclasses.dataclass(frozen=True)
class Feather:
    """One feather that shows: where it grows, which way it lies, how long and wide it is, and what it is.

    `kind` is `"scapular"`, dark with rufous notches; `"covert"`, grey brown with a pale edge; `"tertial"`, long and notched;
    `"primary"`, the dark tip of the folded wing; or `"tail"`, barred.
    """

    root: tuple[float, float]
    lies: float
    long: float
    wide: float
    kind: str
    dark: float
    bend: float

    def outline(self, share: float = 1.0) -> np.ndarray:
        """Its edge, or that of a smaller feather within it, from the root round the tip and back."""
        up = np.array([0, 0.18, 0.42, 0.66, 0.84, 0.95, 1.0])
        half = np.array([0.42, 0.78, 1.0, 0.94, 0.68, 0.36, 0.0]) * self.wide / 2
        reach = 1 - (1 - share) * 0.45
        across = np.concatenate([half, -half[-2::-1]]) * share
        along = np.concatenate([up, up[-2::-1]]) * reach
        return self.at(along, across)

    def at(self, along: np.ndarray, across: np.ndarray) -> np.ndarray:
        """Places on it: a share of its length from the root, and units to one side of its shaft."""
        turn = math.radians(self.lies) + self.bend * (along - 0.5)
        middle = np.cumsum(np.diff(along, prepend=0) * self.long * np.exp(1j * turn))
        out = middle + 1j * across * np.exp(1j * turn)
        return np.stack([self.root[0] + out.real, self.root[1] + out.imag], 1)


@dataclasses.dataclass(frozen=True)
class Row:
    """Feathers of one kind side by side: from the first root to the last, how many, how they lie, and how long and wide they grow."""

    first: tuple[float, float]
    last: tuple[float, float]
    count: int
    lies: tuple[float, float]
    long: tuple[float, float]
    wide: tuple[float, float]
    kind: str
    sag: float = 0.0

    def feathers(self, rng: np.random.Generator) -> list[Feather]:
        """Them all, the last one first, each a little off its place."""
        out = []
        for n in reversed(range(self.count)):
            t = n / max(self.count - 1, 1)
            x = self.first[0] + t * (self.last[0] - self.first[0]) + rng.normal(0, 5.5)
            y = self.first[1] + t * (self.last[1] - self.first[1]) + self.sag * 4 * t * (1 - t)
            lies, long, wide = (a + t * (b - a) for a, b in (self.lies, self.long, self.wide))
            out.append(
                Feather(
                    root=(x, y + rng.normal(0, 3.4)),
                    lies=lies + rng.normal(0, 5.0),
                    long=long * rng.uniform(0.80, 1.18),
                    wide=wide * rng.uniform(0.80, 1.12),
                    kind=self.kind,
                    dark=float(rng.uniform(0.72, 1.0)),
                    bend=float(rng.normal(0.0, 0.14)),
                )
            )
        return out


#: Every row that shows, those behind first.
ROWS = (
    Row((812, 14), (822, 24), 3, (-2, 0), (142, 128), (20, 18), "tail"),
    Row((808, -12), (822, 12), 4, (10, 4), (178, 150), (20, 18), "primary"),
    Row((636, -58), (660, 28), 5, (14, 5), (196, 172), (40, 30), "tertial"),
    Row((470, 22), (690, 62), 9, (12, 4), (74, 96), (25, 24), "covert", 8),
    Row((440, -10), (668, 30), 10, (14, 6), (58, 74), (26, 26), "covert", 10),
    Row((420, -42), (640, 0), 11, (18, 8), (42, 60), (22, 25), "covert", 10),
    Row((432, -72), (664, -30), 10, (22, 10), (58, 98), (26, 33), "scapular", 6),
    Row((438, -104), (640, -62), 10, (22, 13), (50, 88), (24, 32), "scapular", 4),
    Row((446, -132), (616, -92), 9, (22, 15), (42, 72), (20, 27), "scapular", 0),
    Row((452, -156), (590, -120), 8, (18, 15), (32, 54), (15, 21), "scapular", -4),
)  # fmt: skip


def feathers(seed: int) -> list[Feather]:
    """Every feather of the wing, the back and the tail, those that lie undermost first."""
    rng = np.random.default_rng(seed)
    return [feather for row in ROWS for feather in row.feathers(rng)]


def streaks(seed: int) -> list[np.ndarray]:
    """Short strokes: the crown's streaks, the line through the eye, the nape, and a few feathers of the breast and the flank."""
    rng = np.random.default_rng(seed + 11)
    out = [np.array([(262, -276), (280, -286)]), np.array([(312, -292), (346, -284), (364, -270)])]
    for _ in range(46):
        t = rng.uniform(0, 1)
        at = np.array([274 + 86 * t, -318 - 20 * math.sin(math.pi * t) + rng.uniform(0, 14)])
        out.append(np.stack([at, np.add(at, (12 + 6 * t, 1.0 + 13 * (t - 0.45)))]))
    for _ in range(54):
        t = rng.uniform(0, 1)
        at = np.array([352 + 78 * t + rng.normal(0, 8), -284 + 122 * t])
        out.append(np.stack([at, np.add(at, (6 + 8 * t, 13.0))]))
    for _ in range(40):
        t = rng.uniform(0, 1)
        at = np.array([470 + 330 * t, 78 + 26 * math.sin(math.pi * t) + rng.normal(0, 14)])
        out.append(np.stack([at, np.add(at, (17, 4 - 9 * t))]))
    return out


#: The feathers that hang over the top of a leg, from the belly: where each point of their edge is from the leg's top.
_TUFT = (
    (-21, -14),
    (-17, 2),
    (-11, 9),
    (-8, 6),
    (-4, 17),
    (-1, 12),
    (4, 25),
    (7, 14),
    (11, 17),
    (13, 5),
    (21, 0),
    (24, -14),
)


def tufts() -> list[np.ndarray]:
    """The belly's feathers over the top of each leg, as shapes."""
    return [np.add(leg[0], _TUFT) for leg in LEGS]


def tuft_lines() -> list[np.ndarray]:
    """The strokes a pen gives those feathers: one down to each of their points."""
    tips = _TUFT[2::2]
    return [
        np.add(leg[0], ((0.6 * x - 2, y - 13), (x, y + 1))) for leg in LEGS for x, y in tips[:-1]
    ]


def curve(knots: object, *, closed: bool = False, each: int = 10) -> np.ndarray:
    """A smooth line through some points, `each` steps between two of them (Catmull and Rom's)."""
    p = np.asarray(knots, np.float64)
    ends = (p[-1:], p[:2]) if closed else (2 * p[:1] - p[1:2], 2 * p[-1:] - p[-2:-1])
    q = np.concatenate([ends[0], p, ends[1]])
    t = np.linspace(0, 1, each, endpoint=False)[:, None]
    parts = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:], strict=False):
        bent = (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3
        parts.append(0.5 * (2 * b + (c - a) * t + bent))
    line = np.concatenate(parts)
    return line if closed else np.concatenate([line, p[-1:]])
