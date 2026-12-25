"""Handle a failed fetch in a script: catch `FetchError`, read its cause, and say what to do.

`fetch` raises `FetchError` when a provider could not answer, with the provider's own
error as the cause. A `ProviderBudgetExceededError` cause means the provider refused the
call because it would pass its usage budget, before any request was sent; any other
`ProviderError` means the servers failed or the reply was unusable. `fetch_or_explain`
tells the two apart and logs what a rerun will do. Payloads fetched before the failure
stay in the cache, so a rerun asks only for what is missing.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_fetch_failures.py route.gpx cache/ out/ you@example.org

It writes `out/map.png` and exits with status 0, or logs the failure and exits with
status 1. It does not retry or wait: when to run again is the caller's choice.
"""

import argparse
import logging
import sys
from pathlib import Path

from pyntpot.maps import (
    Basemap,
    Cache,
    Elevation,
    Features,
    FetchError,
    OpenTopoData,
    OverpassFeatures,
    ProviderBudgetExceededError,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
)

log = logging.getLogger(__name__)


def fetch_or_explain(
    track: Track, cache: Cache, features: Features, elevation: Elevation, style: Style
) -> Basemap | None:
    """Fetch a track's basemap, or log why the fetch failed and return `None`."""
    try:
        return fetch(track, cache, features, elevation, style)
    except FetchError as error:
        if isinstance(error.__cause__, ProviderBudgetExceededError):
            log.warning("out of budget, nothing was sent: %s", error.__cause__)
            log.warning("run again with a new provider, or tomorrow")
        else:
            log.warning("the fetch failed: %s", error)
            log.warning("run again later; what was fetched is kept in %s", cache.directory)
        return None


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: Features,
    elevation: Elevation,
    style: Style | None = None,
) -> Path | None:
    """Paint a track's map and save it, or return `None` when the fetch failed.

    Args:
        out_dir: Where `map.png` is written; created when missing.
        track: The GPX file of the track.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The path of the saved map, `out_dir / "map.png"`, or `None` when the fetch failed.
    """
    gps_track = Track.from_gpx(track)
    cache = Cache(cache_dir)
    style = style or Style.default()
    basemap = fetch_or_explain(gps_track, cache, features, elevation, style)
    if basemap is None:
        return None
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, None, style)
    route_map = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "map.png"
    route_map.save(path)
    log.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map, or say why the fetch failed.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where map.png is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as an email"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    written = main(
        args.out_dir,
        track=args.track,
        cache_dir=args.cache_dir,
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
    )
    sys.exit(0 if written is not None else 1)
