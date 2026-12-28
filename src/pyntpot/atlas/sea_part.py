"""The sea of a map: whatever is not land, in one colour.

Key type: `Sea`.

It draws nothing and works in full-size pixels. Its shore is drawn by `Land`, and it has none of its own.

Invariants: it fills the map to its edge, and a sea shut in by land, such as the Caspian, with it; an island in either is land.
"""

from dataclasses import dataclass, replace

from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.atlas.regions import Regions
from pyntpot.atlas.shores import sea_lines
from pyntpot.atlas.standing import holds_points, square_px
from pyntpot.charts import Coloured, Drawn, Manner
from pyntpot.charts.lines_and_shapes import water_lining

#: The colour of a sea that is given none.
_BLUE = "cerulean"


@dataclass(frozen=True, eq=False)
class Sea:
    """The sea, coloured.

    Attributes:
        on: The map.
        colour: A `#rrggbb`, a pigment's name, None for cerulean in every manner, for a sea takes no pot, or empty for no colour.
        strength: How strong the colour is beside the manner's own.
        round: The land it is round, when that is not every country: regions of a set of the caller's own.
        lined: How many water-lines shade it off every shore, further apart and paler as they go out; six reach 60 pixels. A small island has
            fewer, and a speck none. They stop at words and at solid shapes.

    Raises:
        ValueError: When `lined` is under 0.
    """

    on: MapPanel
    colour: str | None = None
    strength: float = 1.0
    round: Area | None = None
    lined: int = 0

    def __post_init__(self) -> None:
        """Refuse less than no lines."""
        if self.lined < 0:
            raise ValueError(f"Sea: lined is {self.lined}, and is 0 or more")

    def drawn(self, manner: Manner) -> Drawn:
        """The map less its land, and the lines that shade it."""
        colour = _BLUE if self.colour is None else self.colour
        shapes = sea_shapes(self.on, self.on.land(self.round))
        lines = water_lining(sea_lines(self.on, shapes, self.lined))
        colours = [replace(each, colour=colour, strength=self.strength) for each in shapes]
        return Drawn(colours=colours if colour else [], lines=lines)


def sea_shapes(on: MapPanel, land: Regions) -> list[Coloured]:
    """What of a map is not land, as shapes to colour: the sea, and those shut in by land."""
    outlines, shut_in = on_page_shapes(land.rings(), on)
    sea = Coloured([on.rim], "#000000", holes=outlines)
    if not shut_in:
        return [sea]
    # The land round a shut-in sea is not in it: only what is smaller than the sea can be its island.
    islands = [
        ring
        for ring in outlines
        if any(
            square_px(ring) < square_px(water) and holds_points(water, ring[:1])[0]
            for water in shut_in
        )
    ]
    return [sea, Coloured(shut_in, "#000000", holes=islands)]
