"""What the plates after W. E. B. Du Bois share: an old board, streaked colour, and two alphabets of capitals.

He and his students at Atlanta University drew their charts of Black life in Georgia for the Paris
exhibition of 1900, in ink and watercolour on board. The figures, the forms and the colours are theirs. The wording
about people is ours, in today's language. `Board` takes places in the pixels of a scan of the plate, about 810
across. `ribbon` and `shape` lay a colour in strokes that follow it and rule a thin whole line round it;
`title` is the heavy alphabet, with its corners cut off straight, and `label` the light one. `finish` wears the
board's edges and says in pencil what it is.

It is a helper, not a picture.
"""

import dataclasses
import itertools
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Self

import numpy as np
from block_letters import Capitals, broad, ruled_capitals, spread
from data_by_hand_kit import Brushing, Plate, brush_marks, noise

from pyntpot.ink import (
    Colour,
    Looseness,
    Pen,
    blurred,
    filled,
    line_distances,
    misfit,
    ramp,
    redraw_line,
    rgb,
    ruled,
)
from pyntpot.letters import PENCILLED, Align, Setting

DATA = Path(__file__).parent / "data" / "history" / "dubois.json"
#: A plate's width and height in pixels, and how much larger it is than the scan.
SIZE, HEIGHT, LARGER = 2240, 2830, 2.75
#: The colours, as they are now.
CRIMSON, GOLD, BLUE, BROWN = "#b0182f", "#f0c318", "#596aa1", "#a58d72"
GREEN, PINK, PALE = "#2b5946", "#dc9599", "#d6d0c0"
#: The board, what it lies on, its torn core, the ink and the pencil.
BOARD, UNDER, CORE, INK, LEAD = "#e4dbcb", "#eceae5", "#bba588", "#2b2624", "#8d867b"

#: How sharp a bend parts a stroke in two, and what counts as level and as upright, all as cosines.
SHARP, LEVEL, UPRIGHT = -0.5, 0.5, 0.15
#: How near head or foot a stroke has to end to be cut off there, in pixels.
MARGIN = 9.0
#: How much of the board about a shape is worked on with it, in pixels.
AROUND = 40.0
#: How high the heavy capitals of a title are and how wide their pen, in full-size pixels.
TALL, PEN = 48.0, 7.9
#: A sign for per cent: how far it stands from its figures, and how wide it is, as shares of their height.
GAP, WIDE = 0.34, 1.08


def _ring(x: float, y: float) -> list[tuple[float, float]]:
    """A small ring with its corners cut off, about a place, begun in the middle of a side."""
    corners = [(0.17, 0.0), (0.17, 0.10), (0.09, 0.19), (-0.09, 0.19), (-0.17, 0.10)]
    half = [*corners, *((-a, -b) for a, b in corners)]
    return [(x + a, y + b) for a, b in [*half, half[0]]]


#: Its two rings and its long stroke, right and down from the left end of the line it stands on, in the same shares.
PERCENT = (_ring(0.17, -0.73), _ring(0.91, -0.19), [(0.30, 0.16), (0.78, -1.14)])

type Places = np.ndarray | Sequence[tuple[float, float]]


def rows_of(plate: int) -> list[tuple[tuple[str, ...], float]]:
    """The rows of a plate's table: what each number is of, and the number."""
    plates = json.loads(DATA.read_text(encoding="utf-8"))
    rows = next(table["rows"] for table in plates if table["plate"] == plate)
    return [(tuple(str(name) for name in names), float(number)) for *names, number in rows]


@dataclasses.dataclass(frozen=True)
class Board:
    """A plate in the making. Every place and length given to it is in the scan's pixels."""

    plate: Plate
    seed: int

    @classmethod
    def blank(cls, size: int, seed: int) -> Self:
        """A clean board, `size` pixels wide."""
        return cls(Plate.blank(SIZE, HEIGHT, scale=size / SIZE, seed=seed, tint=BOARD), seed)

    def _with(self, plate: Plate) -> Self:
        return dataclasses.replace(self, plate=plate)

    def around(self, middle: tuple[float, float]) -> tuple[np.ndarray, np.ndarray]:
        """Each pixel's angle about a place, clockwise in degrees, and how far off it is in full-size pixels."""
        h, w = self.plate.shape
        y, x = np.mgrid[0:h, 0:w].astype(np.float32) / self.plate.sheet.scale
        right, down = x - middle[0] * LARGER, y - middle[1] * LARGER
        return np.degrees(np.arctan2(down, right)) % 360, np.hypot(right, down)

    def pencil(self, lines: Sequence[Places]) -> Self:
        """The rules it was set out with, which nobody rubbed out."""
        drawn = [np.asarray(line, float) * LARGER for line in lines]
        loose = ruled(drawn, over_px=14, slack_px=1.0, seed=self.seed)
        return self._with(self.plate.ink(loose, Pen.pencil(1.2), LEAD, seed=self.seed))

    def rule(self, line: Places) -> Self:
        """One thin line in ink."""
        drawn = ruled([np.asarray(line, float) * LARGER], over_px=1, slack_px=0.8, seed=self.seed)
        return self._with(self.plate.ink(drawn, _whole(1.9), INK, seed=self.seed))

    def ribbon(
        self, path: Places, wide: float, hue: str, *, level: tuple[bool, bool] = (False, False)
    ) -> Self:
        """A band of one width along a path, brushed the way it runs.

        `level` says which of its two ends is cut off level, to sit flat on the next band, and not square.
        """
        line = np.asarray(path, float)
        ways = np.gradient(line, axis=0)
        ways /= np.hypot(*ways.T)[:, None]
        side = np.stack([-ways[:, 1], ways[:, 0]], 1) * wide / 2
        kept = np.ones(len(line), bool)
        for end, cut in zip((0, -1), level, strict=True):
            if cut:
                side[end] = np.array([side[end, 0] / ways[end, 1] ** 2, 0.0])
                kept &= np.hypot(*(line - line[end]).T) > wide
                kept[end] = True
        k, (h, w) = self.plate.sheet.scale, self.plate.shape
        where = line_distances(line * LARGER * k, w=w, h=h)
        run = where.off / k, where.along / k
        edges = np.concatenate([(line + side)[kept], (line - side)[kept][::-1]])
        return self.shape(edges, hue, run, wide * 1.3)

    def shape(
        self, outline: Places, hue: str, run: tuple[np.ndarray, np.ndarray], wide: float
    ) -> Self:
        """A shape filled in strokes and ruled round. `run` is each pixel's place across and along the strokes."""
        plate = self.plate
        k, corners = plate.sheet.scale, np.asarray(outline, float) * LARGER
        seed = self.seed + round(float(np.abs(corners).sum())) % 9973
        box, first = self._about(corners)
        across, along = (part[box] for part in run)
        sheet = plate.sheet.paper[box]
        h, w = sheet.shape
        cover = filled([corners * k - first], w=w, h=h)
        loose = misfit(cover, miss_px=2.4, shift_px=(0.8, -0.6), scale=k, seed=seed)
        broad_, _ = brush_marks(across, along, Brushing(wide, 2600, 0.9), seed=seed)
        fine, _ = brush_marks(across, along, Brushing(0.3 * wide, 1500, 0.9), seed=seed + 1)
        # The strokes run into each other while they are wet, but each hair of the brush leaves its mark.
        thick = 0.3 * blurred(broad_, 6 * k) + 0.7 * blurred(fine, 0.8 * k) - 1
        pools = noise((h, w), (260 * k, 260 * k), seed) - 0.5
        # A full brush is darkest where the stroke is begun.
        deep = 1.0 - 0.12 * thick - 0.08 * pools - 0.10 * np.exp(-along / 190)
        colour = np.ones((*plate.shape, 3), np.float32)
        colour[box] = np.clip(rgb(Colour(hue)) * deep[..., None], 0, 1)
        # Thin colour is paler than thick, for the board shows through it.
        laid = np.zeros(plate.shape, np.float32)
        laid[box] = loose * np.clip(0.89 + 0.30 * thick + 0.12 * (sheet - 0.5), 0, 0.98)
        plate = plate.cover(laid, colour)
        hand = Looseness(sway_px=0.5, sway_cell_px=160, tremor_px=0.15, ends_px=2, corner_px=1)
        round_it = redraw_line(np.concatenate([corners, corners[:1]]), hand, seed=seed)
        return self._with(plate.ink(round_it, _whole(1.7), INK, seed=seed))

    def _about(self, corners: np.ndarray) -> tuple[tuple[slice, slice], np.ndarray]:
        """The part of the board about a shape, and its first column and row."""
        k, (h, w) = self.plate.sheet.scale, self.plate.shape
        low = np.maximum(np.floor((corners.min(axis=0) - AROUND) * k), 0).astype(int)
        high = np.ceil((corners.max(axis=0) + AROUND) * k).astype(int)
        return np.s_[low[1] : min(high[1], h), low[0] : min(high[0], w)], low

    def title(self, text: str, middle: tuple[float, float], span: float) -> Self:
        """A line of the heavy capitals, `span` wide, laid dark and solid between two pencil lines."""
        x, y = (v * LARGER for v in middle)
        half = span * LARGER / 2
        guides = [[(x - half, y + up), (x + half, y + up + 1)] for up in (-TALL, 0)]
        plate = self.plate.ink(ruled(guides, over_px=30, seed=round(y)), Pen.pencil(1.1), LEAD)
        return self._with(plate).heavy(text, middle, span)

    def heavy(
        self,
        text: str,
        middle: tuple[float, float],
        span: float,
        *,
        high: float = TALL,
        hue: str = INK,
    ) -> Self:
        """A line of the heavy capitals, `span` wide and `high` full-size pixels tall, with no pencil lines."""
        pen = PEN * high / TALL
        how = spread(text, _cut(high), span * LARGER)
        x, y = (v * LARGER for v in middle)
        plate = self.plate
        strokes = ruled_capitals(text, how, [(x, y)], align="middle", seed=self.seed)
        pieces = broad(_squared(strokes, (y - high, y), pen), pen)
        k, (h, w) = plate.sheet.scale, plate.shape
        solid = filled(plate.scaled(pieces), w=w, h=h)
        # Head and foot are cut off along the two pencil lines.
        rows = (np.arange(h, dtype=np.float32)[:, None] + 0.5) / k
        solid = solid * ramp(np.minimum(rows - (y - high), y - rows) * k, -0.5, 0.5)
        solid = misfit(solid, miss_px=0.4, scale=k, seed=self.seed)
        return self._with(plate.cover(0.96 * solid, hue))

    def percent(self, number: str, at: tuple[float, float], high: float, *, hue: str = INK) -> Self:
        """A percentage about a place: heavy figures, and a sign of the same pen, its two rings small and its stroke long."""
        pen = PEN * high / TALL
        figures = 1.12 * _cut(high).wide(number)
        first = at[0] * LARGER - (figures + (GAP + WIDE) * high) / 2
        board = self.heavy(
            number, ((first + figures / 2) / LARGER, at[1]), figures / LARGER, high=high, hue=hue
        )
        corner = np.array([first + figures + GAP * high, at[1] * LARGER])
        pieces = broad([np.array(stroke) * high + corner for stroke in PERCENT], pen)
        plate, (h, w) = board.plate, board.plate.shape
        solid = filled(plate.scaled(pieces), w=w, h=h)
        solid = misfit(solid, miss_px=0.4, scale=plate.sheet.scale, seed=self.seed)
        return self._with(plate.cover(0.96 * solid, hue))

    def label(
        self,
        text: str,
        at: Places,
        high: float,
        *,
        span: float | None = None,
        align: Align = "middle",
        pen: float = 2.1,
    ) -> Self:
        """A line of the light capitals from a point or along a path, as wide as `span` if it is given."""
        how = Capitals(high=high * LARGER, pen=pen, rounding=0.3, apart=0.2, unsure=0.02)
        how = how if span is None else spread(text, how, span * LARGER)
        path = np.asarray(at, float).reshape(-1, 2) * LARGER
        strokes = ruled_capitals(text, how, path, align=align, seed=self.seed)
        return self._with(self.plate.ink(strokes, _whole(pen), INK, seed=self.seed))

    def finish(self, number: int, path: Path) -> Path:
        """Say in pencil whose plate it is after, and save it on its worn board."""
        words = f"After plate {number} by W. E. B. Du Bois and his students, Atlanta, for Paris in 1900, reworded"
        return self.signed([words], path)

    def signed(self, rows: Sequence[str], path: Path) -> Path:
        """Write some rows in pencil at the foot, age the board, wear its edges, and save it."""
        feet = [HEIGHT - 130 - 48 * n for n in range(len(rows))][::-1]
        notes = [
            Setting(row, 34, (170, y), face="notebook-cursive")
            for row, y in zip(rows, feet, strict=True)
        ]
        plate = self.plate.letter(notes, PENCILLED, seed=self.seed)
        plate = plate.age(seed=self.seed, toned=0.45)
        return _worn(plate, self.seed).write(path)


def _cut(high: float) -> Capitals:
    """The heavy capitals, so many full-size pixels high."""
    pen = PEN * high / TALL
    return Capitals(high=high, pen=pen, rounding=0.11, unsure=0.006, cut=True, stretch=0.86)


def _squared(
    strokes: Sequence[np.ndarray], lines: tuple[float, float], pen: float
) -> list[np.ndarray]:
    """Heavy strokes run on past head and foot, to be cut off level there, and across to the far side of a stem."""
    out = []
    for stroke in strokes:
        ways = np.diff(stroke, axis=0)
        ways /= np.maximum(np.hypot(*ways.T), 1e-6)[:, None]
        # Where a stroke doubles back, as at the head of an A, it is two strokes.
        sharp = np.flatnonzero((ways[:-1] * ways[1:]).sum(1) < SHARP) + 1
        for start, end in itertools.pairwise([0, *sharp.tolist(), len(ways)]):
            part = stroke[start : end + 1].copy()
            before = ways[start - 1] if start else None
            after = ways[end] if end < len(ways) else None
            # A full stop is as high as it is wide, and grows at its foot only.
            if np.hypot(*(part[-1] - part[0])) > pen:
                part[0] -= ways[start] * _further(part[0], ways[start], before, lines) * pen
            part[-1] += ways[end - 1] * _further(part[-1], ways[end - 1], after, lines) * pen
            out.append(part)
    return out


def _further(
    end: np.ndarray, way: np.ndarray, beside: np.ndarray | None, lines: tuple[float, float]
) -> float:
    """How much longer a stroke has to be at this end, in widths of the pen."""
    if abs(way[1]) < LEVEL:
        return 0.5 if beside is None else 0.0
    inside = min(abs(end[1] - line) for line in lines) > MARGIN
    # A slanting stroke that meets a stem ends inside it.
    meets = beside is not None and abs(way[0]) > UPRIGHT > abs(beside[0])
    if inside or meets:
        return 0.0
    return 0.9 if beside is None else 0.45


def _whole(width_px: float) -> Pen:
    """A ruling pen that hardly breaks its line."""
    return dataclasses.replace(Pen.ruling(width_px), skip=0.08)


def _worn(plate: Plate, seed: int) -> Plate:
    """The board with its corners broken and its edges chipped, on the mount it is kept on."""
    k, (h, w) = plate.sheet.scale, plate.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / k
    beside, above = np.minimum(x, w / k - x), np.minimum(y, h / k - y)
    corner = np.exp(-((np.hypot(beside, above) / 120) ** 2))
    chips = ramp(noise((h, w), (60 * k, 60 * k), seed), 0.80, 0.98)
    bites = ramp(noise((h, w), (210 * k, 210 * k), seed + 1), 0.45, 0.75)
    slow = noise((h, w), (620 * k, 620 * k), seed + 3)
    fray = noise((h, w), (7 * k, 7 * k), seed + 2)
    left = np.minimum(beside, above) - 22 - 5 * slow - 1.5 * fray - 14 * chips
    left -= corner * (16 + 90 * bites)
    board = np.clip(left * k + 0.5, 0, 1).astype(np.float32)
    shade = 0.30 * np.roll(blurred(board, 9 * k), (round(7 * k), round(5 * k)), (0, 1))
    under = rgb(Colour(UNDER)) * (1 - shade * (1 - board))[..., None]
    core = np.exp(-np.maximum(left, 0) / (1.6 + 5 * chips + 4 * corner * bites)) * (
        0.35 + 0.65 * fray
    )
    image = plate.image + (rgb(Colour(CORE)) - plate.image) * (0.75 * core)[..., None]
    image = under + (image - under) * board[..., None]
    return dataclasses.replace(plate, image=image.astype(np.float32))
