"""Draw your own map from `vector_layers`: the basemap's layers as SVG paths, drawn by your own code.

`vector_layers` reads what a fetch left in the cache and returns `VectorLayers`: the woods,
lakes, rivers and roads of the track's box as SVG path data in card metres, x east and y north,
and, when the style asks for them, contour lines. Nothing is painted. `svg_map` lays those
paths and the track into one SVG in plain colours, flipping y so north is up, and `main`
writes it for the Ambleside loop of `tests/fixtures/ambleside`.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_vector_layers.py route.gpx cache/ out/ you@example.org

It writes `out/own_map.svg` and logs how many of each layer it drew. The layers carry
OpenStreetMap data: the SVG owes the same credit as a painted map
(`docs/how-to/credit-the-map-data.md`).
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
    VectorArea,
    VectorLayers,
    fetch,
    vector_layers,
)

log = logging.getLogger(__name__)

#: The colours of the areas, and of the lines, in the order they are laid.
AREAS: tuple[tuple[str, str], ...] = (("sea", "#a9cde4"), ("wood", "#bcd3a0"), ("lakes", "#a9cde4"))
RIVER_INK, ROAD_INK, CONTOUR_INK, ROUTE_INK = "#5b93c0", "#8a7f6c", "#c3a97f", "#b3245c"


def contour_style(style: Style, interval_m: float) -> Style:
    """Return the style with contour lines asked for, one every `interval_m` metres."""
    basemap = replace(style.basemap, hillshade_mode="contours", contour_interval=interval_m)
    return style.model_copy(update={"basemap": basemap})


def _area(name: str, area: VectorArea, fill: str) -> str:
    """One filled area as a path, or nothing when no part of it lies in the box."""
    if not area.path:
        return ""
    return f'<path id="{name}" d="{area.path}" fill="{fill}" fill-rule="evenodd"/>'


def svg_map(layers: VectorLayers, route: tuple[tuple[float, float], ...]) -> str:
    """Return an SVG of the layers and the route, 1000 units wide, with north at the top."""
    west, south, east, north = layers.clip
    unit = (east - west) / 1000
    parts = [_area(name, getattr(layers, name), fill) for name, fill in AREAS]
    for tag, lines, ink, width in (
        ("contour", layers.contours, CONTOUR_INK, 0.5),
        ("river", layers.rivers, RIVER_INK, 2.0),
        ("road", layers.roads, ROAD_INK, 2.0),
    ):
        parts += [
            f'<path class="{tag}" d="{line.path}" fill="none" stroke="{ink}" '
            f'stroke-width="{width * unit:.1f}"/>'
            for line in lines
        ]
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in route)
    parts.append(
        f'<polyline id="route" points="{points}" fill="none" stroke="{ROUTE_INK}" '
        f'stroke-width="{4 * unit:.1f}" stroke-linejoin="round"/>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{west:.1f} {-north:.1f} '
        f'{east - west:.1f} {north - south:.1f}" width="1000" height="{(north - south) / unit:.0f}">'
        f'<g transform="scale(1,-1)">{"".join(parts)}</g></svg>'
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
    """Draw a track's cached layers as an SVG map of your own, and save it.

    Args:
        out_dir: Where `own_map.svg` is written; created when missing.
        track: The GPX file of the track.
        cache_dir: The fetch cache: provider payloads.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The path of the saved map, `out_dir / "own_map.svg"`.

    Raises:
        LookupError: Neither payload is in the cache after the fetch.
    """
    route = Track.from_gpx(track)
    cache = Cache(cache_dir)
    style = contour_style(style or Style.default(), 50.0)
    basemap = fetch(route, cache, features, elevation, style)
    layers = vector_layers(route, cache, basemap.key, style)
    if layers is None:
        raise LookupError(f"nothing is cached under {basemap.key}")
    log.info(
        "%d roads, %d rivers, %d contours",
        len(layers.roads),
        len(layers.rivers),
        len(layers.contours),
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "own_map.svg"
    path.write_text(svg_map(layers, basemap.track))
    log.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Draw a route map of your own from vector layers.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where own_map.svg is written")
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
