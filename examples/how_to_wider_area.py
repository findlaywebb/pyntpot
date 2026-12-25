"""Fetch a wider area: the first map's script with the cache made with wider fetch margins.

A track's payloads are fetched for the track's box plus a margin, 1500 m for the features and
the elevation and 2600 m for the land cover. The card is usually a little larger than the
track's box, and a long thin track gives a card that reaches further past the box than the
margin does. `overhang_m` measures how far the card reaches past the track's box, and `wider`
makes a `Cache` that fetches `margin_m` metres round the track instead. The Yr Wyddfa loop of
`tests/fixtures/yr-wyddfa` was recorded at 3000 m.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_wider_area.py route.gpx cache/ out/ you@example.org

It writes `out/wider.png` and logs the overhang against the margin. The margin is part of the
cache key, so a margin that differs from the one a cache was filled with fetches again, and
both sets of payloads then sit side by side in the directory. It does not make the card larger:
the card is clipped to its own box, so ground beyond it is never painted.
"""

import argparse
import logging
from pathlib import Path

from pyntpot.maps import (
    Basemap,
    Cache,
    Elevation,
    Features,
    FetchMargins,
    OpenTopoData,
    OverpassFeatures,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
)

log = logging.getLogger(__name__)

#: The ground fetched round the track's box, in metres: wide enough for the Yr Wyddfa loop's card.
MARGIN_M = 3000.0


def wider(cache_dir: Path, margin_m: float) -> Cache:
    """Return a cache in `cache_dir` that fetches `margin_m` metres round the track.

    The land cover is fetched at the larger of `margin_m` and its own 2600 m. Write the
    margin with a decimal point: `3000` and `3000.0` make different cache keys.
    """
    return Cache(cache_dir, FetchMargins(margin_m, max(margin_m, 2600.0)))


def overhang_m(basemap: Basemap) -> float:
    """Return how far, in metres, the card reaches past the track's own box on its widest side."""
    card_west, card_south, card_east, card_north = basemap.card.box
    west, south, east, north = basemap.bounds
    return max(west - card_west, south - card_south, card_east - east, card_north - north)


def main(
    out_dir: Path,
    *,
    track: Path,
    cache: Cache,
    features: Features,
    elevation: Elevation,
    style: Style | None = None,
) -> Path:
    """Paint a track's map from the payloads `cache` holds, and save it.

    Args:
        out_dir: Where `wider.png` is written; created when missing.
        track: The GPX file of the track.
        cache: The fetch cache, made by `wider`: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The path of the saved map, `out_dir / "wider.png"`.
    """
    route = Track.from_gpx(track)
    style = style or Style.default()
    basemap = fetch(route, cache, features, elevation, style)
    log.info(
        "the card reaches %.0f m past the track; fetched %.0f m",
        overhang_m(basemap),
        cache.margins.features_m,
    )
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    card = compose(plates, letter(plates, basemap, None, style), basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "wider.png"
    card.save(path)
    log.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map from a wider fetch.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where wider.png is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as an email"
    )
    parser.add_argument("--margin-m", type=float, default=MARGIN_M, help="metres to fetch round")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        track=args.track,
        cache=wider(args.cache_dir, args.margin_m),
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
    )
