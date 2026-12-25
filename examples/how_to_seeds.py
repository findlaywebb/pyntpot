"""Get another variation through the seeds: the same map painted again with new seeds.

Every random choice in a map comes from a seed in the style, so one style paints one map every
time. `with_seeds` changes the two that matter most: `paper.sheet_seed`, which draws the paper's
grain and with it how every wash settles on it, and `hand.label_seed`, which draws how each name
is written. Nothing else changes: the route, the names and where they sit are the same. `main`
paints the Ambleside loop of `tests/fixtures/ambleside` once for each seed in `SEEDS`.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_seeds.py route.gpx cache/ out/ you@example.org

It writes `out/seed-<n>.png` for each seed. The plates in the cache are painted for one style, so
each new seed paints them again over the last, and nothing is fetched again. A seed does not
change what is lettered or where: the placement does not read it.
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
    compose,
    fetch,
    letter,
    paint,
)

log = logging.getLogger(__name__)

#: The seeds painted. The default style paints the paper with 11 and the lettering with 17.
SEEDS: tuple[int, ...] = (1, 2, 3)


def with_seeds(style: Style, seed: int) -> Style:
    """Return the style with the paper's noise and the hand's writing drawn from `seed`."""
    return style.model_copy(
        update={
            "paper": replace(style.paper, sheet_seed=seed),
            "hand": replace(style.hand, label_seed=seed),
        }
    )


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: Features,
    elevation: Elevation,
    style: Style | None = None,
) -> list[Path]:
    """Paint a track's map once for each seed of `SEEDS`, and save them.

    Args:
        out_dir: Where `seed-<n>.png` is written; created when missing.
        track: The GPX file of the track.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The paths of the saved maps, one for each seed.
    """
    route = Track.from_gpx(track)
    cache = Cache(cache_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for seed in SEEDS:
        seeded = with_seeds(style or Style.default(), seed)
        basemap = fetch(route, cache, features, elevation, seeded)
        plates = paint(basemap, seeded, cache.plates_dir(basemap.key))
        card = compose(plates, letter(plates, basemap, None, seeded), basemap, seeded)
        path = out_dir / f"seed-{seed}.png"
        card.save(path)
        written.append(path)
        log.info("wrote %s", path)
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map with several seeds.")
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
