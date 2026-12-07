"""Build a fixture's synthetic track from public OpenStreetMap ways chosen by id.

Run as `PYTHONPATH=tests uv run python tests/fixtures/make_track.py --contact CONTACT ...`, in one of two
modes. `--list-ways S,W,N,E` prints every `highway` way in a box (id, name, `highway`,
`sac_scale`), so a person can choose; the box is a command-line argument only and is
never written to a file the coordinate gate scans. `--ways ID,ID,...` fetches those ways,
joins them in the order given, resamples the line every `--step-m` metres (default 20)
and writes a GPX file with no times or elevations. An item is a way id, or
`ID:FROM:TO`, the part of that way between two of its node ids, walked from FROM to TO;
the same way may appear more than once. An item may also be `ref=REF` or
`ref=REF:FROM:TO`: every highway way carrying that `ref` inside `--box S,W,N,E` (given on
the command line only, like `--list-ways`' box), chained end to end into one line and cut
at the named nodes. Refs and ids interleave in one ordered list. A ref's chain fails,
naming way ids and never coordinates, on a gap over 5 m between consecutive ways, where
the ways fork (a roundabout, a dual or split carriageway) and on a closed way; the
stretch's ids are then listed explicitly.

`--ways` takes checks, and fails on any miss: `--start-node ID:M`, `--via-node ID:M`
(repeatable) and `--end-node ID:M` each require the track to pass within M metres of that
OpenStreetMap node, and `--length-km MIN MAX` bounds the length. Only distances and the
length are logged, never a coordinate.

Ways are fetched with a raw `httpx` POST to `MIRROR`, sending the shipped provider's
User-Agent with the contact, one request at a time, retrying a 504 up to three times.
The raw response is not kept; the way ids and their versions are logged for the fixture's
README. Ways are chained where an end of one lies within 5 m of the last end (a shared end node is 0 m), reversing
a way where needed; a bigger gap, or a way whose two ends both join, fails.

It fetches and joins nothing itself: `fixtures.track_ways` fetches the ways and
`fixtures.track_chain` joins, resamples and measures them. It does not read the
environment.
"""

import argparse
import json
import logging
from collections.abc import Sequence
from pathlib import Path

import httpx
from fixtures.track_chain import (
    STEP_M,
    Point,
    TrackError,
    assemble,
    chain,
    distance_to_line,
    length_km,
    parse_items,
    resample,
)
from fixtures.track_ways import fetch_ref_ways, fetch_ways, list_ways

log = logging.getLogger("make_track")


def write_gpx(path: Path, points: Sequence[Point], name: str) -> None:
    """Write the points as a GPX track with no times or elevations."""
    rows = "".join(f'      <trkpt lat="{lat:.6f}" lon="{lon:.6f}"/>\n' for lat, lon in points)
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gpx version="1.1" creator="pyntpot-fixture" xmlns="http://www.topografix.com/GPX/1/1">\n'
        f"  <trk>\n    <name>{name}</name>\n    <trkseg>\n{rows}    </trkseg>\n  </trk>\n</gpx>\n",
        encoding="utf-8",
    )


def _node_check(text: str) -> tuple[int, float]:
    """Parse `ID:M` into a node id and a distance in metres."""
    node, _, metres = text.partition(":")
    return int(node), float(metres)


def _parse(argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(description="Build a fixture track from OSM ways.")
    parser.add_argument("--contact", required=True, help="how the mirror's operator reaches you")
    parser.add_argument("--list-ways", metavar="S,W,N,E", help="list the highway ways in a box")
    parser.add_argument(
        "--ways", metavar="ID[:FROM:TO]|ref=REF[:FROM:TO],...", help="ways to join, in order"
    )
    parser.add_argument("--box", metavar="S,W,N,E", help="the box a ref= item searches")
    parser.add_argument("--step-m", type=float, default=STEP_M, help="metres between points")
    parser.add_argument("--out", type=Path, help="the GPX file to write")
    parser.add_argument("--name", default="Fixture track (synthetic)", help="the GPX track name")
    parser.add_argument("--start-node", metavar="ID:M")
    parser.add_argument("--via-node", metavar="ID:M", action="append", default=[])
    parser.add_argument("--end-node", metavar="ID:M")
    parser.add_argument("--length-km", nargs=2, type=float, metavar=("MIN", "MAX"))
    return parser.parse_args(argv)


def _checks(args: argparse.Namespace) -> list[tuple[str, int, float]]:
    """Return the node checks as (label, node id, metres)."""
    checks = []
    if args.start_node:
        checks.append(("start", *_node_check(args.start_node)))
    checks += [("via", *_node_check(text)) for text in args.via_node]
    if args.end_node:
        checks.append(("end", *_node_check(args.end_node)))
    return checks


def build(args: argparse.Namespace) -> int:
    """Fetch, join, check, resample and write; return 1 when a check misses."""
    items = parse_items(args.ways)
    way_ids = list(dict.fromkeys(k for k, _, _ in items if isinstance(k, int)))
    refs = list(dict.fromkeys(k for k, _, _ in items if isinstance(k, str)))
    if refs and not args.box:
        raise TrackError("a ref= item needs --box S,W,N,E")
    checks = _checks(args)
    found, nodes = fetch_ways(args.contact, way_ids, [node for _, node, _ in checks])
    by_ref = {ref: fetch_ref_ways(args.contact, ref, args.box) for ref in refs}
    for way in [*(found[i] for i in way_ids), *(w for ways in by_ref.values() for w in ways)]:
        tags = way.get("tags", {})
        log.info(
            "way %d version %d %s %s %s",
            way["id"],
            way["version"],
            tags.get("highway", "-"),
            tags.get("ref", "-"),
            tags.get("name", "-"),
        )
    for node_id in nodes:
        log.info("node %d found", node_id)
    points = resample(chain(assemble(items, found, by_ref)), args.step_m)
    failed = False
    for label, node_id, limit in checks:
        gap = distance_to_line(nodes[node_id], points)
        failed |= gap > limit
        log.info("%s node %d: %.0f m from the track (limit %.0f m)", label, node_id, gap, limit)
    length = length_km(points)
    log.info("length %.2f km, %d points", length, len(points))
    if args.length_km and not args.length_km[0] <= length <= args.length_km[1]:
        log.error("length outside %.1f to %.1f km", *args.length_km)
        failed = True
    if failed:
        return 1
    if args.out:
        write_gpx(args.out, points, args.name)
        log.info("wrote %s", args.out)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the chosen mode; return the exit status."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    args = _parse(argv)
    try:
        if args.list_ways:
            for line in list_ways(args.contact, args.list_ways):
                log.info("%s", line)
            return 0
        if args.ways:
            return build(args)
    except (TrackError, httpx.HTTPError, json.JSONDecodeError):
        log.exception("failed")
        return 1
    log.error("give --list-ways or --ways")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
