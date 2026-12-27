"""Draw the dog rose, `Rosa canina`, as `dog-rose.svg`: a flowering spray and its parts, in millimetres.

The leaves and the open flowers are bent sheets in space, seen from in front, so that a leaflet that turns away is
narrowed as it should be and shows its paler back. Everything else is drawn flat. It is a drawing of the kind, by the
characters a flora gives (five to seven toothed leaflets, hooked prickles, five notched petals, two sepals lobed on both sides, two on
neither and one on one side, a smooth red hip without its sepals), and of no one bush.

Each part has a class: `blade upper`, `blade under`, `vein mid`, `vein side`, `petal face`, `petal back`, `turned`,
`filament`, `anther`, `stem`, `prickle`, `sepal`, `cup`, `hip`, `seed`; each figure is a group with an id, and what
is painted by itself in the shoot is a group of class `piece`, from the back to the front.
Run it with `uv run python examples/pictures/data/nature/make_rose.py`.
"""

import dataclasses
from pathlib import Path

import numpy as np

WIDE, HIGH = 216.0, 296.0
#: A petal that comes forward more than this was cut away with the near half of the flower.
BEHIND = 0.35
#: How far a leaflet is rolled about its midrib, more or less.
ROLL = 0.75
#: How far along a tooth its point is: they lean towards the tip.
POINT = 0.78
#: One anther in so many has shed its pollen, and is brown.
SHED = 0.3
#: Half a leaflet's width along it, and half a petal from its claw to its notch, as (across, along).
LEAF = np.array(
    [
        [0, 0.0],
        [0.05, 0.62],
        [0.16, 0.90],
        [0.36, 1.0],
        [0.58, 0.86],
        [0.78, 0.54],
        [0.92, 0.20],
        [1, 0.0],
    ]
)
PETAL = np.array(
    [
        [0.03, 0.0],
        [0.07, 0.04],
        [0.19, 0.2],
        [0.35, 0.42],
        [0.5, 0.66],
        [0.565, 0.84],
        [0.5, 0.98],
        [0.34, 1.05],
        [0.16, 1.03],
        [0.05, 0.965],
        [0, 0.93],
    ]
)


def smooth(points: object, count: int = 60) -> np.ndarray:
    """A curve through points, by their own spacing (a centripetal spline, near enough)."""
    given = np.asarray(points, float)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(given[:, :2], axis=0).T) + 1e-9)])
    slope = np.gradient(given, run, axis=0)
    at = np.linspace(0, run[-1], count)
    k = np.clip(np.searchsorted(run, at, side="right") - 1, 0, len(run) - 2)
    h = run[k + 1] - run[k]
    t = ((at - run[k]) / h)[:, None]
    h = h[:, None]
    return (
        given[k] * (2 * t**3 - 3 * t**2 + 1)
        + slope[k] * h * (t**3 - 2 * t**2 + t)
        + given[k + 1] * (3 * t**2 - 2 * t**3)
        + slope[k + 1] * h * (t**3 - t**2)
    )


def unit(vector: object) -> np.ndarray:
    """A direction, of length 1."""
    given = np.asarray(vector, float)
    return given / np.linalg.norm(given)


#: The files are in tenths of a millimetre, though everything here is worked in millimetres.
TENTHS = 10


def _path(points: np.ndarray) -> str:
    """Path data through some points."""
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in np.asarray(points)[:, :2] * TENTHS)


@dataclasses.dataclass
class Sketch:
    """The parts of one figure as they are drawn, from back to front."""

    out: list[str] = dataclasses.field(default_factory=list)

    def shape(
        self, points: np.ndarray, kind: str, fill: str = "#ffffff", ink: str | None = None
    ) -> None:
        """A filled part."""
        d = _path(points) + "Z"
        edge = f' stroke="{ink}" stroke-width="{TENTHS}"' if ink is not None else ""
        self.out.append(f'<path class="{kind}" d="{d}" fill="{fill}"{edge}/>')

    def line(self, points: np.ndarray, kind: str, ink: str, wide: float = 0.15) -> None:
        """A line."""
        d = _path(points)
        self.out.append(
            f'<path class="{kind}" d="{d}" fill="none" stroke="{ink}" stroke-width="{wide * TENTHS:.2g}"/>'
        )

    def open(self, kind: str) -> None:
        """Begin a group."""
        self.out.append(f'<g class="{kind}">')

    def close(self) -> None:
        """End a group."""
        self.out.append("</g>")


@dataclasses.dataclass(frozen=True)
class Frame:
    """A place in space and three directions there: along, across and up out of the leaf."""

    at: np.ndarray
    along: np.ndarray
    across: np.ndarray
    up: np.ndarray

    @classmethod
    def of(cls, at: object, along: object, up: object) -> "Frame":
        """A frame that points along one way with its face as near another as it can be."""
        t = unit(along)
        n = np.asarray(up, float)
        n = unit(n - (n @ t) * t)
        return cls(np.asarray(at, float), t, np.cross(n, t), n)


def leaflet(
    sketch: Sketch, frame: Frame, long: float, *, fold: float, droop: float, seed: int
) -> None:
    """One toothed leaflet: its two halves, folded along the midrib and bent over along it, and its veins."""
    rng = np.random.default_rng(seed)
    half = long * rng.uniform(0.25, 0.29)
    twist = rng.normal(0, 0.12)

    def bent(across: np.ndarray, along: np.ndarray) -> np.ndarray:
        """A place on the flat leaflet, -1 to 1 across and 0 to 1 along, in space."""
        turn = droop * along
        run, sink = long * np.sin(turn) / droop, long * (1 - np.cos(turn)) / droop
        lift = (
            np.abs(across) * half * np.sin(fold)
            + 0.35 * np.sin(along * 21 + 3 * np.sign(across)) * across**2
        )
        side = across * half * np.cos(fold)
        spin = twist * along
        side, lift = (
            side * np.cos(spin) - lift * np.sin(spin),
            side * np.sin(spin) + lift * np.cos(spin),
        )
        return (
            frame.at
            + run[:, None] * frame.along
            + side[:, None] * frame.across
            + (lift - sink)[:, None] * frame.up
        )

    halves = []
    pairs = int(rng.integers(7, 10))
    for flip in (-1, 1):
        teeth = int(rng.integers(14, 18))
        s = np.linspace(0, 1, teeth * 12)
        tooth = (s * teeth) % 1
        size = 0.085 + 0.05 * rng.random(teeth + 1)[(s * teeth).astype(int)]
        saw = (
            np.where(tooth < POINT, tooth / POINT, (1 - tooth) / (1 - POINT))
            * size
            * np.clip((s - 0.07) * 9, 0, 1)
            * np.clip((1 - s) * 6, 0, 1)
        )
        edge = bent(flip * (profile(s) * 0.95 + saw), s + 0.022 * saw / 0.1)
        rib = bent(np.zeros(30), np.linspace(1, 0, 30))
        ring = np.concatenate([edge, rib])
        x, y = ring[:, 0], ring[:, 1]
        area = 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
        halves.append(
            (float(ring[:, 2].mean()), ring, "upper" if area * flip < 0 else "under", flip)
        )
    sketch.open("leaflet")
    for _, ring, face, _flip in sorted(halves, key=lambda half: half[0]):
        sketch.shape(ring, f"blade {face}", "#5f7f4a" if face == "upper" else "#9db28e", "#3c5234")
    for _, _, face, flip in halves:
        for n in range(pairs):
            root = 0.07 + 0.80 * (n + 0.3 * rng.random()) / pairs
            s = np.linspace(0, 1, 12)
            along = root + (0.19 + 0.05 * (1 - root)) * s**1.15
            across = flip * s * 0.93 * profile(np.clip(along, 0, 1)) * (1 - 0.05 * rng.random())
            sketch.line(bent(across, np.clip(along, 0, 0.99)), f"vein side {face}", "#4a6440", 0.10)
    sketch.line(bent(np.zeros(30), np.linspace(-0.04, 0.985, 30)), "vein mid", "#7f9468", 0.22)
    sketch.close()


def profile(along: np.ndarray) -> np.ndarray:
    """Half a leaflet's width along it, 0 to 1."""
    fine = smooth(LEAF, 200)
    return np.interp(along, fine[:, 0], np.clip(fine[:, 1], 0, None))


def leaf(sketch: Sketch, frame: Frame, long: float, pairs: int, *, sag: float, seed: int) -> None:
    """A whole leaf: its stalk, with the stipules winged along its foot, and two or three pairs of leaflets and one at the end."""
    rng = np.random.default_rng(seed)
    s = np.linspace(0, 1, 40)
    bend = sag * s
    line = (
        frame.at
        + long * (np.sin(bend) / sag)[:, None] * frame.along
        - (long * (1 - np.cos(bend)) / sag)[:, None] * frame.up
    )
    stops = np.linspace(0.44, 0.80, pairs)
    todo = []
    for n, stop in enumerate(stops):
        k = int(stop * 39)
        way = unit(line[min(k + 1, 39)] - line[k - 1])
        up = Frame.of(line[k], way, frame.up).up
        for flip in (-1, 1):
            out = unit(
                way * rng.uniform(0.55, 0.75) + flip * frame.across + up * rng.uniform(-0.05, 0.28)
            )
            size = long * (0.44 + 0.05 * n) * rng.uniform(0.92, 1.05)
            todo.append(
                (
                    Frame.of(line[k] + out * 0.8, out, up + ROLL * frame.across * rng.normal(0, 1)),
                    size,
                )
            )
    way = unit(line[-1] - line[-3])
    todo.append((Frame.of(line[-1] + way * 0.5, way, frame.up), long * 0.60))
    sketch.open("leaf")
    todo.sort(key=lambda one: one[0].at[2] + one[0].along[2] * one[1] / 2)
    for n, (own, size) in enumerate(todo):
        leaflet(
            sketch,
            own,
            size,
            fold=rng.uniform(0.18, 0.5),
            droop=rng.uniform(0.10, 0.60),
            seed=seed * 17 + n,
        )
    ribbon(sketch, line, 0.75, 0.5, "stalk", "#8a8a52")
    for flip in (-1, 1):
        t = np.linspace(0, 0.30, 16)
        foot = line[(t * 39).astype(int)]
        wing = np.interp(t / 0.30, (0, 0.25, 0.7, 1), (0.5, 1.3, 1.7, 1.9)) * (
            1 + 0.2 * rng.random()
        )
        tip = foot[-1] + 2.4 * frame.along + flip * 2.7 * frame.across
        ring = np.concatenate(
            [
                foot,
                [foot[-1] + flip * 0.5 * frame.across, tip],
                (foot + flip * wing[:, None] * frame.across)[::-1],
            ]
        )
        sketch.shape(ring, "stipule", "#8fa06a", "#4c6038")
    sketch.close()


def ribbon(
    sketch: Sketch, line: np.ndarray, wide: float, thin: float, kind: str, fill: str
) -> None:
    """A stem or a stalk, from `wide` at its foot to `thin` at its end."""
    flat = np.asarray(line)[:, :2]
    way = np.gradient(flat, axis=0)
    way = way / np.hypot(*way.T)[:, None]
    side = np.stack([-way[:, 1], way[:, 0]], -1) * np.linspace(wide, thin, len(flat))[:, None] / 2
    sketch.shape(np.concatenate([flat + side, (flat - side)[::-1]]), kind, fill)
    for edge in (flat + side, flat - side):
        sketch.line(edge, "edge", "#4c5230", 0.16)


def prickle(
    sketch: Sketch, line: np.ndarray, at: float, side: int, size: float, stem: float
) -> None:
    """A hooked prickle: a broad foot along the stem, and a point that turns back down it."""
    flat = np.asarray(line)[:, :2]
    k = int(at * (len(flat) - 2)) + 1
    way = unit(flat[min(k + 1, len(flat) - 1)] - flat[k - 1])
    out = side * np.array([-way[1], way[0]])
    foot = flat[k] + out * stem * 0.38
    arc = np.array(
        [
            [0.75, 0],
            [0.42, 0.34],
            [0.05, 0.78],
            [-0.42, 1.12],
            [-0.72, 1.2],
            [-0.34, 0.86],
            [-0.28, 0.45],
            [-0.62, 0.0],
        ]
    )
    ring = foot + (smooth(arc, 40)[:, :1] * way + smooth(arc, 40)[:, 1:] * out) * size
    sketch.shape(ring, "prickle", "#b0714f", "#5c3426")


@dataclasses.dataclass(frozen=True)
class Bloom:
    """An open flower: where its middle is, which way it looks, its petals' length, and how far each is raised at its foot and at its edge."""

    at: np.ndarray
    axis: np.ndarray
    long: float
    foot: float = 0.55
    edge: float = -0.05
    turn: float = 0.3
    seed: int = 1


def petal_sheet(
    bloom: Bloom, n: int, flat: np.ndarray, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """Places on a flat petal, (across, along), in space on the flower's nth, and the way that petal goes out."""
    axis = unit(bloom.axis)
    first = unit(np.cross(axis, (0.31, 0.95, 0.02)))
    second = np.cross(axis, first)
    a = bloom.turn + n * 2 * np.pi / 5
    out = np.cos(a) * first + np.sin(a) * second
    side = np.cross(axis, out)
    lift, lean = rng.normal(0, 0.09, 2)
    q = np.linspace(0, 1.15, 60)
    slope = bloom.foot + (bloom.edge - bloom.foot) * q**0.8 + lift
    run = np.concatenate([[0], np.cumsum(np.cos(slope))[:-1]]) * (q[1] - q[0])
    rise = np.concatenate([[0], np.cumsum(np.sin(slope))[:-1]]) * (q[1] - q[0])
    across, along = flat[:, 0] * 1.08, flat[:, 1]
    wave = (
        0.035 * np.sin(9 * across + 2.4 * n) * along**2
        + 0.42 * across**2 * along * (bloom.foot + 0.25)
        + lean * across * along
    )
    r, h = np.interp(along, q, run), np.interp(along, q, rise) + wave
    places = bloom.at + bloom.long * (r[:, None] * out + across[:, None] * side + h[:, None] * axis)
    return places, out


def flower(sketch: Sketch, bloom: Bloom) -> None:
    """The flower: sepals behind, petals from the farthest to the nearest, then the stamens round the stigmas."""
    axis = unit(bloom.axis)
    half = smooth(PETAL, 70)
    whole = np.concatenate([half, (half * (-1, 1))[::-1][1:]])
    faced = axis[2] > 0
    petals = []
    for n in range(5):
        near = float(
            (np.cos(bloom.turn + n * 2 * np.pi / 5) * np.cross(axis, (0.31, 0.95, 0.02)))[2]
        )
        rng = np.random.default_rng(bloom.seed * 10 + n)
        ring, out = petal_sheet(bloom, n, whole, rng)
        petals.append((float(ring[:, 2].mean()) + 0 * near, n, ring, out))
    petals.sort(key=lambda one: one[0])
    sketch.open("flower")
    if faced:
        for n in range(5):
            _sepal_behind(sketch, bloom, n)
    middle = 0 if faced else 3
    for place, (_, n, ring, _) in enumerate(petals):
        if place == middle and not faced:
            stamens(sketch, bloom)
        _petal(sketch, bloom, n, ring, "face" if faced else "back" if place >= middle else "face")
    if faced:
        stamens(sketch, bloom)
    sketch.close()


def _petal(sketch: Sketch, bloom: Bloom, n: int, ring: np.ndarray, side: str) -> None:
    """One petal, its veins, and on some the edge that has turned over."""
    sketch.open("petal")
    sketch.shape(ring, f"petal {side}", "#f0c4c8" if side == "face" else "#e6a6b2", "#a8707c")
    for f in np.linspace(-0.88, 0.88, 13):
        q = np.linspace(0.05, 0.96 - 0.05 * abs(f), 22)
        wide = np.interp(q, *smooth(PETAL[:8], 60)[:, ::-1].T)
        flat = np.stack([f * wide * (0.35 + 0.65 * q**0.3), q], -1)
        sketch.line(
            petal_sheet(bloom, n, flat, np.random.default_rng(bloom.seed * 10 + n))[0],
            "vein petal",
            "#cf8f9c",
            0.07,
        )
    if (n + bloom.seed) % 2 == 0:
        half = smooth(PETAL, 70)
        flip = 1 if n % 4 else -1
        some = half[34:58] * (flip, 1)
        depth = 0.10 * np.sin(np.linspace(0, np.pi, 24)) ** 0.8
        inner = some - depth[:, None] * np.stack(
            [0.55 * flip * np.ones(24), 0.85 * np.ones(24)], -1
        )
        flat = np.concatenate([some, inner[::-1]])
        sketch.shape(
            petal_sheet(bloom, n, flat, np.random.default_rng(bloom.seed * 10 + n))[0],
            "turned",
            "#d9b4cc",
            "#a8707c",
        )
    sketch.close()


def _sepal_behind(sketch: Sketch, bloom: Bloom, n: int) -> None:
    """The tip of a sepal, seen in the gap between two petals."""
    axis = unit(bloom.axis)
    first = unit(np.cross(axis, (0.31, 0.95, 0.02)))
    second = np.cross(axis, first)
    a = bloom.turn + (n + 0.5) * 2 * np.pi / 5
    out = np.cos(a) * first + np.sin(a) * second
    side = np.cross(axis, out)
    s = np.linspace(0, 1, 14)
    wide = 0.075 * np.sin(np.pi * np.clip(s * 0.9 + 0.1, 0, 1)) + 0.012
    mid = bloom.at + bloom.long * (0.30 + 0.55 * s)[:, None] * out
    ring = np.concatenate(
        [
            mid + (wide * bloom.long)[:, None] * side,
            (mid - (wide * bloom.long)[:, None] * side)[::-1],
        ]
    )
    sketch.shape(ring, "sepal", "#8a9a66", "#4c6038")


def stamens(sketch: Sketch, bloom: Bloom) -> None:
    """The ring of stamens, each a thread with its anther, and the low dome of stigmas in the middle."""
    rng = np.random.default_rng(bloom.seed + 77)
    axis = unit(bloom.axis)
    first = unit(np.cross(axis, (0.31, 0.95, 0.02)))
    second = np.cross(axis, first)
    done = []
    for _ in range(74):
        a = rng.uniform(0, 2 * np.pi)
        out = np.cos(a) * first + np.sin(a) * second
        lean, long = rng.uniform(0.35, 1.25), bloom.long * rng.uniform(0.15, 0.29)
        foot = bloom.at + bloom.long * (0.075 * out + 0.03 * axis)
        s = np.linspace(0, 1, 9)[:, None]
        way = np.sin(lean) * out + np.cos(lean) * axis
        thread = foot + long * (s * way + 0.16 * np.sin(np.pi * s) * axis)
        done.append((float(thread[-1, 2]), thread, rng.uniform(0, np.pi), rng.uniform(0.75, 1.1)))
    for _, thread, _, _ in sorted(done, key=lambda one: one[0]):
        sketch.line(thread, "filament", "#d9b85a", 0.14)
    for _, thread, spin, size in sorted(done, key=lambda one: one[0]):
        t = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        long, wide = 0.82 * size, 0.46 * size * (0.8 + 0.2 * np.cos(2 * t))
        x, y = long * np.cos(t), wide * np.sin(t)
        ring = thread[-1, :2] + np.stack(
            [x * np.cos(spin) - y * np.sin(spin), x * np.sin(spin) + y * np.cos(spin)], -1
        )
        sketch.shape(ring, "anther", "#d99a2b" if rng.random() > SHED else "#a8651f", "#7a4a18")
    for _ in range(26):
        r, a = 0.062 * bloom.long * np.sqrt(rng.random()), rng.uniform(0, 2 * np.pi)
        at = bloom.at + r * (np.cos(a) * first + np.sin(a) * second) + 0.10 * bloom.long * axis
        t = np.linspace(0, 2 * np.pi, 10, endpoint=False)
        sketch.shape(
            at[:2] + 0.42 * np.stack([np.cos(t), np.sin(t)], -1), "stigma", "#c8c480", "#77803e"
        )


def bud(sketch: Sketch, foot: np.ndarray, way: np.ndarray, long: float, *, opened: float) -> None:
    """A bud on its cup: petals wrapped in a point, and the sepals, two of them bearded, standing off it as it opens."""
    way = unit(way)
    side = np.array([-way[1], way[0]])

    def at(points: object) -> np.ndarray:
        """Points across and along the bud, where 1 is its length, on the page."""
        given = np.asarray(points, float)
        return foot + long * (given[:, :1] * side + given[:, 1:] * way)

    sketch.open("bud")
    cone = smooth(
        [
            [-0.10, 0.30],
            [-0.26, 0.48],
            [-0.24, 0.72],
            [-0.06, 0.98],
            [0.03, 1.03],
            [0.12, 0.94],
            [0.25, 0.70],
            [0.25, 0.48],
            [0.10, 0.30],
        ],
        60,
    )
    sketch.shape(at(cone * (1 + 0.5 * opened, 1)), "petal back", "#dc93a4", "#a05f70")
    fold = smooth(
        [
            [-0.20, 0.42],
            [-0.12, 0.66],
            [0.02, 0.90],
            [0.03, 1.03],
            [0.14, 0.92],
            [0.26, 0.70],
            [0.24, 0.46],
            [0.08, 0.32],
        ],
        50,
    )
    sketch.shape(at(fold * (1 + 0.5 * opened, 1)), "petal back", "#e6a6b2", "#a05f70")
    for f in (-0.5, 0.0, 0.5):
        s = np.linspace(0.05, 0.92, 14)
        sketch.line(
            at(
                np.stack(
                    [
                        0.05 + f * 0.24 * np.sin(np.pi * s) ** 0.7 * (1 + 0.5 * opened),
                        0.34 + 0.62 * s,
                    ],
                    -1,
                )
            ),
            "vein petal",
            "#b9788a",
            0.08,
        )
    for n, (lean, lobed) in enumerate(((-0.95, True), (0.95, True), (0.12, False))):
        sepal(
            sketch,
            at([[lean * 0.10, 0.27]])[0],
            way + side * lean * (0.45 + 1.1 * opened),
            long * (0.86 - 0.06 * n),
            lobes=lobed,
            curl=lean * (0.5 + opened),
        )
    cup = smooth(
        [
            [-0.035, -0.02],
            [-0.085, 0.07],
            [-0.105, 0.17],
            [-0.075, 0.27],
            [0, 0.30],
            [0.075, 0.27],
            [0.105, 0.17],
            [0.085, 0.07],
            [0.035, -0.02],
        ],
        40,
    )
    sketch.shape(at(cup), "cup", "#7f9358", "#46582f")
    sketch.close()


def sepal(
    sketch: Sketch,
    foot: np.ndarray,
    way: np.ndarray,
    long: float,
    *,
    lobes: bool | str,
    curl: float = 0.0,
) -> None:
    """A sepal: a leafy blade drawn out to a point, with narrow lobes on both sides, on one or on neither."""
    way = unit(way)
    s = np.linspace(0, 1, 40)
    turn = np.arctan2(way[1], way[0]) + curl * s**1.6
    mid = foot + long * np.cumsum(np.stack([np.cos(turn), np.sin(turn)], -1), axis=0) / 40
    side = np.stack([-np.sin(turn), np.cos(turn)], -1)
    wide = long * (
        np.interp(
            s,
            (0, 0.12, 0.3, 0.55, 0.74, 0.87, 0.95, 1),
            (0.085, 0.108, 0.098, 0.048, 0.017, 0.026, 0.017, 0.0),
        )
    )
    if lobes:
        for flip in (-1, 1) if lobes is True else (1,):
            for k, size in ((11, 0.24), (16, 0.20), (21, 0.12)):
                root = mid[k] + flip * wide[k] * 0.6 * side[k]
                out = unit(
                    flip * side[k] + 0.75 * (mid[k + 1] - mid[k]) / np.hypot(*(mid[k + 1] - mid[k]))
                )
                t = np.linspace(0, 1, 10)[:, None]
                line = root + long * size * (t * out + 0.12 * t**2 * (0, 1))
                ribbon(sketch, line, long * 0.032, long * 0.008, "lobe", "#8a9a66")
    sketch.shape(
        np.concatenate([mid + wide[:, None] * side, (mid - wide[:, None] * side)[::-1]]),
        "sepal",
        "#8a9a66",
        "#46582f",
    )
    sketch.line(mid[1:-2], "vein mid", "#a9b684", 0.13)


def hip(
    sketch: Sketch,
    foot: np.ndarray,
    way: np.ndarray,
    long: float,
    *,
    cut: bool = False,
    seed: int = 1,
) -> None:
    """A ripe hip, or one cut down its length to show its wall and the seeds in their hairs."""
    way = unit(way)
    side = np.array([-way[1], way[0]])

    def at(points: object) -> np.ndarray:
        """Points across and along the hip on the page."""
        given = np.asarray(points, float)
        return foot + long * (given[:, :1] * side + given[:, 1:] * way)

    half = np.array(
        [
            [0.04, 0],
            [0.17, 0.05],
            [0.29, 0.22],
            [0.335, 0.46],
            [0.29, 0.72],
            [0.17, 0.91],
            [0.10, 0.965],
        ]
    )
    right = smooth(half, 40)
    whole = (
        np.concatenate([right, (right * (-1, 1))[::-1]])
        * (1 + 0.012 * np.sin(np.arange(80) * 0.17 + seed))[:, None]
    )
    sketch.open("fruit")
    crown = smooth(
        [
            [-0.11, 0.95],
            [-0.13, 1.0],
            [-0.05, 1.015],
            [0.0, 1.05],
            [0.05, 1.02],
            [0.13, 1.0],
            [0.11, 0.95],
        ],
        24,
    )
    sketch.shape(at(crown), "crown", "#6d5236", "#3d2c1c")
    sketch.shape(at(whole), "hip", "#c8372a", "#7a1f18")
    if cut:
        inner = np.concatenate([right, (right * (-1, 1))[::-1]]) * (0.70, 0.80) + (0, 0.115)
        sketch.shape(at(inner), "hollow", "#ecd9a8", "#a2622c")
        rng = np.random.default_rng(seed)
        spots = [
            (-0.10, 0.30),
            (0.09, 0.27),
            (0.0, 0.42),
            (-0.135, 0.50),
            (0.14, 0.46),
            (0.045, 0.60),
            (-0.07, 0.68),
            (0.12, 0.70),
            (0.02, 0.79),
        ]
        for x, y in spots:
            for _ in range(9):
                a = rng.uniform(0, 2 * np.pi)
                t = np.linspace(0, 1, 6)[:, None]
                hair = (
                    np.array([x, y])
                    + t * 0.10 * np.array([np.cos(a), np.sin(a)]) * rng.uniform(0.7, 1.2)
                    + 0.012 * np.sin(np.pi * t)
                )
                sketch.line(at(hair), "hair", "#b9a062", 0.07)
        for n, (x, y) in enumerate(spots):
            seed_at(
                sketch,
                at([[x, y]])[0],
                long * 0.155,
                rng.uniform(-0.6, 0.6) + np.arctan2(*way[::-1]) + 1.57,
                seed + n,
            )
    sketch.close()


def seed_at(sketch: Sketch, middle: np.ndarray, long: float, turn: float, seed: int) -> None:
    """One seed (an achene): bony, angled where it was pressed on its fellows, with a ridge down it."""
    rng = np.random.default_rng(seed + 50)
    ring = np.array(
        [
            [0, -0.5],
            [0.20, -0.36],
            [0.30, -0.05],
            [0.24, 0.28],
            [0.03, 0.5],
            [-0.20, 0.33],
            [-0.29, 0.0],
            [-0.20, -0.34],
        ]
    )
    ring = ring + rng.normal(0, 0.022, ring.shape)
    spin = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
    closed = smooth(np.concatenate([ring, ring[:1]]), 40)
    sketch.shape(middle + long * closed @ spin, "seed", "#d8b877", "#6f4f26")
    ridge = smooth([[0.02, -0.46], [0.07, -0.1], [0.02, 0.2], [0.02, 0.46]], 14)
    sketch.line(middle + long * ridge @ spin, "ridge", "#8a6a38", 0.12)


def cut_flower(sketch: Sketch, foot: np.ndarray, size: float) -> None:
    """A flower cut down the middle: the cup with the ovaries in it, the styles through its neck, stamens on its rim, and two petals."""
    rng = np.random.default_rng(5)

    def at(points: object) -> np.ndarray:
        """Points across and up from the stalk's end, on the page."""
        given = np.asarray(points, float)
        return foot + size * given * (1, -1)

    sketch.open("flower")
    for flip in (-1, 1):
        sepal(
            sketch,
            at([[flip * 0.13, 0.42]])[0],
            np.array([flip * 0.92, 0.42]),
            size * 0.62,
            lobes=flip < 0,
            curl=flip * 0.7,
        )
    bloom = Bloom(
        at=np.array([*at([[0, 0.46]])[0], 0.0]),
        axis=np.array([0.0, -0.90, 0.42]),
        long=size,
        foot=0.85,
        edge=0.30,
        seed=3,
        turn=0.0,
    )
    half = smooth(PETAL, 70)
    whole = np.concatenate([half, (half * (-1, 1))[::-1][1:]])
    rings = [
        (n, *petal_sheet(bloom, n, whole, np.random.default_rng(bloom.seed * 10 + n)))
        for n in range(5)
    ]
    for n, ring, out in sorted(rings, key=lambda one: one[2][2]):
        if out[2] < BEHIND:
            _petal(sketch, bloom, n, ring, "face")
    wall = smooth(
        [[0.04, 0.0], [0.13, 0.07], [0.185, 0.2], [0.165, 0.34], [0.12, 0.42], [0.15, 0.475]], 40
    )
    sketch.shape(at(np.concatenate([wall, (wall * (-1, 1))[::-1]])), "cup", "#8fa065", "#46582f")
    room = smooth(
        [[0.02, 0.055], [0.09, 0.10], [0.13, 0.2], [0.11, 0.32], [0.035, 0.42], [0.03, 0.48]], 40
    )
    sketch.shape(at(np.concatenate([room, (room * (-1, 1))[::-1]])), "hollow", "#e8dfae", "#7f8d4a")
    for x, y in (
        (-0.05, 0.12),
        (0.045, 0.11),
        (-0.085, 0.19),
        (0.0, 0.17),
        (0.08, 0.2),
        (-0.045, 0.255),
        (0.045, 0.27),
    ):
        t = np.linspace(0, 1, 12)[:, None]
        style = (
            np.array([x, y]) * (1 - t) ** 1.5
            + np.array([x * 0.25, 0.60]) * (1 - (1 - t) ** 1.5)
            + 0.02 * np.sin(np.pi * t) * (np.sign(x), 0)
        )
        sketch.line(at(style), "style", "#b9b070", 0.14)
        a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        sketch.shape(
            at(np.array([x, y]) + np.stack([0.022 * np.cos(a), 0.034 * np.sin(a)], -1)),
            "ovary",
            "#c9cf8e",
            "#66743a",
        )
        sketch.shape(
            at(np.array([x * 0.55, 0.61]) + 0.021 * np.stack([np.cos(a), np.sin(a)], -1)),
            "stigma",
            "#c8c480",
            "#77803e",
        )
    for n in range(30):
        flip = 1 if n % 2 else -1
        root = np.array([flip * rng.uniform(0.07, 0.145), 0.47])
        lean, long = rng.uniform(0.02, 1.0), rng.uniform(0.22, 0.42)
        t = np.linspace(0, 1, 9)[:, None]
        thread = root + long * (
            t * (flip * np.sin(lean), np.cos(lean)) + 0.12 * np.sin(np.pi * t) * (-flip, 0.3)
        )
        sketch.line(at(thread), "filament", "#d9b85a", 0.16)
        a, spin = np.linspace(0, 2 * np.pi, 14, endpoint=False), rng.uniform(0, np.pi)
        x, y = 0.034 * np.cos(a), 0.019 * np.sin(a)
        ring = thread[-1] + np.stack(
            [x * np.cos(spin) - y * np.sin(spin), x * np.sin(spin) + y * np.cos(spin)], -1
        )
        sketch.shape(at(ring), "anther", "#d99a2b" if n % 3 else "#a8651f", "#7a4a18")
    ribbon(
        sketch,
        at([[0.02, -0.55], [0.015, -0.3], [0, 0.02]]),
        size * 0.05,
        size * 0.06,
        "stem",
        "#7f8f52",
    )
    sketch.close()


def spray(sketch: Sketch) -> None:
    """The habit: an arching shoot with its prickles, four leaves, a flower seen in face, one from behind, and two buds."""
    shoot = smooth(
        [[73, 215, -6], [76, 192, -3], [82, 165, 0], [91, 138, 2], [106, 113, 3], [122, 96, 3]], 160
    )
    left = smooth([[93, 134, 2], [88, 112, 4], [76, 92, 6], [66, 79, 6]], 60)
    top = smooth([[113, 104, 3], [113, 84, 6], [105, 60, 8], [102, 44, 8]], 60)
    right = smooth([[122, 96, 3], [136, 86, 6], [146, 82, 8]], 40)
    low = smooth([[82, 165, 0], [66, 156, 4], [55, 146, 6]], 30)
    for foot, way, up, long, pairs, sag, seed in (
        (shoot[118], (0.93, 0.28, 0.12), (0.12, -0.42, 0.9), 46, 3, 0.55, 21),
        (left[22], (-0.94, 0.05, 0.10), (0.06, 0.62, -0.70), 40, 2, 0.75, 9),
        (top[26], (0.86, -0.46, 0.05), (0.25, -0.2, 0.93), 33, 2, 0.6, 14),
    ):
        sketch.open("piece")
        leaf(sketch, Frame.of(foot, way, up), long, pairs, sag=sag, seed=seed)
        sketch.close()
    sketch.open("piece")
    ribbon(sketch, left, 1.7, 1.3, "stem", "#84904f")
    ribbon(sketch, top, 1.7, 1.2, "stem", "#84904f")
    ribbon(sketch, low, 1.5, 1.1, "stem", "#84904f")
    ribbon(sketch, shoot, 4.0, 2.0, "stem", "#84904f")
    t = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    sketch.shape(
        shoot[0, :2] + np.stack([2.0 * np.cos(t), 0.75 * np.sin(t) + 0.12 * np.cos(t)], -1),
        "cut",
        "#dfe0b0",
        "#4c5230",
    )
    ribbon(sketch, right, 1.9, 1.5, "stem", "#84904f")
    for at, side, size in (
        (0.07, 1, 3.6),
        (0.19, -1, 3.9),
        (0.33, 1, 3.4),
        (0.50, -1, 3.2),
        (0.63, 1, 2.9),
        (0.80, -1, 2.5),
    ):
        prickle(sketch, shoot, at, side, size, np.interp(at, (0, 1), (4.0, 2.0)))
    prickle(sketch, left, 0.35, -1, 2.0, 1.6)
    sketch.close()
    sketch.open("piece before")
    leaf(
        sketch,
        Frame.of(shoot[52], (0.90, 0.40, 0.16), (0.05, -0.30, 0.95)),
        50,
        3,
        sag=0.7,
        seed=33,
    )
    sketch.close()
    sketch.open("piece")
    bud(sketch, top[-1][:2], top[-1][:2] - top[-6][:2], 27, opened=0.25)
    sketch.close()
    sketch.open("piece")
    bud(sketch, low[-1][:2], low[-1][:2] - low[-5][:2], 20, opened=0.0)
    sketch.close()
    sketch.open("piece")
    side_view(sketch, left[-1], np.array([-0.46, -0.62, -0.62]), 27)
    sketch.close()
    sketch.open("piece")
    flower(
        sketch,
        Bloom(
            at=np.array([152.0, 79.0, 12.0]),
            axis=np.array([0.20, -0.30, 0.93]),
            long=27.5,
            seed=4,
            turn=0.42,
        ),
    )
    sketch.close()


def side_view(sketch: Sketch, stalk: np.ndarray, axis: np.ndarray, long: float) -> None:
    """A flower from behind and beside: the petals' backs, and the cup and the sepals bent down in front of them."""
    way = unit(axis)
    foot = stalk + way * long * 0.30
    flower(sketch, Bloom(at=foot, axis=axis, long=long, foot=0.75, edge=0.15, seed=6, turn=0.9))
    flat = unit(way[:2])
    for lean, lobes in ((-1.9, True), (1.8, "one"), (-0.75, False), (0.85, True)):
        side = np.array([-flat[1], flat[0]])
        sepal(
            sketch,
            foot[:2] + side * np.sign(lean) * 1.4 - flat * 0.8,
            side * lean - flat * 0.9,
            long * 0.62,
            lobes=lobes,
            curl=-0.35 * np.sign(lean),
        )
    side = np.array([-flat[1], flat[0]])
    cup = smooth(
        [
            [-0.030, -0.02],
            [-0.075, 0.07],
            [-0.095, 0.17],
            [-0.075, 0.27],
            [0, 0.30],
            [0.075, 0.27],
            [0.095, 0.17],
            [0.075, 0.07],
            [0.030, -0.02],
        ],
        40,
    )
    sketch.shape(
        stalk[:2] + long * (cup[:, :1] * side + cup[:, 1:] * flat), "cup", "#7f9358", "#46582f"
    )


def five_sepals(sketch: Sketch, middle: np.ndarray, size: float) -> None:
    """The five sepals from beneath: two bearded on both sides, two on neither, one on one side only."""
    sketch.open("flower")
    for n, lobes in enumerate((True, False, "one", True, False)):
        a = -np.pi / 2 + n * 2 * np.pi / 5 + 0.09 * (-1) ** n
        way = np.array([np.cos(a), np.sin(a)])
        sepal(sketch, middle + way * size * 0.13, way, size, lobes=lobes, curl=0.12 * (-1) ** n)
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    disc = np.stack([np.cos(t), np.sin(t)], -1)
    sketch.shape(
        middle + size * 0.19 * disc * (1 + 0.03 * np.sin(5 * t))[:, None],
        "cup",
        "#8fa065",
        "#46582f",
    )
    sketch.shape(middle + size * 0.055 * disc, "stem", "#a9a86a", "#46582f")
    sketch.close()


def one_petal(sketch: Sketch, foot: np.ndarray, long: float) -> None:
    """One petal laid flat: its claw, its two lobes and the notch between them."""
    half = smooth(PETAL, 70)
    whole = np.concatenate([half, (half * (-1, 1))[::-1][1:]])
    whole = whole * (1.0, -1.0) * (1 + 0.012 * np.sin(np.arange(len(whole)) * 0.31))[:, None]
    sketch.open("petal")
    sketch.shape(foot + long * whole, "petal face", "#f0c4c8", "#a8707c")
    for f in np.linspace(-0.9, 0.9, 17):
        q = np.linspace(0.05, 0.95 - 0.05 * abs(f), 22)
        wide = np.interp(q, *smooth(PETAL[:8], 60)[:, ::-1].T)
        sketch.line(
            foot + long * np.stack([f * wide * (0.35 + 0.65 * q**0.3), -q], -1),
            "vein petal",
            "#cf8f9c",
            0.08,
        )
    sketch.close()


def fruiting(sketch: Sketch) -> None:
    """A twig in autumn: two hips on their stalks, and one yellowing leaf."""
    twig = smooth([[188, 226, 0], [183, 208, 1], [174, 193, 2]], 40)
    leaf(sketch, Frame.of(twig[16], (0.62, -0.74, 0.1), (0.3, 0.05, 0.95)), 31, 2, sag=0.7, seed=41)
    ribbon(sketch, twig, 1.8, 1.4, "stem", "#8a7a4a")
    one, two = (
        smooth([[174, 193], [167, 186], [161, 183]], 20),
        smooth([[176, 197], [177, 183], [180, 174]], 20),
    )
    ribbon(sketch, two, 1.1, 1.2, "stem", "#8a7a4a")
    hip(sketch, two[-1], np.array([0.22, -1.0]), 22, seed=2)
    ribbon(sketch, one, 1.1, 1.2, "stem", "#8a7a4a")
    hip(sketch, one[-1], np.array([-0.85, -0.42]), 23, seed=3)
    prickle(sketch, twig, 0.55, 1, 2.6, 1.6)


FIGURES = {
    "habit": spray,
    "fruit": fruiting,
    "section": lambda sketch: cut_flower(sketch, np.array([35.0, 251.0]), 27.0),
    "petal-alone": lambda sketch: one_petal(sketch, np.array([88.0, 262.0]), 26.0),
    "sepals": lambda sketch: five_sepals(sketch, np.array([31.0, 40.0]), 17.0),
    "hip-cut": lambda sketch: hip(
        sketch, np.array([131.0, 257.0]), np.array([0.07, -1.0]), 34, cut=True, seed=7
    ),
    "seed-alone": lambda sketch: seed_at(sketch, np.array([170.0, 254.0]), 14.0, 0.25, 9),
}


def main() -> None:
    """Write the drawing."""
    parts = []
    for name, draw in FIGURES.items():
        sketch = Sketch()
        draw(sketch)
        parts.append(f'<g id="{name}">\n' + "\n".join(sketch.out) + "\n</g>")
    box = f"0 0 {WIDE * TENTHS:.0f} {HIGH * TENTHS:.0f}"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">\n'
        + "\n".join(parts)
        + "\n</svg>\n"
    )
    Path(__file__).with_name("dog-rose.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
