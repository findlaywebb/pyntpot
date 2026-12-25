"""Map a planned route: build the `Track` from points instead of reading a recorded GPX track.

`Track.from_gpx` reads a GPX file's recorded track points and nothing else, so a planned
route (GPX `rtept` elements) reads as no track. A `Track` is only two lists, the latitudes
and the longitudes, so any file you can read points from will do. `planned_route` reads a
GPX route with the standard library, and `points_file` reads a text file of
`latitude,longitude` lines.

Run it with a route, a cache directory, an output directory and a contact::

    uv run python examples/how_to_planned_route.py plan.gpx cache/ out/ you@example.org

It writes `out/planned.png`. A file ending in `.gpx` is read as a GPX route, any other as
lines of points. It does not plan a route or snap one to paths: the map draws straight
lines between the points you give it.
"""

import argparse
import logging
import xml.etree.ElementTree as ET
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


def planned_route(path: Path) -> Track:
    """Read a GPX file's route points, in file order, as a track."""
    points = [el for el in ET.parse(path).iter() if el.tag.rsplit("}", 1)[-1] == "rtept"]
    return Track(
        lat=[float(point.attrib["lat"]) for point in points],
        lng=[float(point.attrib["lon"]) for point in points],
    )


def points_file(path: Path) -> Track:
    """Read a text file of `latitude,longitude` lines, blank lines skipped, as a track."""
    pairs = [line.split(",") for line in path.read_text().splitlines() if line.strip()]
    return Track(lat=[float(lat) for lat, _ in pairs], lng=[float(lng) for _, lng in pairs])


def main(
    out_dir: Path,
    *,
    route_file: Path,
    cache_dir: Path,
    features: Features,
    elevation: Elevation,
    style: Style | None = None,
) -> Path:
    """Paint the map of a planned route read from a GPX route or a file of points, and save it.

    Args:
        out_dir: Where `planned.png` is written; created when missing.
        route_file: A `.gpx` file holding a route, or a text file of `latitude,longitude` lines.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The path of the saved map, `out_dir / "planned.png"`.
    """
    read = planned_route if route_file.suffix.lower() == ".gpx" else points_file
    track = read(route_file)
    log.info("read %d points from %s", len(track.lat), route_file)
    cache = Cache(cache_dir)
    style = style or Style.default()
    basemap = fetch(track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, None, style)
    route_map = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "planned.png"
    route_map.save(path)
    log.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint the map of a planned route.")
    parser.add_argument("route_file", type=Path, help="a GPX route, or a file of lat,lng lines")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where planned.png is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as an email"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        route_file=args.route_file,
        cache_dir=args.cache_dir,
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
    )
