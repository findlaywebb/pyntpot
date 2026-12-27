"""The sea of a map: whatever is not land, in one colour.

Key type: `Sea`.

It draws nothing and works in full-size pixels. Its shore is drawn by `Land`, and it has none of its own.

Invariants: it fills the map to its edge, and a sea shut in by land, such as the Caspian, with it.
"""

from dataclasses import dataclass

from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.charts import Coloured, Drawn, Manner


@dataclass(frozen=True, eq=False)
class Sea:
    """The sea, coloured.

    Attributes:
        on: The map.
        colour: A `#rrggbb`, a pigment's name, or None for the manner's next pot.
        strength: How strong the colour is beside the manner's own.
        round: The land it is round, when that is not every country: regions of a set of the caller's own.
    """

    on: MapPanel
    colour: str | None = None
    strength: float = 1.0
    round: Area | None = None

    def drawn(self, manner: Manner) -> Drawn:
        """The map less its land."""
        colour = manner.pots[0] if self.colour is None else self.colour
        land, shut_in = on_page_shapes(self.on.found(self.round).rings(), self.on)
        sea = Coloured([self.on.rim], colour, holes=land, strength=self.strength)
        inner = Coloured(shut_in, colour, strength=self.strength)
        return Drawn(colours=[each for each in (sea, inner) if each.shapes])
