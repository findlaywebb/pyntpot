"""The `pyntpot` command: maps, and the painting and lettering under them, from a shell.

Key names: `main`, the entry point `pyntpot` runs; `build_parser`, the argparse
parser it reads.

`pyntpot map TRACK.gpx -o OUT.png --cache DIR --contact STR` turns a GPX track into a
painted map PNG; its options and what it does are in `pyntpot.maps.cli_map`.
`pyntpot theme list`, `pyntpot theme check THEME` and `pyntpot theme new FILE` list the
packaged themes, check that a theme loads and start a theme file; they are in
`pyntpot.maps.cli_theme`. `pyntpot placement compare BEFORE.png AFTER.png -o SHEET.png` shows
the names that moved between two maps (`pyntpot.maps.cli_placement`). `pyntpot sheet
pigments` and `pyntpot sheet brushes` paint the reference sheets (`pyntpot.maps.cli_sheet`),
`pyntpot letter TEXT` writes a word on paper (`pyntpot.maps.cli_letter`) and `pyntpot drawing FILE.svg` paints a drawing
(`pyntpot.maps.cli_drawing`). Each command is a thin call into the public names of
`pyntpot.maps`, `pyntpot.letters` and `pyntpot.ink`: the command line adds no painting,
lettering or theme behaviour of its own. All of it lives in `maps`, the one layer that may
import the other two (ADR 0101).

It uses the standard library's `argparse` only, takes every path and the contact as
arguments, and reads nothing from the environment. Logging is configured inside
`main` and nowhere else. Progress and problems are logged to standard error. A command's
result that is text, the names `theme list` writes or the moves `placement compare` finds,
goes to standard output through the logger `OUTPUT`, which `main` gives a handler for the
length of one call. It does not letter over a picture, mark a stretch of a route or write
out a theme in full.

Invariants: `main` returns 0 on success, 1 when the run failed on a file or a fetch, and
2 when an argument or a theme is refused; a missing required argument exits with status
2, as `argparse` does. A failure the user can put right is one logged line, never a
traceback.
"""

import argparse
import logging
import sys
from collections.abc import Sequence

from pyntpot.maps.cli_drawing import DRAWING_HELP, add_drawing_arguments
from pyntpot.maps.cli_letter import LETTER_HELP, add_letter_arguments
from pyntpot.maps.cli_map import MAP_HELP, add_map_arguments
from pyntpot.maps.cli_placement import PLACEMENT_HELP, add_placement_commands
from pyntpot.maps.cli_sheet import SHEET_HELP, add_sheet_commands
from pyntpot.maps.cli_theme import OUTPUT, THEME_HELP, add_theme_commands

log = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Return the parser for the `pyntpot` command and every command under it."""
    parser = argparse.ArgumentParser(
        prog="pyntpot", description="Hand-drawn watercolour maps, words and drawings."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    add_map_arguments(commands.add_parser("map", help=MAP_HELP))
    add_theme_commands(commands.add_parser("theme", help=THEME_HELP))
    add_sheet_commands(commands.add_parser("sheet", help=SHEET_HELP))
    add_letter_arguments(commands.add_parser("letter", help=LETTER_HELP))
    add_drawing_arguments(commands.add_parser("drawing", help=DRAWING_HELP))
    add_placement_commands(commands.add_parser("placement", help=PLACEMENT_HELP))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the `pyntpot` command.

    Args:
        argv: The arguments after the program name; `sys.argv[1:]` when `None`.

    Returns:
        The exit status: 0 on success, 1 when a file or a fetch failed, 2 when a theme
        or an option's value is refused. Bad arguments exit with status 2 through
        `argparse`.
    """
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    output = logging.StreamHandler(sys.stdout)
    OUTPUT.setLevel(logging.INFO)
    OUTPUT.propagate = False
    OUTPUT.addHandler(output)
    try:
        return int(args.run(args))
    finally:
        OUTPUT.removeHandler(output)
