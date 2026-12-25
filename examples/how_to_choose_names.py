"""Choose the map's names from the candidate export, then letter the ones you chose.

`candidate_export` lists what a track passes, read from the payloads `fetch` cached: the
settlements, the climbs and every landmark candidate beside the track, each with its
class, its distance from the route and its point. `nearest` is one way to choose from
them: the candidates of one class within a distance, nearest first. Each choice becomes a
`Landmark` with the candidate's own point, and `Annotations.landmarks` carries them to
`letter`.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_choose_names.py route.gpx cache/ out/ you@example.org

It logs every candidate, then writes `out/chosen.png` with the nearest summits lettered.
It does not rank the candidates for you, and the theme's `label_max` still caps how many
names the map letters.
"""

import argparse
import logging
from pathlib import Path
from typing import Any

from pyntpot.maps import (
    Annotations,
    Cache,
    Elevation,
    Features,
    Landmark,
    OpenTopoData,
    OverpassFeatures,
    Style,
    Track,
    candidate_export,
    compose,
    fetch,
    letter,
    paint,
)

log = logging.getLogger(__name__)

#: The class of candidate to letter, and how far from the route one may lie, in metres.
CLASS, WITHIN_M = "summit", 600.0


def nearest(export: dict[str, Any], wanted: str, within_m: float) -> tuple[Landmark, ...]:
    """Choose the export's candidates of one class within a distance of the route, nearest first."""
    chosen = [
        candidate
        for candidate in export["candidates"]
        if candidate["class"] == wanted and candidate["distance_m"] <= within_m
    ]
    chosen.sort(key=lambda candidate: candidate["distance_m"])
    return tuple(
        Landmark(name=candidate["name"], lat=candidate["lat"], lng=candidate["lng"])
        for candidate in chosen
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
    """Paint a track's map lettered with the summits chosen from its candidate export.

    Args:
        out_dir: Where `chosen.png` is written; created when missing.
        track: The GPX file of the track.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The path of the saved map, `out_dir / "chosen.png"`.
    """
    gps_track = Track.from_gpx(track)
    cache = Cache(cache_dir)
    style = style or Style.default()
    basemap = fetch(gps_track, cache, features, elevation, style)
    export = candidate_export(gps_track, cache, basemap.key)
    for candidate in export["candidates"]:
        log.info(
            "%s (%s), %d m from the route",
            candidate["name"],
            candidate["class"],
            candidate["distance_m"],
        )
    annotations = Annotations(landmarks=nearest(export, CLASS, WITHIN_M))
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, annotations, style)
    route_map = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "chosen.png"
    route_map.save(path)
    log.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map lettered with chosen names.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where chosen.png is written")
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
