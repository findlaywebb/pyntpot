"""The sheet and the canvas: the paper's noise fields and the pixel grid a plate is painted on.

Key types: `Sheet`, the paper's own noise fields, seeded, shared by every wash and every
mark; `Canvas`, a box in world units and the pixel grid it is painted on, which
projects world-unit points into render pixels (`Canvas.pixels` is the canvas that is only its
pixel grid). `rgb` reads a hex colour as floats and `PAPER`
is the paper's own cream.

It paints nothing: it is the surface painting is done on.

Invariants: a sheet's five fields are a pure function of its size, grain, seed, fibre and scale;
fibre changes the paper field alone, because the fibre field is drawn last; `damp` changes none
of them, and `kind` changes the paper field alone; a sheet of another scale holds the full-size
sheet's fields, seen at its own size; a canvas projects with north up.
"""

import copy
import math
from dataclasses import dataclass, field
from typing import Self

import numpy as np
import numpy.typing as npt
from PIL import Image

from pyntpot.ink.colour import channels
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, blur, fbm, fbm_aniso, ranked
from pyntpot.ink.paper_kinds import paper_kind, relief
from pyntpot.ink.proof_noise import proof_fbm, proof_fbm_aniso

#: How far a paper's tooth spreads about its middle, as the noise it is drawn from without a kind.
_TOOTH_SPREAD = 0.115

#: The paper's own cream, before anything is laid on it.
PAPER = "#f3ead6"

#: The size of the hills taken out of the tooth a soft brush reads, in full-size pixels, and the
#: weight of the fine noise beside it.
_HILLS_PX, _FINE_SHARE = 24.0, 0.8


def rgb(hex_s: str) -> np.ndarray:
    """One hex colour as three floats in 0 to 1.

    Args:
        hex_s: A `#rrggbb` string; the `#` is optional.

    Returns:
        A float32 array of red, green and blue, each in 0 to 1.

    Raises:
        ValueError: When one of the first three pairs is empty or not
            hexadecimal (a three- or four-digit short form, for one).
            Characters after the sixth digit are not read.
    """
    return channels(hex_s)


@dataclass
class Canvas:
    """A world-unit box and the pixel grid it is painted on.

    Attributes:
        x0: The box's west edge, in world units.
        y0: The box's south edge, in world units.
        x1: The box's east edge, in world units.
        y1: The box's north edge, in world units.
        w: The grid's width, in render pixels.
        h: The grid's height, in render pixels.
    """

    x0: float
    y0: float
    x1: float
    y1: float
    w: int
    h: int

    @classmethod
    def pixels(cls, *, w: int, h: int) -> Self:
        """A canvas that is only its pixel grid: one world unit per render pixel.

        Args:
            w: The grid's width, in render pixels.
            h: The grid's height, in render pixels.

        Returns:
            `Canvas(0.0, 0.0, float(w), float(h), w, h)`, whose `scale` is 1.
            World y runs up from the bottom edge: `px` maps `(x, y)` to `(x, h - y)`; a
            pixel-space mask drawn with y down needs no projection.

        Raises:
            ValueError: When `w` or `h` is under 1.
        """
        if w < 1 or h < 1:
            raise ValueError(f"a pixel canvas is at least 1 by 1, got w={w}, h={h}")
        return cls(0.0, 0.0, float(w), float(h), w, h)

    @property
    def scale(self) -> float:
        """Render pixels per world unit."""
        return self.w / (self.x1 - self.x0)

    def px(self, pts: npt.ArrayLike) -> np.ndarray:
        """Project world-unit points into render pixels, north up.

        Args:
            pts: Points in world units, `(n, 2)`.

        Returns:
            Render pixels, `(n, 2)`, with x from the box's west edge and y down
            from its north edge.
        """
        a = np.asarray(pts, dtype=np.float64)
        s = self.scale
        out = np.empty_like(a)
        out[:, 0] = (a[:, 0] - self.x0) * s
        out[:, 1] = (self.y1 - a[:, 1]) * s
        return out


@dataclass(kw_only=True)
class Sheet:
    """The paper's own noise fields, shared by every wash and every mark.

    The fields are made once, in `__post_init__`, and are not edited in place after it:
    the paper carried up to an ink pad's finer grid is kept per grid on that promise.
    Every constructor argument is passed by keyword, width first, as `Canvas` and Pillow order
    them; the five computed fields are `(h, w)` arrays.

    A picture is designed at the size it will be printed, at a `scale` of 1, and proofed smaller
    at a scale under 1. Handed a sheet, positions and arrays are render pixels, lengths are
    full-size, and the function multiplies them by `sheet.scale`. With no sheet, work at full
    size, then multiply the points by the scale.

    Attributes:
        w: The sheet's width, in render pixels.
        h: The sheet's height, in render pixels.
        gran_px: The cell of the granulation field, in full-size pixels.
        seed: The seed the five fields are drawn from.
        fibre: Cold press. Above 0 a second noise field, stretched along one sheet-wide axis, is
            mixed into the tooth at this weight, so the paper reads as a laid fibre rather than as
            concrete. 0 is the isotropic sheet.
        fibre_stretch: How much longer than it is wide a fibre is.
        fibre_angle: The angle of the fibre's axis, in radians.
        fibre_cell: The fibre's own cell, in full-size pixels.
        damp: How wet the sheet is: at 0 a wash dries as crisp as it was laid, everywhere; at 1 its
            edge runs where `wet` is high; at 3 it runs nearly everywhere. The strength of a
            wash does not change with it.
        scale: Render pixels to one full-size pixel: 1 for the picture itself, 0.2 for a proof a
            fifth as wide. `w / scale` and `h / scale` are the full size and should be whole:
            they are rounded, and a proof that rounds to another size is on another sheet. Over 1
            everything is magnified, the paper's grain too.
        kind: What the paper is: `"hot"`, `"cold"` or `"rough"` (pressed watercolour papers, smooth
            to coarse), `"xuan"` (raw, which drinks), `"washi"` (half sized, long fibred) or
            `"silk"` (sized, woven). It gives the sheet a `height`, which a `WetWash` needs, and
            its `paper` is that height, so `fibre` is not read. `None` is a sheet of plain noise.
        paper: The paper's height, its tooth, in 0 to 1: fine and broad noise mixed, with the fibre
            laid in when there is one.
        coarse: Coarse noise, which breaks up a wash's edge and its rim.
        fine: Fine noise on a wash's edge.
        wet: Broad, slow noise: how wet each part of the sheet is, which softens a wash, times
            `damp`, and varies its density.
        gran: Granulation noise at `gran_px`.

    Raises:
        ValueError: When `damp` is not finite or is under 0, `scale` is not finite or not over 0,
            or `kind` is not one of the six.
    """

    w: int
    h: int
    gran_px: float
    seed: int = 11
    fibre: float = 0.0
    fibre_stretch: float = 3.0
    fibre_angle: float = 0.42
    fibre_cell: float = 4.2
    damp: float = 1.0
    scale: float = 1.0
    kind: str | None = None
    paper: np.ndarray = field(init=False)
    coarse: np.ndarray = field(init=False)
    fine: np.ndarray = field(init=False)
    wet: np.ndarray = field(init=False)
    gran: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        """Build the five fields from one seeded generator."""
        if not 0 <= self.damp < math.inf:
            raise ValueError(f"damp is 0 or more, got {self.damp}")
        if not 0 < self.scale < math.inf:
            raise ValueError(f"scale is over 0, got {self.scale}")
        rng = np.random.default_rng(self.seed)
        self.paper = np.clip(0.5 * self._drawn(3.6, 3, rng) + 0.5 * self._drawn(92.0, 3, rng), 0, 1)
        self.coarse = self._drawn(74.0, 3, rng)
        self.fine = self._drawn(5.0, 2, rng)
        self.wet = self._drawn(130.0, 2, rng)
        self.gran = self._drawn(self.gran_px, 2, rng)
        if self.fibre > 0:
            # Drawn last, so fibre changes the paper field and none of the
            # others: the five fields above have already taken their draws.
            grain = self._fibres(rng)
            self.paper = np.clip((1.0 - self.fibre) * self.paper + self.fibre * grain, 0, 1)
        self._rng = rng
        self._height: np.ndarray | None = None
        #: The relief and the height at full size, which is where water meets them.
        self._bed: tuple[np.ndarray, np.ndarray] | None = None
        if self.kind is not None:
            self._press(self.kind)
        #: The paper and the seed that `grain.tooth` last worked from, and what came of it.
        self._tooth: tuple[np.ndarray, int, np.ndarray | None] = (self.paper, self.seed, None)
        #: The same of the fibres that `woodblock` last printed over.
        self._proud: tuple[np.ndarray, int, np.ndarray | None] = (self.paper, self.seed, None)
        #: The paper each grid's carried-up copy was made from, and the copies.
        self._grown: tuple[np.ndarray, dict[tuple[int, int], np.ndarray]] = (self.paper, {})
        #: The paper the ranked tooth was made from, and the tooth.
        self._toothed: tuple[np.ndarray, np.ndarray | None] = (self.paper, None)

    def _press(self, name: str) -> None:
        """Give the sheet a kind's relief, from a generator of its own: no other field moves."""
        paper_kind(name)
        laid = relief(name, self._full, self.seed)
        self._height = ranked(laid).astype(F32)
        self._bed = laid, self._height
        if self._full != (self.h, self.w):
            down = Image.Resampling.BOX if self.scale < 1 else Image.Resampling.BICUBIC
            laid = np.asarray(Image.fromarray(laid).resize((self.w, self.h), down), F32)
            # Evened again: a mean of many heights is nearer the middle than they are.
            self._height = ranked(laid).astype(F32)
        self.paper = np.clip(F32(0.5) + F32(_TOOTH_SPREAD) * laid, 0, 1)

    @property
    def height(self) -> np.ndarray:
        """The paper's height, `(h, w)`, evenly spread over 0 to 1.

        A brush pressed at `p` touches where this is over `1 - p`, which is a share `p` of the
        sheet, on a proof as on the print.

        Raises:
            ValueError: When the sheet has no `kind`.
        """
        if self._height is None:
            raise ValueError("a sheet has a height when it has a kind, such as kind='cold'")
        return self._height

    @property
    def _full(self) -> tuple[int, int]:
        """The rows and columns of the picture at full size."""
        return max(round(self.h / self.scale), 1), max(round(self.w / self.scale), 1)

    def _drawn(self, cell: float, octaves: int, rng: np.random.Generator) -> np.ndarray:
        """A noise field the size of the sheet, from any generator, its cell in full-size pixels."""
        if self.scale == 1:
            return fbm(self.h, self.w, cell, octaves, rng)
        return proof_fbm((self.h, self.w), self._full, cell, octaves, rng)

    def _fibres(self, rng: np.random.Generator) -> np.ndarray:
        """The fibre field."""
        shape = (self.h, self.w)
        if self.scale == 1:
            return fbm_aniso(shape, self.fibre_cell, 3, rng, self.fibre_stretch, self.fibre_angle)
        fibre = (self.fibre_cell, self.fibre_stretch, self.fibre_angle)
        return proof_fbm_aniso(shape, self._full, fibre, 3, rng)

    def _paper_on(self, h: int, w: int) -> np.ndarray:
        """The paper field carried up to a finer `(h, w)` grid, bilinear, made once per grid.

        Every ink pad painted on the same finer grid reads the same carried-up
        field, so it is kept rather than resampled per pad. It is a read-only
        copy, kept true by the sheet's fields not being edited in place; a
        `paper` replaced by another array is grown afresh.
        """
        source, grown = self._grown
        if source is not self.paper:
            self._grown = source, grown = self.paper, {}
        got = grown.get((h, w))
        if got is None:
            img = Image.fromarray(np.asarray(self.paper, F32), "F")
            img = img.resize((w, h), Image.Resampling.BILINEAR)
            got = np.asarray(img, F32)
            got.flags.writeable = False
            grown[(h, w)] = got
        return got

    def _ranked_tooth(self) -> np.ndarray:
        """The share of the sheet that lies lower than each pixel, its broad hills taken out.

        What a soft brush skips over is the paper's height nearby. `paper` is half clouds as
        broad as a hand, which would turn a dry stroke on and off; `fine` gives the low places the
        size of a few pixels that a brush leaves. Made once, on the same promise as `_paper_on`.
        """
        if self._height is not None:
            return self._height
        source, kept = self._toothed
        if source is not self.paper or kept is None:
            near = self.paper - blur(self.paper, _HILLS_PX * self.scale)
            height = _over_spread(near) + F32(_FINE_SHARE) * _over_spread(self.fine)
            kept = ranked(height).astype(F32)
            kept.flags.writeable = False
            self._toothed = self.paper, kept
        return kept

    def _window(self, rows: slice, columns: slice) -> Self:
        """A part of the sheet as a sheet of its own size, under the same paper, damp and scale.

        A wash laid in a window is the wash the whole sheet would have there, to the last bit, as
        long as the window is 20 full-size pixels wider than its cover on every side. The window
        has a seed of its own, from the sheet's and where it lies, so that what is drawn afresh
        in it is not drawn alike in the next.
        """
        part = copy.copy(self)
        for name in ("paper", "coarse", "fine", "wet", "gran"):
            setattr(part, name, getattr(self, name)[rows, columns])
        part.h, part.w = part.paper.shape
        if self._height is not None and self._bed is not None:
            part._height = self._height[rows, columns]
            down, across = (
                slice(first := min(round(at.start / self.scale), most - size), first + size)
                for at, size, most in zip((rows, columns), part._full, self._full, strict=True)
            )
            part._bed = self._bed[0][down, across], self._bed[1][down, across]
        part.seed = int(keyed_rng(self.seed, rows.start, columns.start).integers(1 << 31))
        part._rng = np.random.default_rng(part.seed)
        part._grown = (part.paper, {})
        part._tooth = (part.paper, part.seed, None)
        part._proud = (part.paper, part.seed, None)
        part._toothed = (part.paper, None)
        return part

    def pits(self, gamma: float) -> np.ndarray:
        """How readily pigment settles, from the paper's own height.

        Granulation on real paper is deposition following the tooth: the
        hollows take the heavy pigment, and they are the same hollows a dry
        brush skips over. Taking it from `paper` rather than from an unrelated
        field is what ties the two together.

        Source: `granulation` in docs/explanation/references.md.

        Args:
            gamma: How sharply it follows. Above 1 a pigment has to reach a
                real hollow before it settles.

        Returns:
            A field in 0 to 1, high in the pits.
        """
        return np.clip(1.0 - self.paper, 0.0, 1.0) ** F32(max(gamma, 0.05))

    def noise(
        self, cell: float, octaves: int = 2, rng: np.random.Generator | None = None
    ) -> np.ndarray:
        """One more noise field at this scale, from the sheet's own generator or another.

        Each call draws from the generator the five fields were drawn from, so
        a field depends on how many calls came before it, unless a generator is given.

        Args:
            cell: The coarsest feature size, in full-size pixels.
            octaves: How many halvings of `cell` are summed.
            rng: A generator to draw from, which leaves the sheet's own where it is.
        """
        return self._drawn(cell, octaves, self._rng if rng is None else rng)


def _over_spread(field: np.ndarray) -> np.ndarray:
    """A field about 0, over its own spread; a flat one is all 0."""
    return (field - field.mean()) / F32(max(float(field.std()), 1e-6))
