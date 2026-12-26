"""Fixture providers that answer from the test place's payloads instead of the network.

`FixtureFeatures` and `FixtureElevation` implement the `Features` and `Elevation`
protocols with the shipped providers' ids and credits, so a cache key computed for the
real providers finds the fixture files. They ignore the box and sample count they are
asked for and always return the fixture payloads, read from the fixture's files. Each records the name of every method
called on it in `calls`, so a test can count fetches.
"""

from pyntpot.maps.credit import Credit
from pyntpot.maps.providers.base import ElevationGrid
from pyntpot.maps.providers.payload import FeaturePayload
from pyntpot.maps.track import BoundingBox

from support.paths import FIXTURE_DIR, KEY

#: The shipped Overpass provider's credit, written out here.
OSM_CREDIT = Credit(
    text="© OpenStreetMap contributors",
    url="https://www.openstreetmap.org/copyright",
    short="© OpenStreetMap contributors (openstreetmap.org/copyright)",
)

#: The shipped OpenTopoData provider's credit for its default dataset, written out here.
SRTM_CREDIT = Credit(
    text="Elevation: NASA SRTM via OpenTopoData",
    url="https://www.opentopodata.org/",
    short="elevation: NASA SRTM",
)


class FixtureFeatures:
    """The test place's feature and land cover payloads, under the Overpass provider's id."""

    id = "overpass"
    credit = OSM_CREDIT

    def __init__(self) -> None:
        """Start with no calls recorded."""
        self.calls: list[str] = []

    def features(self, box: BoundingBox) -> FeaturePayload:
        """Return the fixture's feature payload, whatever the box."""
        del box
        self.calls.append("features")
        return FeaturePayload.from_json((FIXTURE_DIR / f"overpass-{KEY}.json").read_text())

    def landcover(self, box: BoundingBox) -> FeaturePayload:
        """Return the fixture's land cover payload, whatever the box."""
        del box
        self.calls.append("landcover")
        return FeaturePayload.from_json((FIXTURE_DIR / f"landcover-{KEY}.json").read_text())


class FixtureElevation:
    """The test place's elevation grid, under the OpenTopoData SRTM provider's id."""

    id = "opentopodata-srtm30m"
    credit = SRTM_CREDIT

    def __init__(self) -> None:
        """Start with no calls recorded."""
        self.calls: list[str] = []

    def grid(self, box: BoundingBox, n: int) -> ElevationGrid:
        """Return the fixture's elevation grid, whatever the box and sample count."""
        del box, n
        self.calls.append("grid")
        return ElevationGrid.from_json((FIXTURE_DIR / f"elevation-{KEY}.json").read_text())
