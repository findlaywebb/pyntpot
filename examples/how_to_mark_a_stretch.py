"""Mark a stretch of the route: the first map's script with two spans passed to `letter`.

A `SpanRequest` names a stretch and says where it starts and ends, by point index, by
kilometre or by seconds from the start. `Annotations.spans` carries the requests to
`letter`, which draws a line beside each stretch and letters its name. `STRETCHES` holds
two for the Ambleside loop of `tests/fixtures/ambleside`: the climb of Loughrigg Fell and
the shore of Rydal Water.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_mark_a_stretch.py route.gpx cache/ out/ you@example.org

It writes `out/stretch.png`. It does not find climbs for you (`candidate_export` lists
them for a track with elevations), and a map carries at most three spans.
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
    SpanRequest,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
)

log = logging.getLogger(__name__)

#: The stretches to mark, best first, in kilometres along the Ambleside loop.
STRETCHES: tuple[SpanRequest, ...] = (
    SpanRequest(name="Up Loughrigg Fell", kind="climb", from_km=2.2, to_km=4.2),
    SpanRequest(name="Rydal Water", kind="shore", intent="good", from_km=5.4, to_km=6.9),
)


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: Features,
    elevation: Elevation,
    style: Style | None = None,
) -> Path:
    """Paint a track's map with `STRETCHES` marked beside the route, and save it.

    Args:
        out_dir: Where `stretch.png` is written; created when missing.
        track: The GPX file of the track.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The path of the saved map, `out_dir / "stretch.png"`.
    """
    gps_track = Track.from_gpx(track)
    cache = Cache(cache_dir)
    style = style or Style.default()
    basemap = fetch(gps_track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    annotations = Annotations(spans=STRETCHES)
    lettering = letter(plates, basemap, annotations, style)
    for span in lettering.spans:
        log.info("marked %s, points %d to %d", span.name, span.i0, span.i1)
    route_map = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "stretch.png"
    route_map.save(path)
    log.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map with stretches marked.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where stretch.png is written")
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
