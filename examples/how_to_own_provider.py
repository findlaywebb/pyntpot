"""How-to: feed the route map from saved files through two providers of your own.

`fetch` takes any features provider that satisfies `Features` and any elevation provider
that satisfies `Elevation`. This script writes one of each, `SavedFeatures` and
`SavedElevation`, which read three files saved on disk instead of asking a server, and
paints the map `examples/route_map.py` paints from them. Nothing here touches the network.

Key names:

- `SavedFeatures`: the feature and land cover payloads, each read from one saved file.
- `saved_payload`: one saved file read into a `FeaturePayload`.
- `SavedElevation`: the elevation grid, one saved file in the fetch cache's elevation format.
- `file_id`: the `id` both give themselves, made from the bytes of the files they read, so
  the fetch cache key changes when a file does.
- `OSM_CREDIT`, `SRTM_CREDIT`: the credits the saved data is owed.

A provider here answers with its whole file whatever box it is asked for, so the files must
cover the track. `SavedElevation` checks that its grid does and raises `ProviderError` when
it does not; `SavedFeatures` cannot tell, and a file of other ground paints an empty map.

Public names it uses, all from `pyntpot.maps`: `BoundingBox`, `Cache`, `Credit`,
`ElevationGrid`, `FeaturePayload`, `ProviderError`, `Style`, `Track`, `compose`, `fetch`,
`letter` and `paint`. It writes `out_dir / "own-provider.png"`.

Run it with a track, the three saved files, a cache directory and an output directory::

    uv run python examples/how_to_own_provider.py route.gpx features.json landcover.json elevation.json cache/ out/
"""

import argparse
import hashlib
import logging
from pathlib import Path

from pyntpot.maps import (
    BoundingBox,
    Cache,
    Credit,
    ElevationGrid,
    FeaturePayload,
    ProviderError,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
)

log = logging.getLogger(__name__)

#: The credit OpenStreetMap data is owed, whoever serves it.
OSM_CREDIT = Credit(
    text="© OpenStreetMap contributors",
    url="https://www.openstreetmap.org/copyright",
    short="© OpenStreetMap contributors (openstreetmap.org/copyright)",
)
#: The credit NASA's SRTM elevation data is owed when it was saved from OpenTopoData.
SRTM_CREDIT = Credit(
    text="Elevation: NASA SRTM via OpenTopoData",
    url="https://www.opentopodata.org/",
    short="elevation: NASA SRTM",
)
#: How far, in degrees, a saved grid's edge may fall short of the box asked for.
EDGE_SLACK_DEG = 1e-6


def file_id(prefix: str, *files: Path) -> str:
    """Name a source by the bytes of the files it reads.

    Args:
        prefix: What kind of source it is, such as `saved-features`.
        *files: The files the source reads, in a fixed order.

    Returns:
        The prefix, a hyphen and the first 12 hex characters of the files' `sha256`.

    Raises:
        ProviderError: When a file cannot be read.
    """
    digest = hashlib.sha256()
    for path in files:
        try:
            digest.update(path.read_bytes())
        except OSError as exc:
            raise ProviderError(f"{path} cannot be read: {exc}") from exc
    return f"{prefix}-{digest.hexdigest()[:12]}"


def saved_payload(path: Path) -> FeaturePayload:
    """Read one saved features file into the records a features provider returns.

    Raises:
        ProviderError: When the file cannot be read or is not a features payload.
    """
    try:
        return FeaturePayload.from_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ProviderError(f"{path} is not a features payload: {exc!r}") from exc


class SavedFeatures:
    """A features provider that reads two saved features files.

    Attributes:
        id: The source's name in the fetch cache key, from `file_id`.
        credit: The attribution the files' data is owed.
    """

    def __init__(self, features: Path, landcover: Path, credit: Credit = OSM_CREDIT) -> None:
        """Name the two files and take the id from what they hold now.

        Args:
            features: The saved answer to a feature query: an Overpass reply, or a
                features file from a fetch cache.
            landcover: The saved answer to a land cover query, in the same format.
            credit: The attribution the data is owed.

        Raises:
            ProviderError: When either file cannot be read.
        """
        self._features = features
        self._landcover = landcover
        self.id = file_id("saved-features", features, landcover)
        self.credit = credit

    def features(self, box: BoundingBox) -> FeaturePayload:
        """Return the feature file's payload, whatever the box.

        Raises:
            ProviderError: When the file is not a features payload.
        """
        del box
        return saved_payload(self._features)

    def landcover(self, box: BoundingBox) -> FeaturePayload:
        """Return the land cover file's payload, whatever the box.

        Raises:
            ProviderError: When the file is not a features payload.
        """
        del box
        return saved_payload(self._landcover)


class SavedElevation:
    """An elevation provider that reads one saved grid.

    Attributes:
        id: The source's name in the fetch cache key, from `file_id`.
        credit: The attribution the grid's data is owed.
    """

    def __init__(self, grid: Path, credit: Credit = SRTM_CREDIT) -> None:
        """Name the file and take the id from what it holds now.

        Args:
            grid: The saved grid, in the fetch cache's elevation file format.
            credit: The attribution the data is owed.

        Raises:
            ProviderError: When the file cannot be read.
        """
        self._grid = grid
        self.id = file_id("saved-elevation", grid)
        self.credit = credit

    def grid(self, box: BoundingBox, n: int) -> ElevationGrid:
        """Return the saved grid when it covers the box.

        Args:
            box: The ground the grid is wanted for.
            n: The samples a side asked for; the saved grid keeps its own.

        Raises:
            ProviderError: When the file is not a grid, or its box does not cover `box`.
        """
        del n
        try:
            saved = ElevationGrid.from_json(self._grid.read_text(encoding="utf-8"))
        except (OSError, KeyError, TypeError, ValueError) as exc:
            raise ProviderError(f"{self._grid} is not an elevation grid: {exc!r}") from exc
        covered = (
            saved.box.south <= box.south + EDGE_SLACK_DEG
            and saved.box.west <= box.west + EDGE_SLACK_DEG
            and saved.box.north >= box.north - EDGE_SLACK_DEG
            and saved.box.east >= box.east - EDGE_SLACK_DEG
        )
        if not covered:
            raise ProviderError(f"{self._grid} covers {tuple(saved.box)}, not {tuple(box)}")
        return saved


def main(
    out_dir: Path,
    *,
    track: Path,
    features: SavedFeatures,
    elevation: SavedElevation,
    cache_dir: Path,
) -> Path:
    """Paint the route map from the two providers and save it.

    Args:
        out_dir: Where the picture is written; created when missing.
        track: The GPX file of the route.
        features: The features provider.
        elevation: The elevation provider.
        cache_dir: The fetch cache: the payloads the providers hand over, and the plates
            painted from them.

    Returns:
        The path of the saved picture, `out_dir / "own-provider.png"`.
    """
    gps_track = Track.from_gpx(track)
    cache = Cache(cache_dir)
    style = Style.default()
    basemap = fetch(gps_track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, None, style)
    route_map = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "own-provider.png"
    route_map.save(path)
    log.info("wrote %s from %s and %s", path, features.id, elevation.id)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map from saved provider files.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("features", type=Path, help="the saved feature payload")
    parser.add_argument("landcover", type=Path, help="the saved land cover payload")
    parser.add_argument("elevation", type=Path, help="the saved elevation grid")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the picture is written")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        track=args.track,
        features=SavedFeatures(args.features, args.landcover),
        elevation=SavedElevation(args.elevation),
        cache_dir=args.cache_dir,
    )
