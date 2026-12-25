"""Pin journal notes to the map: the first map's script with two notes passed to `letter`.

A `JournalNote` is one sentence of your own and the latitude and longitude of the point it
is about. `Annotations.notes` carries the notes to `letter`, which seats them before any
other name and joins each to its point by a leader line. `NOTES` holds two for the
Ambleside loop of `tests/fixtures/ambleside`, at Loughrigg Terrace and at Pelter Bridge.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/how_to_journal_notes.py route.gpx cache/ out/ you@example.org

It writes `out/notes.png`. A map carries at most `MAX_NOTES` notes, each of at most
`MAX_NOTE_CHARS` characters; `Annotations` and `JournalNote` refuse more. It does not
shorten or reword a note.
"""

import argparse
import logging
from pathlib import Path

from pyntpot.maps import (
    MAX_NOTE_CHARS,
    MAX_NOTES,
    Annotations,
    Cache,
    Elevation,
    Features,
    JournalNote,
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

#: The notes to pin, each a sentence and the point it is about.
NOTES: tuple[JournalNote, ...] = (
    JournalNote(text="Lunch on the terrace, Grasmere below", lat=54.442324, lng=-3.015681),
    JournalNote(text="Pelter Bridge: boots off, feet in", lat=54.445164, lng=-2.978826),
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
    """Paint a track's map with `NOTES` pinned to it, and save it.

    Args:
        out_dir: Where `notes.png` is written; created when missing.
        track: The GPX file of the track.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        style: The look; `Style.default()` when absent.

    Returns:
        The path of the saved map, `out_dir / "notes.png"`.
    """
    gps_track = Track.from_gpx(track)
    cache = Cache(cache_dir)
    style = style or Style.default()
    basemap = fetch(gps_track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    log.info("%d of %d notes, each up to %d characters", len(NOTES), MAX_NOTES, MAX_NOTE_CHARS)
    annotations = Annotations(notes=NOTES)
    lettering = letter(plates, basemap, annotations, style)
    for label in lettering.labels:
        if label.kind == "note":
            log.info("pinned %r", label.name)
    route_map = compose(plates, lettering, basemap, style)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "notes.png"
    route_map.save(path)
    log.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a route map with journal notes.")
    parser.add_argument("track", type=Path, help="the GPX file of the route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where notes.png is written")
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
