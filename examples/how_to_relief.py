"""Add relief or turn it off: the shaded relief under the washes, and the relief the vector layers carry.

Two separate things are called relief. `cover.relief` and `cover.relief_strength` shade the
painted card: `STRENGTHS` paints the Ambleside card of `tests/fixtures/ambleside` with that
shading off, at the default's own strength and twice as dark. `basemap.hillshade_mode` and
`basemap.contour_interval` do not touch the painted card at all. They choose what the
`vector_layers` of the same track carry, for a caller that draws its own map, and `contours`
reads them to return the contour lines at one interval.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_relief.py route.gpx cache/ out/ you@example.org

It writes `out/relief-0.png`, `out/relief-1.png` and `out/relief-2.png`, and logs how many contour lines the
track's elevation grid gives at 100 m and at 25 m. It does not paint contours on the card:
no painted layer draws them.
"""

import argparse
import logging
from dataclasses import replace
from pathlib import Path

from pyntpot.maps import (
    Cache,
    Elevation,
    Features,
    OpenTopoData,
    OverpassFeatures,
    Style,
    Track,
    VectorLayers,
    compose,
    fetch,
    letter,
    paint,
    vector_layers,
)

log = logging.getLogger(__name__)

#: The relief strengths painted: none, the default's own, and twice it.
STRENGTHS: tuple[float, ...] = (0.0, 1.0, 2.0)


def with_relief(style: Style, strength: float) -> Style:
    """Return the style with the shaded relief under the washes at `strength`; 0 paints none."""
    return style.model_copy(update={"cover": replace(style.cover, relief_strength=strength)})


def contours(
    route: Track, cache: Cache, key: str, style: Style, interval_m: float
) -> VectorLayers | None:
    """Return the track's vector layers with contour lines drawn every `interval_m` metres."""
    basemap = replace(style.basemap, hillshade_mode="contours", contour_interval=interval_m)
    return vector_layers(route, cache, key, style.model_copy(update={"basemap": basemap}))


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: Features,
    elevation: Elevation,
    style: Style | None = None,
) -> list[Path]:
    """Paint a track's map once for each of `STRENGTHS`, and log its contour counts.

    Args:
        out_dir: Where `relief-<strength>.png` is written; created when missing.
        track: The GPX file of the track.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The paths of the saved maps, one for each strength.
    """
    route = Track.from_gpx(track)
    cache = Cache(cache_dir)
    base = style or Style.default()
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    key = cache.key(route, features, elevation)
    for strength in STRENGTHS:
        shaded = with_relief(base, strength)
        basemap = fetch(route, cache, features, elevation, shaded)
        plates = paint(basemap, shaded, cache.plates_dir(basemap.key))
        card = compose(plates, letter(plates, basemap, None, shaded), basemap, shaded)
        path = out_dir / f"relief-{strength:g}.png"
        card.save(path)
        written.append(path)
        log.info("wrote %s", path)
    for interval in (100.0, 25.0):
        layers = contours(route, cache, key, base, interval)
        log.info("%d contour lines every %g m", len(layers.contours) if layers else 0, interval)
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map with and without relief.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where the maps are written")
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
