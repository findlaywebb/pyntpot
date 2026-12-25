"""The `pyntpot placement` command: comparing where two maps put their names.

Key names: `add_placement_commands`, which gives the `placement` parser its command;
`run_placement_compare`, which runs it; `report_path` and `write_report`, the files
`pyntpot map --placement-report` writes beside a map, which the compare reads.

`pyntpot placement compare BEFORE.png AFTER.png -o SHEET.png` reads two maps of one track,
each with the placement report `--placement-report` wrote beside it, writes each name that
moved and the card's metrics before and after to standard output, and saves a sheet of crops
of the moved names, the earlier map on the left.

It fetches, paints and letters nothing, and does not judge which map is better.

Invariants: `run_placement_compare` returns 0 when the maps were compared, moved names or
none, and 1 when a file cannot be read, is not a report or the two are not one card; when no
name moved it writes no sheet.
"""

import argparse
import dataclasses
import logging
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from pyntpot.maps.cli_theme import OUTPUT
from pyntpot.maps.lettering.explain import draw_placement
from pyntpot.maps.lettering.placement_compare import compare_placements, draw_comparison
from pyntpot.maps.lettering.placement_report import PlacementMetrics, PlacementReport

log = logging.getLogger(__name__)

#: The help text of the `placement` command.
PLACEMENT_HELP = "compare where two maps put their names"


def add_placement_commands(placement: argparse.ArgumentParser) -> None:
    """Give the `placement` parser its `compare` command."""
    commands = placement.add_subparsers(dest="placement_command", required=True)
    compare = commands.add_parser("compare", help="show the names that moved between two maps")
    compare.add_argument("before", type=Path, help="the earlier map PNG, its report beside it")
    compare.add_argument("after", type=Path, help="the later map PNG, its report beside it")
    compare.add_argument(
        "-o", "--output", type=Path, required=True, help="the PNG of side by side crops to write"
    )
    compare.set_defaults(run=run_placement_compare)


def report_path(image: Path) -> Path:
    """Where a map's placement report sits: beside it, `map.png`'s as `map.placement.json`."""
    return image.with_suffix(".placement.json")


def write_report(image: Path, card: Image.Image, report: PlacementReport) -> None:
    """Write a map's placement report beside it, and the report drawn over the map.

    Args:
        image: The map's path; the two files take its name, ending `.placement.json` and
            `.placement.png`.
        card: The composed map.
        report: Its placement report.
    """
    report_path(image).write_text(report.to_json(), encoding="utf-8")
    overlay = image.with_suffix(".placement.png")
    draw_placement(card, report).save(overlay)
    log.info("wrote %s and %s", report_path(image), overlay)


def run_placement_compare(args: argparse.Namespace) -> int:
    """Compare the two maps `args` names.

    Args:
        args: The parsed arguments: `before`, `after` and `output`.

    Returns:
        0 when they were compared; 1 when a file cannot be read or the maps cannot be compared.
    """
    try:
        _compare(args.before, args.after, args.output)
    except OSError as exc:
        unread = isinstance(exc, UnidentifiedImageError)
        message = str(exc) if unread else f"{exc.filename}: {exc.strerror}"
        log.error("pyntpot placement compare: error: %s", message)  # noqa: TRY400
        return 1
    except ValueError as exc:
        log.error("pyntpot placement compare: error: %s", exc)  # noqa: TRY400
        return 1
    return 0


def _compare(before: Path, after: Path, output: Path) -> None:
    """Write the moves and the metrics to standard output, and the sheet when a name moved."""
    reports = [_report(before), _report(after)]
    moves = compare_placements(*reports)
    for move in moves:
        OUTPUT.info("%s", move.words())
    if not moves:
        OUTPUT.info("no name moved")
    for line in _metric_lines(*(report.metrics for report in reports)):
        OUTPUT.info("%s", line)
    if not moves:
        return
    with Image.open(before) as was, Image.open(after) as now:
        sheet = draw_comparison(was, now, moves, reports[0].width)
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    log.info("wrote %s", output)


def _report(image: Path) -> PlacementReport:
    """Read the placement report beside a map.

    Raises:
        OSError: There is none, or it cannot be read.
        ValueError: The file is not a placement report.
    """
    path = report_path(image)
    text = path.read_text(encoding="utf-8")
    try:
        return PlacementReport.from_json(text)
    except ValueError as exc:
        raise ValueError(f"{path} is not a placement report") from exc


def _metric_lines(before: PlacementMetrics, after: PlacementMetrics) -> list[str]:
    """Each metric as one line, `name: before to after`."""
    was, now = dataclasses.asdict(before), dataclasses.asdict(after)
    return [f"{name}: {was[name]:.4g} to {now[name]:.4g}" for name in was]
