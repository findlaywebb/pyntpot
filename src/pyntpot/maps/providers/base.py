"""What a feature or elevation provider promises, and the grid an elevation provider returns.

Key types: `Features`, a source of feature and land cover payloads for a bounding box; `Elevation`, a source of elevation grids; `ElevationGrid`, an `n` by `n`
lattice of elevations over a box; `ProviderError`, raised when a provider cannot answer;
and `ProviderBudgetExceededError`, raised before the call that would pass a provider's
usage budget. Both errors are public, as `pyntpot.maps.ProviderError` and
`pyntpot.maps.ProviderBudgetExceededError`; `Cache.ensure`, and so `fetch`, raises
`FetchError` from them.

The two protocols are the package's only protocols, and both are exported from
`pyntpot.maps` as the way to feed `fetch` and `Cache` from another source. A features
provider offers `id`, `credit`, `features(box)` and `landcover(box)`, and returns a
`FeaturePayload` (`maps.providers.payload`): records of nodes, ways and relations with
OpenStreetMap tags, which a provider builds from any source. An elevation provider offers `id`,
`credit` and `grid(box, n)`, returning an `ElevationGrid`. A provider's `id` enters the
fetch cache key, so it changes whenever the provider's output changes; its `credit` is
the `Credit` its data is owed. A provider signals failure with `ProviderError` or
`ProviderBudgetExceededError`. The protocols are structural and not runtime checkable:
a provider is checked statically. This module fetches nothing, holds no state and
imports nothing from the painter: the shipped providers and any caller's own implement
the protocols elsewhere.

Invariants: `ElevationGrid.to_json` writes the same bytes as the fetch cache's elevation
file (keys `n`, `bbox`, `lats`, `lons`, `elev`, default separators, no trailing
newline), and `from_json` then `to_json` reproduces such a file byte for byte.
"""

import json
from dataclasses import dataclass
from typing import Protocol, Self

from pyntpot.maps.credit import Credit
from pyntpot.maps.providers.payload import FeaturePayload
from pyntpot.maps.track import BoundingBox


class ProviderError(RuntimeError):
    """A provider could not answer: every endpoint failed or the reply was unusable."""


class ProviderBudgetExceededError(ProviderError):
    """A provider refused a call because it would pass the provider's usage budget."""


@dataclass(frozen=True, kw_only=True)
class ElevationGrid:
    """An `n` by `n` lattice of elevations over a bounding box.

    Attributes:
        n: Samples per side.
        box: The south, west, north, east degrees the lattice spans.
        lats: The `n` sample latitudes, south to north.
        lons: The `n` sample longitudes, west to east.
        elev: The `n * n` elevations in metres, row by row from the south, each row
            west to east.
    """

    n: int
    box: BoundingBox
    lats: tuple[float, ...]
    lons: tuple[float, ...]
    elev: tuple[float, ...]

    def to_json(self) -> str:
        """Return the grid in the fetch cache's elevation file format."""
        return json.dumps(
            {
                "n": self.n,
                "bbox": list(self.box),
                "lats": list(self.lats),
                "lons": list(self.lons),
                "elev": list(self.elev),
            }
        )

    @classmethod
    def from_json(cls, text: str) -> Self:
        """Read a grid from the fetch cache's elevation file format.

        Raises:
            KeyError: When a key is missing.
            json.JSONDecodeError: When the text is not JSON.
        """
        data = json.loads(text)
        return cls(
            n=int(data["n"]),
            box=BoundingBox(*(float(v) for v in data["bbox"])),
            lats=tuple(float(v) for v in data["lats"]),
            lons=tuple(float(v) for v in data["lons"]),
            elev=tuple(float(v) for v in data["elev"]),
        )


class Features(Protocol):
    """A source of features and land cover for a bounding box.

    `id` names the source stably across processes, so the fetch cache can key on it.
    A payload is a `FeaturePayload`: the nodes, ways and relations in the box, tagged
    with OpenStreetMap's keys and values, whatever source they came from.
    """

    @property
    def id(self) -> str:
        """The stable name of this source."""
        ...

    @property
    def credit(self) -> Credit:
        """The attribution this source's data is owed."""
        ...

    def features(self, box: BoundingBox) -> FeaturePayload:
        """Return the roads, water, coast, woods, places and landmarks in the box."""
        ...

    def landcover(self, box: BoundingBox) -> FeaturePayload:
        """Return the land cover areas in the box."""
        ...


class Elevation(Protocol):
    """A source of elevation grids.

    `id` names the source stably across processes, so the fetch cache can key on it.
    """

    @property
    def id(self) -> str:
        """The stable name of this source."""
        ...

    @property
    def credit(self) -> Credit:
        """The attribution this source's data is owed."""
        ...

    def grid(self, box: BoundingBox, n: int) -> ElevationGrid:
        """Return an `n` by `n` elevation grid over the box."""
        ...
