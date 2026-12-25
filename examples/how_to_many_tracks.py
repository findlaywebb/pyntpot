"""Map many tracks sharing one cache: one loop over the GPX files, one `Cache`.

`main` makes one `Cache` and one pair of providers, then fetches, paints, letters and composes
each track in turn into `out/<track name>.png`. A track keeps its own payloads and plates in
the cache under its own key, so the tracks do not disturb each other, and a second run over the
same files fetches nothing and paints nothing. Two tracks over the same ground, the same
providers and the same margins share one set of payloads.

Run it with a cache directory, an output directory, a contact and the tracks::

    uv run python examples/how_to_many_tracks.py cache/ out/ you@example.org a.gpx b.gpx

It paints the tracks one after another with one pair of providers, so the pauses and the budgets
of the public servers hold across the whole run. A track that cannot be fetched stops the run.
"""

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path

from pyntpot.maps import (
    Cache,
    Elevation,
    Features,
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


def main(
    out_dir: Path,
    *,
    tracks: Sequence[Path],
    cache_dir: Path,
    features: Features,
    elevation: Elevation,
    style: Style | None = None,
) -> list[Path]:
    """Paint a map for each GPX file in `tracks`, all through one cache, and save them.

    Args:
        out_dir: Where `<track name>.png` is written for each track; created when missing.
        tracks: The GPX files. Give them different names: a map is named for its file.
        cache_dir: The one fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The paths of the saved maps, in the order of `tracks`.
    """
    cache = Cache(cache_dir)
    style = style or Style.default()
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for gpx in tracks:
        route = Track.from_gpx(gpx)
        basemap = fetch(route, cache, features, elevation, style)
        log.info("%s is cached under %s", gpx.name, basemap.key)
        plates = paint(basemap, style, cache.plates_dir(basemap.key))
        card = compose(plates, letter(plates, basemap, None, style), basemap, style)
        path = out_dir / f"{gpx.stem}.png"
        card.save(path)
        written.append(path)
        log.info("wrote %s", path)
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a map for each of several tracks.")
    parser.add_argument("cache_dir", type=Path, help="the one fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the maps are written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as an email"
    )
    parser.add_argument("tracks", nargs="+", type=Path, help="the GPX files to map")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        tracks=args.tracks,
        cache_dir=args.cache_dir,
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
    )
