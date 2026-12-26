"""The `pyntpot map` command: a GPX track painted as a map PNG.

Key names: `add_map_arguments`, which gives the `map` parser its arguments; `run_map`,
which runs it.

`pyntpot map TRACK.gpx -o OUT.png --cache DIR --contact STR [--style THEME] [--size PX]
[--route-colour COLOUR] [--route-width PX] [--landmarks FILE] [--place NAME] [--road NAME]
[--margin-m M] [--offline] [--no-attribution] [--placement-report]` loads the theme, a
packaged theme's name or a `.yaml` theme file, with `Style.from_theme`, sets the display
width and the route ink the options give, reads the track, fills the cache directory for any
payload it lacks from Overpass and OpenTopoData (identified by `--contact`), paints the
plates into the cache's plates directory for the track's key, letters the map with the
landmarks file's landmarks and journal notes and the settlements and roads `--place` and
`--road` name, or with no annotations, and composes the PNG. With `--placement-report` it
also writes why each name went where it did, beside the PNG. A cache that already holds the
payloads sends no request, and with `--offline` a payload the cache lacks fails the run
before a request
is made.

A landmarks file is TOML holding `landmarks` and, optionally, `notes`: one place's table
of `examples/places.toml`, read into `Annotations`. The command does not take spans or
provider options, and it reads nothing from the environment.

Invariants: `run_map` returns 0 on success; 2 when the theme has a problem, after logging
each, or an option's value is refused, a road the map does not draw among them; 1 when the
track or the landmarks file cannot be read, a fetch fails or a journal note of the landmarks file has no seat on the card. Each
such failure is one logged line starting `pyntpot map: error: `. Only the errors of
reading the inputs, of the fetch and of lettering a named road or a journal note are
caught: an error raised while painting or composing, or in any other lettering, is not.
"""

import argparse
import logging
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import pydantic

from pyntpot.maps import pipeline
from pyntpot.maps.annotations import Annotations
from pyntpot.maps.basemap import Basemap
from pyntpot.maps.cache import LANDCOVER_MARGIN_M, MARGIN_M, Cache, FetchError, FetchMargins
from pyntpot.maps.cli_placement import write_report
from pyntpot.maps.cli_support import CommandError, pixels, reported
from pyntpot.maps.cli_theme import themed
from pyntpot.maps.lettering.explain import placement_report
from pyntpot.maps.lettering.picks_roads import RoadNotDrawnError
from pyntpot.maps.lettering.pipeline import Lettering, letter
from pyntpot.maps.plates import Plates
from pyntpot.maps.providers.opentopodata import OpenTopoData
from pyntpot.maps.providers.overpass import OverpassFeatures
from pyntpot.maps.style import Style
from pyntpot.maps.style_groups import CardStyle
from pyntpot.maps.track import Track

log = logging.getLogger(__name__)

#: The help text of the `map` command.
MAP_HELP = "paint a GPX track as a map PNG"

#: The keys a landmarks file may hold.
LANDMARKS_KEYS = ("landmarks", "notes")


def add_map_arguments(route: argparse.ArgumentParser) -> None:
    """Give the `map` parser its track, its required options and its optional ones."""
    route.add_argument("track", type=Path, help="the GPX file to map")
    route.add_argument("-o", "--output", type=Path, required=True, help="the PNG to write")
    route.add_argument("--cache", type=Path, required=True, help="the cache directory")
    route.add_argument(
        "--contact",
        required=True,
        help="how the data providers' operators can reach you, such as an email address",
    )
    route.add_argument(
        "--style",
        type=str,
        metavar="THEME",
        help="a theme name or a .yaml theme file; the default look when absent",
    )
    route.add_argument(
        "--size",
        type=pixels,
        metavar="PX",
        help=(
            "the card's display width in pixels (default: the theme's, "
            f"{CardStyle().display_px} unless it says otherwise)"
        ),
    )
    route.add_argument(
        "--route-colour",
        metavar="COLOUR",
        help="the route's colour as #rrggbb (default: the theme's)",
    )
    route.add_argument(
        "--route-width",
        type=float,
        metavar="PX",
        help="the route's width in display pixels (default: the theme's)",
    )
    route.add_argument(
        "--landmarks",
        type=Path,
        metavar="FILE",
        help="a TOML file of the landmarks and journal notes to letter",
    )
    route.add_argument(
        "--place",
        action="append",
        default=[],
        metavar="NAME",
        help="letter this settlement whatever its rank; give it once a settlement",
    )
    route.add_argument(
        "--road",
        action="append",
        default=[],
        metavar="NAME",
        help=(
            "letter this road, by number or name, in place of the roads the map picks; "
            "give it once a road"
        ),
    )
    route.add_argument(
        "--margin-m",
        type=float,
        default=MARGIN_M,
        help=(
            f"metres of ground fetched around the track's extent (default: {MARGIN_M:g}); "
            f"land cover is fetched at no less than {LANDCOVER_MARGIN_M:g}"
        ),
    )
    route.add_argument(
        "--offline",
        action="store_true",
        help="send no request: fail when the cache lacks a payload",
    )
    route.add_argument(
        "--no-attribution", action="store_true", help="leave the data attribution off the map"
    )
    route.add_argument(
        "--placement-report",
        action="store_true",
        help="also write why each name went where it did, as JSON and drawn over the map",
    )
    route.set_defaults(run=run_map)


def run_map(args: argparse.Namespace) -> int:
    """Paint the track `args` names and save the map.

    Args:
        args: The parsed arguments of `pyntpot map`.

    Returns:
        0 when the PNG was written; 2 when the theme has a problem or an option's value
        is refused; 1 when the track or the landmarks file cannot be read, a fetch fails
        or a journal note cannot be lettered.
    """
    style = themed(args.style, "map")
    if style is None:
        return 2
    return reported("map", lambda: _paint_map(style, args))


def _paint_map(themed_style: Style, args: argparse.Namespace) -> None:
    """Run the four stages over the track and save the PNG."""
    style = _with_options(themed_style, args)
    track = _track(args.track)
    in_file = None if args.landmarks is None else _annotations(args.landmarks)
    annotations = _with_names(in_file, args)
    basemap, cache = _fetched(track, style, args)
    plates = pipeline.paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = _lettered(plates, basemap, annotations, style, args.landmarks)
    image = pipeline.compose(plates, lettering, basemap, style, attribution=not args.no_attribution)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.output)
    log.info("wrote %s", args.output)
    if args.placement_report:
        write_report(args.output, image, placement_report(plates, basemap, annotations, style))


def _with_options(style: Style, args: argparse.Namespace) -> Style:
    """The style at the display width and in the route ink the options give."""
    if args.size is not None:
        style = style.with_fields(card={"display_px": args.size})
    try:
        return style.with_route_ink(colour=args.route_colour, width_px=args.route_width)
    except ValueError as exc:
        raise CommandError(2, str(exc)) from exc


def _track(path: Path) -> Track:
    """Read the GPX file, or say in one line why it is not a track."""
    try:
        return Track.from_gpx(path)
    except OSError as exc:
        raise CommandError(1, f"{path}: {exc.strerror}") from exc
    except ET.ParseError as exc:
        raise CommandError(1, f"{path} is not a GPX file: {exc}") from exc
    except KeyError as exc:
        raise CommandError(1, f"{path}: a trkpt has no {exc.args[0]}") from exc
    except ValueError as exc:
        raise CommandError(1, f"{path}: {exc}") from exc


def _annotations(path: Path) -> Annotations:
    """Read a landmarks file's landmarks and journal notes, or say why it cannot be read."""
    try:
        with path.open("rb") as handle:
            table = tomllib.load(handle)
    except OSError as exc:
        raise CommandError(1, f"{path}: {exc.strerror}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise CommandError(1, f"{path} is not TOML: {exc}") from exc
    for key in table:
        if key not in LANDMARKS_KEYS:
            raise CommandError(
                1, f"{path}: unknown key {key}; a landmarks file holds landmarks and notes"
            )
    try:
        return Annotations.model_validate(table)
    except pydantic.ValidationError as exc:
        raise CommandError(1, f"{path}: {_refusals(exc)}") from exc


def _refusals(exc: pydantic.ValidationError) -> str:
    """Each field `Annotations` refused as `key: message`, joined on one line.

    A landmark is a table or a bare name, so a refused table is also reported as not a
    name; that second report is left out, and the table's keys are given without the
    type's name.
    """
    refusals: list[str] = []
    for error in exc.errors():
        where = [str(part) for part in error["loc"]]
        if where[-1] == "str" and isinstance(error["input"], dict):
            continue
        key = ".".join(part for part in where if part != "Landmark")
        refusals.append(f"{key}: {error['msg']}")
    return "; ".join(refusals)


def _with_names(annotations: Annotations | None, args: argparse.Namespace) -> Annotations | None:
    """The annotations with the places and roads the options name; `None` when nothing is asked."""
    if not (args.place or args.road):
        return annotations
    named = {"places": tuple(args.place), "roads": tuple(args.road)}
    return (annotations or Annotations()).model_copy(update=named)


def _lettered(
    plates: Plates, basemap: Basemap, annotations: Annotations | None, style: Style, path: Path
) -> Lettering:
    """Letter the map; a road it does not draw and a note without a seat are the caller's to fix.

    A place that is not lettered is no error to `letter`, so it is logged here.
    """
    if annotations is None:
        return letter(plates, basemap, None, style)
    try:
        lettering = letter(plates, basemap, annotations, style)
    except RoadNotDrawnError as exc:
        raise CommandError(2, str(exc)) from exc
    except ValueError as exc:
        if not annotations.notes:
            raise
        raise CommandError(1, f"{path}: {exc}") from exc
    lettered = {label.name.casefold() for label in lettering.labels if label.kind == "settlement"}
    for place in annotations.places:
        if place.casefold() not in lettered:
            log.info("place %r is not lettered: no settlement of that name near the route", place)
    return lettering


def _fetched(track: Track, style: Style, args: argparse.Namespace) -> tuple[Basemap, Cache]:
    """Build the providers and the cache and fetch the basemap, with no request when offline."""
    contact = str(args.contact)
    try:
        margins = FetchMargins(args.margin_m, max(LANDCOVER_MARGIN_M, args.margin_m))
        if args.offline:
            features = OverpassFeatures(contact, budget=0)
            elevation = OpenTopoData(contact, budget=0)
        else:
            features = OverpassFeatures(contact)
            elevation = OpenTopoData(contact)
    except ValueError as exc:
        raise CommandError(2, str(exc)) from exc
    cache = Cache(args.cache, margins)
    try:
        return pipeline.fetch(track, cache, features, elevation, style), cache
    except FetchError as exc:
        raise CommandError(1, str(exc)) from exc
