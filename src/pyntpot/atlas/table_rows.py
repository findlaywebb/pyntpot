"""A table matched to a map: whose row each is, and what is refused by its row.

Key functions: `with_rows`, regions with those that a table parts from their country;
`regions_of`, the region that each row names; `amounts_of`, a column of amounts, one for each row;
`on_the_map`, which rows the map shows; `refuse_unequal`, a map that would lie about an amount spread over an area.

It draws nothing.

Invariants: nothing a table has is left out in silence: a row that cannot be shown is refused, with its number and what would do,
or is left out because the caller said that it may be.
"""

import logging
from collections.abc import Sequence

import numpy as np
import numpy.typing as npt

from pyntpot.atlas.areas import rows_of
from pyntpot.atlas.map_panel import MapPanel
from pyntpot.atlas.projections import Globe
from pyntpot.atlas.regions import Region, Regions
from pyntpot.charts.table_checks import as_long_as, numbers

logger = logging.getLogger(__name__)

#: How much larger one drawn area may be than another of the same size on the Earth.
MOST_UNEQUAL = 1.1
#: The most points that areas are compared at.
_ENOUGH = 3000
#: How near a pole a place is no longer measured at, in degrees.
_BY_A_POLE = 89.5


def with_rows(among: Regions, which: object) -> Regions:
    """Some regions with each part that a table has a row for made one of its own, such as French Guiana out of France."""
    names = [name for name in rows_of(which) if isinstance(name, str)]
    return among.parted(*(name for name in names if among.has_part(name)))


def regions_of(part: str, which: object, among: Regions, *, often: bool = False) -> list[Region]:
    """The region that each row of a table names; one may have many rows when it comes `often`.

    Raises:
        ValueError: When a row has no name or one that finds none, or two rows name one; the message has their numbers.
    """
    if isinstance(which, str):
        raise ValueError(  # noqa: TRY004 - a text is a sequence of names of one letter
            f"{part}: a table has a column of names, and {which!r} is one name"
        )
    found: list[Region] = []
    first: dict[int, int] = {}
    names = rows_of(which)
    for row, name in enumerate(names):
        if not isinstance(name, str) or not name:
            raise ValueError(f"{part}: row {row} has no name")
        try:
            region = among[name]
        except ValueError as exc:
            raise ValueError(f"{part}: row {row}: {exc}") from exc
        before = first.setdefault(id(region), row)
        if before != row and not often:
            raise ValueError(
                f"{part}: rows {before} and {row}, {names[before]!r} and {name!r}, are both {region.name}: add them "
                "up, or leave one out"
            )
        found.append(region)
    if not found:
        raise ValueError(f"{part}: the table has no rows")
    return found


def amounts_of(
    part: str, rows: Sequence[object], values: npt.ArrayLike | Sequence[float | None]
) -> np.ndarray:
    """A column of amounts, one for each row, with NaN for a gap.

    Raises:
        ValueError: When it is not as long as the table, or a value has no end.
    """
    given = numbers(values)
    as_long_as(part, names=rows, values=given)
    endless = np.flatnonzero(np.isinf(given))
    if len(endless):
        raise ValueError(f"{part}: row {endless[0]} is {given[endless[0]]}, which is no amount")
    return given


def on_the_map(
    part: str, names: Sequence[str], shown: Sequence[bool], *, may_leave_out: bool
) -> np.ndarray:
    """Which rows the map shows, when those that it does not may be left out.

    Raises:
        ValueError: When a row is not on the map and may not be left out, or when none is on it.
    """
    there = np.asarray(shown, bool)
    if not there.any():
        raise ValueError(f"{part}: none of the table is on this map")
    row = int(np.argmin(there))
    if not there[row] and not may_leave_out:
        raise ValueError(
            f"{part}: row {row}, {names[row]}, is not on this map: leave it out of the table, or say "
            "may_leave_out=True"
        )
    return there


def refuse_unequal(part: str, on: MapPanel, outlines: Sequence[np.ndarray], *, so: str) -> None:
    """Refuse a map on which one area is drawn much larger than another that is as large on the Earth.

    Args:
        part: The part's name.
        on: The map.
        outlines: What of it has a number, in full-size pixels.
        so: What the message says would do besides another projection; may be empty.

    Raises:
        ValueError: When the largest scale is more than a tenth over the smallest.
    """
    points = np.concatenate([np.asarray(ring) for ring in outlines])
    lng, lat = on.read(points[:: max(len(points) // _ENOUGH, 1)])
    kept = np.isfinite(lng) & np.isfinite(lat) & (np.abs(np.nan_to_num(lat)) < _BY_A_POLE)
    places = np.stack([lng, lat], axis=1)[kept]
    if not len(places):
        return
    scales = on.area_scale(places)
    small, large = int(scales.argmin()), int(scales.argmax())
    times = float(scales[large] / max(scales[small], 1e-9))
    if times <= MOST_UNEQUAL:
        return
    globe = isinstance(on.projection, Globe)
    instead = (
        "MapPanel.about the same place with a reach of 90 has the same half of the Earth with its areas right"
        if globe
        else "leave its projection out, and one that keeps areas is chosen"
    )
    much = f"{times:.1f} times" if times < 100 else "hundreds of times"  # noqa: PLR2004 - no more to say
    raise ValueError(
        f"{part}: this map draws an area at {_place(places[large])} {much} as large as the same at {_place(places[small])}, "
        f"so the eye would add up what is not there: {instead}{so}"
    )


def _place(place: np.ndarray) -> str:
    """A longitude and a latitude as they are read out."""
    lng, lat = place.tolist()
    return f"({lng:.0f}, {lat:.0f})"
