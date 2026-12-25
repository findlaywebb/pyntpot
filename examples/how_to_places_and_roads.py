"""Letter a settlement or choose a road: the first map's script with `places` and `roads` passed to `letter`.

`Annotations.places` names settlements the map must letter even when its own ranking would
leave them out, and `Annotations.roads` names the roads to letter, by number or by the name
OpenStreetMap gives them, in place of the roads it picks. `ANNOTATIONS` asks the Ambleside
loop of `tests/fixtures/ambleside` for the hamlet of Clappersgate, the suburb of Waterhead and the A593.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_places_and_roads.py route.gpx cache/ out/ you@example.org

It writes `out/places.png` and logs the settlements and roads the map lettered. A place is
lettered only when it lies within 1.5 km of the route; a name that matches no place is left
out without a word, and a name that matches no road the map draws raises `ValueError`.
"""

import argparse
import logging
from pathlib import Path

from pyntpot.maps import (
    Annotations,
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

#: The settlements to letter whatever their rank, and the roads to letter in place of the picked ones.
ANNOTATIONS = Annotations(places=("Clappersgate", "Waterhead"), roads=("A593",))


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: Features,
    elevation: Elevation,
    style: Style | None = None,
) -> Path:
    """Paint a track's map with `ANNOTATIONS` lettered, and save it.

    Args:
        out_dir: Where `places.png` is written; created when missing.
        track: The GPX file of the track.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The path of the saved map, `out_dir / "places.png"`.
    """
    route = Track.from_gpx(track)
    cache = Cache(cache_dir)
    style = style or Style.default()
    basemap = fetch(route, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, ANNOTATIONS, style)
    for label in lettering.labels:
        if label.kind in ("settlement", "road"):
            log.info("lettered %s %s", label.kind, label.name)
    card = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "places.png"
    card.save(path)
    log.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map with places and roads chosen.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where places.png is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as an email"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        track=args.track,
        cache_dir=args.cache_dir,
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
    )
