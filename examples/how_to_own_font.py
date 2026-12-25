"""Use another font for the lettering: the first map's script with `face.label_face` set to a `.ttf`.

`FaceStyle.label_face` is the path of the font file the hand opens, and an empty one opens the
Patrick Hand face the package carries. `with_face` returns a style whose lettering is written
from the font you name. The path is read as it is given, from the directory you run in, and a
path that cannot be opened is logged by `letter` and the map is written with no lettering.

Run it with a track, a cache directory, an output directory, a contact and a font::

    uv run python examples/how_to_own_font.py route.gpx cache/ out/ you@example.org face.ttf

It writes `out/own_face.png`. It does not change how a glyph is traced into a pen path
(`face.label_trace`), and it does not check that the font has the glyphs your names need.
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


def with_face(style: Style, face: Path) -> Style:
    """Return the style with its lettering written from the font file at `face`."""
    return style.model_copy(update={"face": replace(style.face, label_face=str(face))})


def main(
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: Features,
    elevation: Elevation,
    style: Style,
) -> Path:
    """Paint a track's map in `style`, whose `face` names the font to letter in, and save it.

    Args:
        out_dir: Where `own_face.png` is written; created when missing.
        track: The GPX file of the track.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look, with the font set by `with_face`.

    Returns:
        The path of the saved map, `out_dir / "own_face.png"`.
    """
    route = Track.from_gpx(track)
    cache = Cache(cache_dir)
    basemap = fetch(route, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, None, style)
    log.info("lettered %d names in %s", len(lettering.labels), Path(style.face.label_face).name)
    card = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "own_face.png"
    card.save(path)
    log.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Paint a route map lettered in a font of your own."
    )
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where own_face.png is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as an email"
    )
    parser.add_argument("face", type=Path, help="the .ttf file to letter in")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        track=args.track,
        cache_dir=args.cache_dir,
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
        style=with_face(Style.default(), args.face),
    )
