"""The graticule: a map's meridians and parallels, and the line round it.

Key type: `Graticule`.

It draws nothing and works in full-size pixels.

Invariants: a parallel is where its latitude is all along, and not a chord; toward a pole that is a point only the meridians of the
quarters go on, so that they do not run together to a blot.
"""

import math
from dataclasses import dataclass

import numpy as np

from pyntpot.atlas.edges import Seam
from pyntpot.atlas.map_panel import MapPanel
from pyntpot.atlas.page_cutting import on_page_lines
from pyntpot.atlas.projections import EqualEarth, Mercator
from pyntpot.atlas.sphere import along_degrees, vectors
from pyntpot.charts import Drawn, Inked, Manner, PenName
from pyntpot.ink import Pen

#: How far apart the points of a line are, in degrees.
_STEP_DEG = 1.0
#: How far a line is kept from the cut it begins at, in degrees.
_HAIR = 1e-6
#: The longitudes that go on to a pole.
_QUARTER = 90.0


@dataclass(frozen=True)
class Graticule:
    """Lines of longitude and latitude over a map, and its edge.

    Attributes:
        on: The map.
        every: How many degrees apart the lines are: one number, or one for the meridians and one for the parallels.
        pen: What they are drawn with.
        rim: What the edge of the map is drawn with; None draws none.
        gives_way: Whether the lines and the edge stop where a word, a key or a solid shape stands.

    Raises:
        ValueError: When a spacing is not over 0 and up to 90.
    """

    on: MapPanel
    every: float | tuple[float, float] = 15.0
    pen: PenName | Pen = "hair"
    rim: PenName | Pen | None = "outline"
    gives_way: bool = True

    def __post_init__(self) -> None:
        """Refuse a spacing that is no part of the way round."""
        if not all(0 < step <= _QUARTER for step in self._steps):
            raise ValueError(f"Graticule: every is over 0 and up to 90 degrees, got {self.every}")

    @property
    def _steps(self) -> tuple[float, float]:
        """How far apart the meridians are, and the parallels."""
        return self.every if isinstance(self.every, tuple) else (self.every, self.every)

    def drawn(self, manner: Manner) -> Drawn:
        """The lines, and the edge over them."""
        del manner  # Its pens are named.
        aside, up = self._steps
        lats = [n * up for n in range(-math.floor(90 / up), math.floor(90 / up) + 1)]
        parallels = [self._line([(-180, lat), (180, lat)]) for lat in lats if abs(lat) < _QUARTER]
        # Where a pole is a point, most stop at the last parallel before it.
        at_a_point = not isinstance(self.on.projection, EqualEarth | Mercator)
        meridians = []
        for n in range(math.ceil(360 / aside)):
            lng = -180 + n * aside
            stops = at_a_point and lng % _QUARTER
            far = max((lat for lat in lats if lat < _QUARTER), default=0) if stops else _QUARTER
            meridians.append(self._line([(lng, -far), (lng, far)], straight=True))
        lines = on_page_lines([*parallels, *meridians], self.on)
        drawn = [Inked(lines, self.pen, "free", gives_way=self.gives_way)]
        if self.rim is not None:
            rim = self.on.rim
            ruled = len(rim) == len(self.on.box)
            closed = np.concatenate([rim, rim[:1]])
            hand = "ruled" if ruled else "free"
            drawn.append(Inked([closed], self.rim, hand, gives_way=self.gives_way))
        return Drawn(lines=drawn)

    def _line(self, ends: list[tuple[float, float]], *, straight: bool = False) -> np.ndarray:
        """A meridian, or a parallel all the way round from the map's own cut, as vectors."""
        line = along_degrees(np.array(ends, np.float64), _STEP_DEG)
        edge = self.on.projection.edge
        middle = edge.middle_lng if isinstance(edge, Seam) else 0.0
        if straight:
            if isinstance(edge, Seam) and abs((line[0, 0] - middle) % 360 - 180) < _HAIR:
                line[:, 0] += _HAIR
            return vectors(line)
        line[:, 0] = middle + np.clip(line[:, 0], -180 + _HAIR, 180 - _HAIR)
        return vectors(line)
