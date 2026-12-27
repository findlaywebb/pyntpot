"""Draw nine British butterflies, set as in a cabinet, and write them as `butterflies.svg`.

Each species is its right wings alone, in its own `<g>`: `fore` and `hind`, each an outline and what is on it, back to
front. Lengths are hundredths of a forewing, the middle of the thorax is at (0, 0) and y runs down. A marking is
placed as an entomologist describes one, by the vein or the space it stands in and how far it is from the margin:
`Wing.at(u, f)` is a place at `u` along the outer margin, 0 at the tip and 1 at the inner corner, and `f` of the way in
to the cell. The proportions and the markings are drawn from knowledge of the species, not traced.

Run it with `uv run python examples/pictures/data/nature/make_butterflies.py`.
"""

import dataclasses
import math
from collections.abc import Sequence
from pathlib import Path

import numpy as np

type Points = Sequence[tuple[float, float]]
#: Where each vein meets the margin, from the tip down, and so where the spaces between them are.
FORE_VEINS = (0.0, 0.17, 0.33, 0.50, 0.67, 0.84, 0.985)
HIND_VEINS = (0.03, 0.19, 0.35, 0.50, 0.66, 0.82, 0.96)
#: The middles of the six spaces.
SPACE = (0.085, 0.25, 0.415, 0.585, 0.755, 0.91)
#: The inner ends of the veins, along the end of the cell and back down its lower side.
FORE_CELL = ((49, -42), (47, -36), (45, -30), (41, -25), (34, -18), (25, -11), (8, -3))
HIND_CELL = ((26, 3), (31, 8), (34, 15), (32, 22), (25, 23), (18, 20), (7, 11))


def curve(points: Points, n: int = 7) -> np.ndarray:
    """A smooth line through points."""
    p = np.asarray(points, float)
    p = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    parts = [
        0.5
        * (
            2 * b
            + (c - a) * t
            + (2 * a - 5 * b + 4 * c - d) * t**2
            + (3 * b - a - 3 * c + d) * t**3
        )
        for a, b, c, d in zip(p[:-3], p[1:-2], p[2:-1], p[3:], strict=True)
    ]
    return np.concatenate([*parts, p[-2:-1]])


def along(line: np.ndarray, share: np.ndarray | float) -> np.ndarray:
    """The points at a share of the length of a line."""
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.asarray(share) * run[-1]
    return np.stack([np.interp(at, run, line[:, axis]) for axis in (0, 1)], -1)


@dataclasses.dataclass
class Wing:
    """One wing: its three edges, the ends of its cell, and what has been drawn on it.

    `long` and `deep` are how a hindwing's cell differs from the usual one, along and across, and `closed` whether a vein shuts its
    end: in the vanessids none does.
    """

    side: str
    costa: Points
    termen: Points
    inner: Points
    long: float = 1.0
    deep: float = 1.0
    closed: bool = True
    out: list[str] = dataclasses.field(default_factory=list)

    @property
    def cell(self) -> list[tuple[float, float]]:
        """The inner ends of the veins, round the end of the cell."""
        if self.side == "fore":
            return list(FORE_CELL)
        return [(4 + (x - 4) * self.long, 4 + (y - 4) * self.deep) for x, y in HIND_CELL]

    @property
    def edge(self) -> np.ndarray:
        """The outer margin from the tip to the inner corner."""
        return curve(self.termen)

    @property
    def ring(self) -> np.ndarray:
        """The whole outline."""
        return np.concatenate([curve(self.costa)[:-1], self.edge[:-1], curve(self.inner)[:-1]])

    def at(self, u: np.ndarray | float, f: np.ndarray | float) -> np.ndarray:
        """The place `u` along the margin and `f` of the way in to the cell."""
        cell = curve(self.cell)
        outer = along(self.edge, np.clip(u, 0, 1))
        roots = np.linspace(0, 1, len(cell))
        inner = np.stack([np.interp(u, roots, cell[:, axis]) for axis in (0, 1)], -1)
        f = np.asarray(f)[..., None]
        return outer * (1 - f) + inner * f

    def put(self, classes: str, ring: np.ndarray, fill: str) -> None:
        """Draw a filled shape."""
        self.out.append(f'<path class="{classes}" fill="{fill}" d="{_path(ring)}Z"/>')

    def line(self, classes: str, line: np.ndarray, ink: str, width: float) -> None:
        """Draw a line."""
        self.out.append(
            f'<path class="{classes}" fill="none" stroke="{ink}" stroke-width="{width}" d="{_path(line)}"/>'
        )

    def band(
        self, classes: str, fill: str, u: tuple[float, float], out: Points, into: Points
    ) -> None:
        """A band along the margin, from one distance in to another, each given as `(u, f)` pairs."""
        at = np.linspace(*u, 32)
        far, near = (np.interp(at, *np.transpose(edge)) for edge in (out, into))
        self.put(classes, np.concatenate([self.at(at, far), self.at(at[::-1], near[::-1])]), fill)

    def scalloped(
        self, classes: str, fill: str, depth: float, bow: float, u: tuple[float, float] = (0, 1)
    ) -> None:
        """A border whose inner edge bows in each space between the veins."""
        at = np.linspace(*u, 84)
        veins = FORE_VEINS if self.side == "fore" else HIND_VEINS
        space = np.interp(at, veins, range(len(veins)))
        near = depth + bow * np.abs(np.sin(np.pi * space))
        self.put(
            classes, np.concatenate([self.at(at, 0.0 * at), self.at(at[::-1], near[::-1])]), fill
        )

    def spot(
        self,
        classes: str,
        fill: str,
        where: tuple[float, float],
        size: tuple[float, float],
        turn: float | None = None,
    ) -> None:
        """An oval on the wing, `size` across the space and along it, lying along the space it is in."""
        middle, inward = self.at(where[0], where[1]), self.at(where[0], where[1] + 0.05)
        way = math.atan2(*(inward - middle)[::-1]) if turn is None else math.radians(turn)
        a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        u, v = size[1] / 2 * np.cos(a), size[0] / 2 * np.sin(a)
        ring = np.stack(
            [u * math.cos(way) - v * math.sin(way), u * math.sin(way) + v * math.cos(way)], -1
        )
        self.put(classes, middle + ring, fill)

    def lunule(
        self,
        classes: str,
        fill: str,
        where: tuple[float, float],
        size: tuple[float, float],
        bow: float = 0.55,
    ) -> None:
        """A crescent across a space, its horns towards the margin."""
        middle, inward = self.at(where[0], where[1]), self.at(where[0], where[1] + 0.05)
        way = (inward - middle) / np.hypot(*(inward - middle))
        aside = np.array([-way[1], way[0]])
        s = np.linspace(-1, 1, 9)
        arch, belly = (1 - s**2) * size[1], (1 - s**2) * size[1] * bow - 0.0
        top = middle + s[:, None] * size[0] / 2 * aside + arch[:, None] * way
        low = middle + s[::-1, None] * size[0] / 2 * aside + (belly * 0.35)[::-1, None] * way
        self.put(classes, np.concatenate([top, low]), fill)

    def veins(self, ink: str, width: float = 0.5, ends: Points | None = None) -> None:
        """The cell, and the veins that leave it for the margin: each at its usual place, or ending where `ends` says."""
        fore = self.side == "fore"
        cell = self.cell
        for n, u in enumerate(FORE_VEINS if fore else HIND_VEINS):
            f = np.linspace(1, 0.01, 9)
            bow = 0.022 * np.sin(np.pi * f) * (1 if n >= len(cell) // 2 else -1)
            drawn = self.at(u + bow, f)
            if ends is not None:
                x, y = (drawn[0] + np.array(ends[n])) / 2
                drawn = curve([(drawn[0, 0], drawn[0, 1]), (x, y - 1.5), ends[n]], 5)
            self.line("vein", drawn, ink, width)
        root = (4.0, -4.0) if fore else (4.0, 4.0)
        foot = (14, -6.5) if fore else (4 + 6 * self.long, 4 + 9 * self.deep)
        if self.closed:
            self.line("vein", curve([root, foot, *cell[5:0:-1], cell[0]], 5), ink, width * 1.2)
        else:
            self.line("vein", curve([root, foot, *cell[5:2:-1]], 5), ink, width * 1.2)
            self.line("vein", curve(cell[:3], 5), ink, width * 0.9)
        self.line(
            "vein", curve([root, (24, -23) if fore else (15, 0), cell[0]], 6), ink, width * 1.4
        )
        if not fore:
            return
        for u, (x, y) in ((0.62, (24, -23)), (0.8, (38, -34))):
            ex, ey = along(curve(self.costa), u)
            branch = [(x, y), ((x + ex) / 2 + 1, (y + ey) / 2 + 1), (ex, ey)]
            self.line("vein", curve(branch, 5), ink, width * 0.9)

    def fringe(self, classes: str, ink: str, width: float) -> None:
        """The scales that fringe the outer margin."""
        self.line(classes, self.at(np.linspace(0, 1, 44), np.zeros(44)), ink, width)


def _path(points: np.ndarray) -> str:
    """Points as path data."""
    head, *rest = (f"{x:.1f} {y:.1f}" for x, y in np.asarray(points))
    return f"M{head}L{' '.join(rest)}"


def oval(x: float, y: float, across: float, down: float) -> np.ndarray:
    """An oval about a place, by its two half widths."""
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    return np.stack([x + across * np.cos(a), y + down * np.sin(a)], -1)


def poly(points: Points) -> np.ndarray:
    """A smooth closed outline through points."""
    return curve([*points, points[0]], 6)[:-1]


#: The inner edge of most forewings, from the corner back to the body, and the leading edge of most hindwings.
BACK = ((50, 0), (26, 1), (4, 1))
FRONT = ((4, -2), (30, -7), (52, -7))
BLACK, UMBER = "#2a221e", "#4a3527"


def peacock() -> list[Wing]:
    """Aglais io: brick red, an eye on every wing."""
    fore = Wing(
        "fore",
        costa=((4, -10), (20, -30), (45, -49), (70, -62), (89, -67)),
        termen=(
            (89, -67),
            (96, -64),
            (98, -58),
            (91, -51),
            (87, -43),
            (84, -33),
            (81, -23),
            (77, -12),
            (71, -2),
        ),
        inner=((71, -2), *BACK),
    )
    fore.put("ground red", fore.ring, "#a5402a")
    fore.scalloped("dusk", "#6d5747", 0.10, 0.03, (0.12, 1))
    fore.put(
        "dark root", poly([(4, -9), (14, -20), (24, -30), (20, -18), (12, -8), (5, -3)]), "#5b2a20"
    )
    fore.put(
        "dark bar", poly([(27, -36), (35, -43), (39, -41), (38, -34), (33, -29), (28, -31)]), BLACK
    )
    fore.put(
        "cream bar",
        poly([(37, -44), (47, -50), (50, -47), (47, -39), (41, -33), (38, -36)]),
        "#e6c98a",
    )
    fore.put(
        "dark bar",
        poly([(48, -51), (62, -58.5), (64, -55), (59, -46), (53, -37), (48, -35), (47, -42)]),
        BLACK,
    )
    fore.put(
        "cream eye",
        poly(
            [
                (63, -59),
                (76, -64),
                (86, -64),
                (89, -57),
                (85, -48),
                (78, -42),
                (69, -41),
                (62, -46),
                (61, -53),
            ]
        ),
        "#e3c685",
    )
    fore.put(
        "dusk eye",
        poly(
            [(70, -61), (80, -63), (87, -61), (88, -54), (83, -46), (76, -43), (70, -46), (68, -54)]
        ),
        "#8f8fae",
    )
    fore.put(
        "wine eye",
        poly([(69, -58), (75, -61), (80, -58), (80, -51), (75, -46), (69, -47), (66, -52)]),
        "#7a2a30",
    )
    for x, y, r in ((83, -58, 2.6), (83.5, -51.5, 2.4), (79.5, -46.8, 1.9), (77.5, -60.5, 1.8)):
        fore.put("blue light", oval(x, y, r, r), "#b9c7e6")
    for u, r in ((0.50, 2.6), (0.655, 2.2)):
        fore.spot("blue light", "#c4cde4", (u, 0.30), (r, r))
    fore.veins("#5b1f16", 0.5)
    fore.fringe("fringe", "#54402f", 1.4)
    hind = Wing(
        "hind",
        costa=((4, -2), (30, -8), (54, -7), (68, 0)),
        termen=(
            (68, 0),
            (76, 7),
            (78, 17),
            (75, 27),
            (75, 33),
            (79, 41),
            (70, 44),
            (62, 50),
            (56, 57),
            (47, 58),
            (39, 63),
            (28, 64),
        ),
        inner=((28, 64), (20, 52), (12, 38), (6, 20), (4, 6)),
        long=1.02,
        deep=1.0,
        closed=False,
    )
    hind.put("ground red", hind.ring, "#a5402a")
    hind.scalloped("dusk", "#6d5747", 0.16, 0.05)
    hind.put(
        "dark root",
        poly(
            [(4, 0), (22, -4), (40, -5), (42, 4), (32, 12), (24, 26), (18, 42), (11, 34), (6, 18)]
        ),
        "#4a2a22",
    )
    hind.put(
        "cream eye",
        poly([(48, -5), (62, -3), (71, 5), (71, 15), (64, 22), (53, 22), (45, 15), (43, 5)]),
        "#b9a58c",
    )
    hind.put(
        "dark eye",
        poly([(50, -2), (61, -1), (68, 6), (67, 14), (61, 19), (53, 18), (48, 12), (47, 4)]),
        "#241d22",
    )
    hind.put(
        "blue eye", poly([(55, 2), (62, 3), (64.5, 8), (61, 14), (55, 14), (51.5, 8)]), "#4b62a8"
    )
    hind.put("blue light", oval(56, 5, 2.0, 2.0), "#c8d4ee")
    hind.veins("#5b1f16", 0.5)
    hind.fringe("fringe", "#54402f", 1.4)
    return [hind, fore]


def tortoiseshell() -> list[Wing]:
    """Aglais urticae: orange, a costa barred black and yellow, blue crescents round the edge."""
    fore = Wing(
        "fore",
        costa=((4, -10), (22, -31), (46, -48), (70, -60), (86, -65)),
        termen=(
            (86, -65),
            (94, -62),
            (95, -56),
            (89, -49),
            (85, -40),
            (83, -30),
            (80, -20),
            (77, -10),
            (71, -2),
        ),
        inner=((71, -2), *BACK),
    )
    fore.put("ground orange", fore.ring, "#d9702a")
    fore.put(
        "dark root", poly([(4, -10), (16, -25), (20, -22), (17, -12), (12, -5), (5, -2)]), "#5d3a26"
    )
    fore.put(
        "dark bar", poly([(17, -26), (29, -37), (33, -35), (32, -27), (26, -21), (20, -20)]), BLACK
    )
    fore.put(
        "cream bar",
        poly([(30, -38), (41, -46), (44, -43), (42, -34), (37, -29), (33, -30), (34, -35)]),
        "#efcf7e",
    )
    fore.put(
        "dark bar",
        poly([(42, -46), (54, -53), (57, -49), (55, -40), (49, -34), (44, -34), (45, -42)]),
        BLACK,
    )
    fore.put(
        "cream bar",
        poly([(55, -54), (66, -58.5), (68, -54), (65, -46), (60, -41), (56, -42), (58, -49)]),
        "#efcf7e",
    )
    fore.put(
        "dark bar",
        poly([(66, -59), (77, -63), (80, -58), (76, -50), (69, -46), (66, -48), (69, -54)]),
        BLACK,
    )
    fore.put(
        "white bar",
        poly([(77, -63), (83, -64.5), (84, -60), (81, -54), (78, -52), (79, -58)]),
        "#f6f1e2",
    )
    fore.scalloped("dark border", "#4c3527", 0.17, 0.06)
    for n, u in enumerate(SPACE):
        fore.lunule("blue light", "#6f93cf", (u, 0.115), (6.4 - n * 0.2, 3.2))
    fore.spot("dark spot", BLACK, (0.415, 0.52), (6, 6.6))
    fore.spot("dark spot", BLACK, (0.585, 0.50), (5.2, 6))
    fore.put(
        "dark spot", poly([(38, -13), (46, -15), (51, -10), (49, -4), (41, -2.5), (36, -7)]), BLACK
    )
    fore.put(
        "cream bar",
        poly([(51, -13), (58, -14), (60, -8), (57, -3.5), (51, -3), (52, -8)]),
        "#efcf7e",
    )
    fore.veins("#7a3413", 0.5)
    fore.fringe("fringe", "#8a7056", 1.4)
    hind = Wing(
        "hind",
        costa=((4, -2), (30, -8), (54, -7), (66, 0)),
        termen=(
            (66, 0),
            (73, 6),
            (75, 15),
            (72, 25),
            (73, 32),
            (76, 38),
            (67, 42),
            (59, 48),
            (52, 54),
            (43, 56),
            (35, 60),
            (26, 60),
        ),
        inner=((26, 60), (18, 49), (11, 36), (6, 20), (4, 6)),
        long=0.88,
        deep=0.92,
        closed=False,
    )
    hind.put("ground orange", hind.ring, "#d9702a")
    hind.put(
        "dark root",
        poly(
            [
                (4, 0),
                (22, -4),
                (38, -5),
                (44, 3),
                (41, 13),
                (34, 24),
                (27, 36),
                (20, 46),
                (11, 34),
                (6, 18),
            ]
        ),
        "#4a3226",
    )
    hind.scalloped("dark border", "#4c3527", 0.27, 0.08)
    for u in SPACE:
        hind.lunule("blue light", "#6f93cf", (u, 0.17), (7.4, 3.6))
    hind.veins("#7a3413", 0.5)
    hind.fringe("fringe", "#8a7056", 1.4)
    return [hind, fore]


def admiral() -> list[Wing]:
    """Vanessa atalanta: black, a scarlet band across the forewing and round the hindwing, white at the tip."""
    fore = Wing(
        "fore",
        costa=((4, -10), (21, -30), (45, -48), (70, -61), (86, -66)),
        termen=(
            (86, -66),
            (93, -64),
            (95, -57),
            (90, -50),
            (86, -41),
            (83, -31),
            (81, -21),
            (78, -11),
            (72, -2),
        ),
        inner=((72, -2), *BACK),
    )
    fore.put("ground black", fore.ring, "#2b2422")
    fore.put(
        "dark root",
        poly([(4, -10), (18, -25), (30, -30), (32, -20), (26, -8), (14, -2), (5, -2)]),
        "#54402f",
    )
    fore.put(
        "scarlet band",
        poly(
            [
                (27, -35),
                (36, -42),
                (45, -40),
                (54, -33),
                (63, -25),
                (72, -16),
                (77, -9),
                (71, -3),
                (62, -4),
                (54, -10),
                (45, -17),
                (36, -24),
                (29, -29),
            ]
        ),
        "#cf3a1e",
    )
    fore.put(
        "white bar",
        poly([(52, -51.5), (59, -55), (62, -51), (61, -44), (57, -39), (54, -41), (55, -46)]),
        "#f4efe2",
    )
    for x, y, a, b in (
        (72, -58, 5.5, 3.2),
        (77, -52, 4.6, 3.0),
        (78, -45, 3.8, 3.0),
        (72, -40, 4.0, 3.4),
        (69, -34, 3.0, 2.6),
    ):
        fore.put("white bar", oval(x, y, a / 2, b / 2), "#f4efe2")
    for u in SPACE[1:4]:
        fore.lunule("blue light", "#8aa0c8", (u, 0.075), (4.6, 1.8))
    fore.veins("#120e0d", 0.5)
    fore.fringe("fringe", "#d9cfbd", 1.2)
    hind = Wing(
        "hind",
        costa=((4, -2), (30, -8), (54, -7), (66, 0)),
        termen=(
            (66, 0),
            (74, 6),
            (77, 15),
            (75, 25),
            (71, 34),
            (65, 42),
            (57, 49),
            (48, 54),
            (39, 58),
            (28, 60),
        ),
        inner=((28, 60), (19, 49), (11, 36), (6, 20), (4, 6)),
        long=1.10,
        deep=0.84,
        closed=False,
    )
    hind.put("ground black", hind.ring, "#2f2725")
    hind.put(
        "dark root",
        poly([(4, 2), (14, 0), (24, 12), (24, 26), (22, 44), (12, 36), (6, 20)]),
        "#5d4836",
    )
    hind.band(
        "scarlet band",
        "#cf3a1e",
        (0.17, 0.90),
        [(0, 0.05), (1, 0.05)],
        [(0.17, 0.16), (0.3, 0.33), (0.7, 0.36), (0.9, 0.28)],
    )
    for u in SPACE[1:5]:
        hind.spot("dark spot", BLACK, (u, 0.19), (4.6, 4.2))
    hind.spot("blue spot", "#5f7cc0", (0.93, 0.12), (7, 4.5))
    hind.veins("#120e0d", 0.5)
    hind.fringe("fringe", "#d9cfbd", 1.2)
    return [hind, fore]


def swallowtail() -> list[Wing]:
    """Papilio machaon: yellow, black along every vein, a blue band and a red eye on the hindwing, and tails."""
    fore = Wing(
        "fore",
        costa=((4, -10), (20, -32), (44, -52), (70, -65), (91, -70)),
        termen=((91, -70), (95, -65), (92, -55), (87, -43), (82, -30), (77, -17), (70, -4)),
        inner=((70, -4), *BACK),
    )
    fore.put("ground yellow", fore.ring, "#eed677")
    fore.put(
        "dark dusted",
        poly([(4, -10), (13, -23), (24, -33), (29, -28), (26, -16), (20, -6), (12, 0), (4, 0)]),
        "#4a4034",
    )
    fore.put(
        "dark bar",
        poly([(32, -44), (39, -48.5), (42, -41), (41, -31), (36, -29), (35, -37)]),
        BLACK,
    )
    fore.put(
        "dark bar",
        poly([(45, -52), (55, -57.5), (58, -52), (55, -43), (50, -36), (45, -36), (48, -45)]),
        BLACK,
    )
    fore.put("dark bar", poly([(61, -60), (69, -64), (70, -59), (66, -53), (60, -53)]), BLACK)
    fore.scalloped("dark border", BLACK, 0.31, -0.05)
    for u in SPACE:
        fore.lunule("yellow light", "#eed677", (u, 0.075), (8.4, 4.6), bow=0.2)
    fore.put("dark spot", oval(72, -59, 1.7, 1.7), BLACK)
    fore.veins(BLACK, 1.5)
    fore.fringe("fringe dark", BLACK, 1.0)
    hind = Wing(
        "hind",
        costa=((4, -2), (28, -8), (50, -7), (63, -1)),
        termen=(
            (63, -1),
            (71, 6),
            (72, 14),
            (72, 21),
            (70, 29),
            (67, 36),
            (64, 42),
            (61, 47),
            (58.4, 55),
            (57.6, 66),
            (57.4, 76),
            (55, 80),
            (52.4, 77),
            (52.8, 65),
            (52, 56),
            (46, 55),
            (39, 60),
            (31, 60),
            (24, 62),
        ),
        inner=((24, 62), (18, 54), (11, 38), (5, 20), (4, 6)),
        long=1.12,
        deep=0.80,
    )
    hind.put("ground yellow", hind.ring, "#eed677")
    hind.put(
        "dark dusted",
        poly([(4, 0), (10, 2), (14, 20), (17, 38), (22, 54), (17, 52), (10, 36), (5, 18)]),
        "#5a4f3e",
    )
    edge = [
        (62, 5),
        (57, 14),
        (52, 22),
        (45, 30),
        (37, 36),
        (29, 40),
        (24, 46),
        (24, 62),
        (31, 60),
        (39, 60),
        (46, 55),
        (52, 56),
        (52.8, 65),
        (52.4, 77),
        (55, 80),
        (57.4, 76),
        (57.6, 66),
        (58.4, 55),
        (61, 47),
        (64, 42),
        (67, 36),
        (70, 29),
        (72, 21),
        (72, 14),
        (70, 6),
    ]
    hind.put("dark border", np.asarray(edge, float), BLACK)
    for x, y, a, b in (
        (63, 13, 4, 3),
        (59, 23, 4.4, 3.2),
        (53, 32, 4.4, 3.4),
        (46, 40, 4.4, 3.4),
        (38, 45, 4.2, 3.4),
    ):
        hind.put("blue light", oval(x, y, a, b), "#5f86bf")
    for x, y, a, b in (
        (69, 12, 2.2, 3.4),
        (68, 23, 2.4, 3.4),
        (63.5, 33, 2.6, 3.0),
        (57, 43, 3.2, 2.6),
        (48, 51, 3.2, 2.2),
        (38, 56.5, 3.2, 2.0),
    ):
        hind.put("yellow light", oval(x, y, a, b), "#eed677")
    hind.put("scarlet eye", oval(27.5, 50.5, 4.8, 4.6), "#c4472a")
    hind.put("blue light", poly([(23.5, 46), (28, 43.6), (32.5, 46.5), (28, 45.8)]), "#8fb0dc")
    hind.put("dark spot", poly([(22.5, 55), (28, 56.6), (32.8, 54), (29, 58.6), (24, 58.6)]), BLACK)
    hind.veins(
        BLACK, 1.1, ends=((70, 6), (72, 18), (69, 32), (62, 46), (55.6, 57), (43, 57), (30, 61))
    )
    hind.put("dark bar", poly([(38, 14), (41, 13), (40, 22), (36, 26), (35, 23)]), BLACK)
    return [hind, fore]


def brimstone() -> list[Wing]:
    """Gonepteryx rhamni, a male: sulphur yellow, a hook to each wing, an orange dot in the middle of each."""
    fore = Wing(
        "fore",
        costa=((4, -10), (18, -34), (40, -54), (64, -65), (88, -67)),
        termen=(
            (88, -67),
            (91, -66),
            (84, -57),
            (80, -46),
            (78, -34),
            (76, -22),
            (74, -12),
            (68, -3),
        ),
        inner=((68, -3), *BACK),
    )
    fore.put("ground sulphur", fore.ring, "#ecdc4e")
    fore.spot("orange dot", "#d9742a", (0.40, 0.86), (3.6, 3.6))
    fore.veins("#b9a63c", 0.7)
    fore.fringe("fringe", "#a8703c", 0.7)
    hind = Wing(
        "hind",
        costa=((4, -2), (28, -9), (52, -8), (66, -1)),
        termen=(
            (66, -1),
            (74, 7),
            (77, 17),
            (75, 27),
            (71, 36),
            (68, 47),
            (61, 48),
            (53, 54),
            (43, 58),
            (28, 59),
        ),
        inner=((28, 59), (19, 48), (11, 36), (5, 20), (4, 6)),
        long=1.06,
        deep=1.10,
    )
    hind.put("ground sulphur", hind.ring, "#e8d94c")
    hind.spot("orange dot", "#d9742a", (0.42, 0.90), (4.4, 4.4))
    hind.veins("#b9a63c", 0.8)
    hind.fringe("fringe", "#a8703c", 0.7)
    return [hind, fore]


def orange_tip() -> list[Wing]:
    """Anthocharis cardamines, a male: white, the outer half of the forewing orange, the tip grey-black."""
    fore = Wing(
        "fore",
        costa=((4, -10), (18, -31), (40, -50), (64, -62), (80, -64)),
        termen=((80, -64), (87, -61), (88, -53), (86, -42), (82, -30), (77, -18), (70, -5)),
        inner=((70, -5), *BACK),
    )
    fore.put("ground white", fore.ring, "#f4f1e6")
    fore.put(
        "dark dusted",
        poly([(4, -10), (12, -21), (17, -20), (15, -10), (10, -3), (4, 0)]),
        "#6b6660",
    )
    fore.put(
        "orange tip",
        poly(
            [
                (46, -53),
                (64, -62),
                (80, -64),
                (87, -61),
                (88, -53),
                (86, -42),
                (82, -30),
                (77, -18),
                (68, -13),
                (56, -16),
                (48, -24),
                (44, -36),
                (44, -46),
            ]
        ),
        "#ea8a2c",
    )
    fore.put(
        "dark tip",
        poly(
            [
                (64, -62),
                (80, -64),
                (87, -61),
                (88, -53),
                (86, -42),
                (83.5, -34),
                (81, -42),
                (79, -51),
                (73, -57),
            ]
        ),
        "#4f4742",
    )
    fore.spot("dark spot", BLACK, (0.33, 1.0), (5.0, 3.4))
    fore.veins("#b5a892", 0.45)
    fore.fringe("fringe", "#efe7d2", 1.2)
    hind = Wing(
        "hind",
        costa=((4, -2), (28, -9), (50, -8), (62, -2)),
        termen=(
            (62, -2),
            (71, 6),
            (75, 17),
            (73, 29),
            (67, 40),
            (58, 49),
            (46, 55),
            (34, 58),
            (24, 57),
        ),
        inner=((24, 57), (16, 46), (10, 34), (5, 20), (4, 6)),
        long=1.12,
        deep=0.90,
    )
    hind.put("ground white", hind.ring, "#f4f1e6")
    hind.put(
        "dark dusted", poly([(4, 0), (12, 0), (16, 12), (14, 26), (10, 32), (5, 18)]), "#77726a"
    )
    rng = np.random.default_rng(5)
    for _ in range(40):
        u, f = rng.uniform(0.08, 0.92), rng.uniform(0.06, 0.92)
        hind.spot(
            "moss",
            "#b9bda0",
            (u, f),
            (rng.uniform(1.6, 4.4), rng.uniform(3, 9)),
            turn=rng.uniform(0, 180),
        )
    for u in HIND_VEINS[1:6]:
        hind.spot("dark spot", "#5d5650", (u, 0.02), (1.6, 2.2))
    hind.veins("#b5a892", 0.45)
    hind.fringe("fringe", "#efe7d2", 1.2)
    return [hind, fore]


def marbled_white() -> list[Wing]:
    """Melanargia galathea: cream, chequered with black."""
    fore = Wing(
        "fore",
        costa=((4, -10), (20, -31), (44, -50), (66, -61), (80, -64)),
        termen=((80, -64), (88, -61), (90, -53), (87, -43), (83, -31), (79, -19), (73, -6)),
        inner=((73, -6), (52, 0), (26, 1), (4, 1)),
    )
    fore.put("ground cream", fore.ring, "#f1ead2")
    fore.put(
        "dark root",
        poly([(4, -10), (15, -25), (22, -28), (20, -18), (28, -12), (30, -4), (20, 0), (4, 0)]),
        "#5a4d42",
    )
    fore.put(
        "dark bar",
        poly([(38, -47), (52, -55), (54, -49), (50, -40), (47, -30), (42, -28), (41, -36)]),
        BLACK,
    )
    fore.scalloped("dark border", BLACK, 0.19, 0.0)
    fore.band(
        "dark border",
        BLACK,
        (0.0, 0.42),
        [(0, 0.15), (1, 0.15)],
        [(0.0, 0.46), (0.14, 0.50), (0.3, 0.42), (0.42, 0.22)],
    )
    fore.band(
        "dark border",
        BLACK,
        (0.52, 1.0),
        [(0, 0.15), (1, 0.15)],
        [(0.52, 0.2), (0.62, 0.34), (0.8, 0.46), (0.92, 0.62), (1.0, 0.6)],
    )
    for u, f, a, b in (
        (0.085, 0.30, 5.4, 4),
        (0.235, 0.30, 6.2, 5),
        (0.755, 0.27, 6.2, 5.6),
        (0.90, 0.28, 5, 6),
    ):
        fore.spot("cream light", "#f1ead2", (u, f), (a, b))
    for u in SPACE:
        fore.lunule("cream light", "#f1ead2", (u, 0.045), (7.2, 3.0), bow=0.2)
    fore.veins(BLACK, 0.8)
    fore.fringe("fringe", "#efe5cc", 1.2)
    hind = Wing(
        "hind",
        costa=((4, -2), (28, -8), (52, -7), (64, -1)),
        termen=(
            (64, -1),
            (73, 7),
            (77, 18),
            (75, 29),
            (69, 39),
            (61, 47),
            (50, 54),
            (39, 58),
            (27, 59),
        ),
        inner=((27, 59), (18, 48), (11, 36), (5, 20), (4, 6)),
        long=0.90,
        deep=1.14,
    )
    hind.put("ground cream", hind.ring, "#f1ead2")
    hind.put(
        "dark root",
        poly([(4, 0), (13, -2), (18, 10), (21, 26), (24, 42), (18, 46), (10, 34), (5, 18)]),
        "#5a4d42",
    )
    hind.band(
        "dark border",
        BLACK,
        (0.0, 1.0),
        [(0, 0.16), (1, 0.16)],
        [(0.0, 0.34), (0.2, 0.44), (0.38, 0.30), (0.5, 0.42), (0.7, 0.5), (0.9, 0.44), (1, 0.4)],
    )
    hind.scalloped("dark border", BLACK, 0.10, -0.05)
    for u in SPACE:
        hind.lunule("cream light", "#f1ead2", (u, 0.05), (8.2, 4.4), bow=0.2)
    for u, r in ((0.27, 2.6), (0.58, 3.0), (0.74, 3.0), (0.89, 2.6)):
        hind.spot("blue light", "#8b93a8", (u, 0.27), (r, r))
    hind.put("dark bar", poly([(26, 0), (34, -1), (40, 5), (37, 12), (30, 10), (25, 6)]), "#4a4038")
    hind.veins(BLACK, 0.8)
    hind.fringe("fringe", "#efe5cc", 1.2)
    return [hind, fore]


def common_blue() -> list[Wing]:
    """Polyommatus icarus, a male: violet blue, a thin black edge, a white fringe."""
    fore = Wing(
        "fore",
        costa=((4, -9), (20, -29), (44, -47), (68, -59), (84, -63)),
        termen=((84, -63), (88, -59), (87, -49), (84, -37), (79, -24), (74, -13), (68, -4)),
        inner=((68, -4), *BACK),
    )
    hind = Wing(
        "hind",
        costa=((4, -2), (28, -8), (48, -7), (60, -1)),
        termen=(
            (60, -1),
            (69, 7),
            (72, 17),
            (70, 28),
            (65, 38),
            (56, 47),
            (45, 53),
            (33, 56),
            (24, 56),
        ),
        inner=((24, 56), (16, 46), (10, 34), (5, 20), (4, 6)),
        long=0.90,
        deep=0.82,
    )
    for wing in (hind, fore):
        wing.put("ground blue", wing.ring, "#6f7fd0")
        wing.band("dusk", "#4a4c80", (0, 1), [(0, 0), (1, 0)], [(0, 0.09), (1, 0.075)])
        wing.band("dark edge", BLACK, (0, 1), [(0, 0), (1, 0)], [(0, 0.028), (1, 0.022)])
        wing.veins("#4a5296", 0.5)
        wing.fringe("fringe white", "#f5f2ea", 2.0)
    return [hind, fore]


def small_copper() -> list[Wing]:
    """Lycaena phlaeas: a burning copper forewing with black spots, a brown hindwing with a copper band."""
    fore = Wing(
        "fore",
        costa=((4, -9), (20, -30), (44, -49), (68, -60), (84, -63)),
        termen=((84, -63), (87, -59), (86, -49), (83, -37), (79, -25), (75, -14), (68, -4)),
        inner=((68, -4), *BACK),
    )
    fore.put("ground copper", fore.ring, "#e07b22")
    fore.put(
        "dark root", poly([(4, -9), (12, -18), (16, -12), (22, -4), (14, 0), (4, 0)]), "#5a4030"
    )
    fore.scalloped("dark border", "#4a362a", 0.17, 0.02)
    for u, f, r in (
        (0.09, 0.42, 5.6),
        (0.20, 0.46, 6.0),
        (0.315, 0.44, 5.8),
        (0.445, 0.30, 6.4),
        (0.585, 0.36, 6.8),
        (0.755, 0.52, 6.8),
        (0.33, 0.97, 7.4),
    ):
        fore.spot("dark spot", BLACK, (u, f), (r, r * 0.9))
    fore.put("dark spot", oval(30, -26, 2.6, 2.6), BLACK)
    fore.veins("#8a4413", 0.45)
    fore.fringe("fringe", "#b5a58c", 1.4)
    hind = Wing(
        "hind",
        costa=((4, -2), (28, -8), (48, -7), (60, -1)),
        termen=(
            (60, -1),
            (69, 7),
            (72, 17),
            (70, 28),
            (65, 37),
            (57, 44),
            (51, 49),
            (50, 55),
            (44, 52),
            (35, 54),
            (25, 55),
        ),
        inner=((25, 55), (16, 45), (10, 34), (5, 20), (4, 6)),
        long=0.96,
        deep=1.04,
    )
    hind.put("ground brown", hind.ring, "#54402f")
    hind.band(
        "copper band",
        "#e07b22",
        (0.24, 0.97),
        [(0, 0.06), (1, 0.06)],
        [(0.24, 0.14), (0.4, 0.29), (0.8, 0.31), (0.97, 0.24)],
    )
    for u in SPACE[1:]:
        hind.spot("dark spot", BLACK, (u, 0.05), (4.8, 4.0))
    hind.veins("#33251b", 0.5)
    hind.fringe("fringe", "#b5a58c", 1.4)
    return [hind, fore]


SPECIES = {
    "swallowtail": swallowtail,
    "peacock": peacock,
    "red-admiral": admiral,
    "brimstone": brimstone,
    "marbled-white": marbled_white,
    "small-tortoiseshell": tortoiseshell,
    "orange-tip": orange_tip,
    "common-blue": common_blue,
    "small-copper": small_copper,
}


def _behind(part: str) -> int:
    """How far forward a part lies: the ground and its dark places, then the veins, then the eyes, the spots and the lights."""
    kind = part.split('"')[1]
    if kind.startswith(("vein", "fringe")):
        return 1
    return (
        2
        if any(name in kind for name in ("eye", "light", "spot", "white bar", "cream bar", "dot"))
        else 0
    )


def main() -> None:
    """Write the drawing: a species a cell, three to a row, so that the file can be looked at as it is."""
    parts = []
    for n, (name, draw) in enumerate(SPECIES.items()):
        wings = "".join(
            f'<g class="{wing.side}">\n{"\n".join(sorted(wing.out, key=_behind))}\n</g>'
            for wing in draw()
        )
        parts.append(
            f'<g id="{name}" transform="translate({110 * (n % 3) + 5} {155 * (n // 3) + 72})">{wings}</g>'
        )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 330 465">\n'
        + "\n".join(parts)
        + "\n</svg>\n"
    )
    Path(__file__).with_name("butterflies.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
