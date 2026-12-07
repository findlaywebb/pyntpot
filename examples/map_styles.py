"""One route map in four themes: the map is not limited to the default look.

`Style.default()` paints the shipped look, but a style is only data. A theme is a YAML
file naming only what it changes, and `Style.named` loads a packaged theme by its name.
This script paints the same route, over the same cached payloads, in one of the four
packaged themes, besides `default`, that `Style.themes()` lists: `pen-and-ink` (no colour washes, ink on paper), `sepia` (faded warm
browns on yellowed paper), `bold` (saturated pigments and a strong route ink) and
`winter` (cool greys and blues on pale paper). Each is an override file of the default theme
changing a few groups: the paper's colour, the pigments, the inks of the lettering and
the route, and whether the cover and relief are painted at all.

`figure` names the theme, and `size` is the card's display width in pixels, the theme's
own unless you say otherwise. The track, the cache and the providers are the ones
`route_map.py` takes, and the paint is the same four stages; only the style differs.
The cache keeps one set of painted plates per track, stamped with the style's hash, so
a run with a different theme repaints the plates and leaves the fetched payloads alone.

Run it with a theme name, a track, a cache directory, an output directory and a contact::

    uv run python examples/map_styles.py winter route.gpx cache/ out/ you@example.org

The card is saved as `map-<theme>.png`, so the four can share one output directory. It does not change what is drawn, only how: the roads,
the rivers and the names are the default theme's choices in every theme.
"""

import argparse
import logging
from dataclasses import replace
from pathlib import Path

from pyntpot.maps import (
    Cache,
    OpenTopoData,
    OverpassFeatures,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
)

logger = logging.getLogger(__name__)

#: The packaged themes this script paints, by name.
FIGURES: tuple[str, ...] = ("pen-and-ink", "sepia", "bold", "winter")


def main(  # noqa: PLR0913 (the script contract fixes these keywords)
    out_dir: Path,
    *,
    figure: str,
    track: Path,
    cache_dir: Path,
    features: OverpassFeatures,
    elevation: OpenTopoData,
    size: int | None = None,
) -> Path:
    """Paint the route map in one packaged theme and save the card.

    Args:
        out_dir: Where `map-<figure>.png` is written; created when missing.
        figure: The packaged theme's name, one of `FIGURES`.
        track: The GPX file of the route.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        size: The card's display width in pixels; the theme's own when absent.

    Returns:
        The path of the saved card, `out_dir / "map-<figure>.png"`.

    Raises:
        ValueError: When `figure` is not one of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"figure must be one of {FIGURES}, not {figure!r}")
    style = Style.named(figure)
    if size is not None:
        style = style.model_copy(update={"card": replace(style.card, display_px=size)})
    route = Track.from_gpx(track)
    cache = Cache(cache_dir)
    basemap = fetch(route, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, None, style)
    card = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"map-{figure}.png"
    card.save(path)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map in a packaged theme.")
    parser.add_argument("figure", choices=FIGURES, help="the packaged theme")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where map-<theme>.png is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as an email"
    )
    parser.add_argument("--size", type=int, default=None, help="the card's display width in pixels")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        figure=args.figure,
        track=args.track,
        cache_dir=args.cache_dir,
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
        size=args.size,
    )
