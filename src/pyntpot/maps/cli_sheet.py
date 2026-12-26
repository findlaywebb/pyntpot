"""The `pyntpot sheet` commands: every pigment, or every brush, painted and named.

Key names: `add_sheet_commands`, which gives the `sheet` parser its two commands;
`run_sheet_pigments` and `run_sheet_brushes`, which run them.

Each calls one public function of `pyntpot.letters`, `paint_pigment_sheet` or
`paint_brush_sheet`, and saves the picture. There is no sheet of nibs: a nib is a few numbers
of a theme's `nib` group and not a catalogue to choose from.

Invariants: each command returns 0 when the picture was written, 1 when the file cannot be
written and 2 when its suffix is not an image format's.
"""

import argparse

from pyntpot.letters.reference_sheets import paint_brush_sheet, paint_pigment_sheet
from pyntpot.maps.cli_support import add_output, reported, save_picture

#: The help text of the `sheet` command.
SHEET_HELP = "paint every pigment or every brush, named, to choose from"


def add_sheet_commands(sheet: argparse.ArgumentParser) -> None:
    """Give the `sheet` parser its `pigments` and `brushes` commands."""
    commands = sheet.add_subparsers(dest="sheet_command", required=True)
    pigments = commands.add_parser(
        "pigments", help="each pigment as three washes, light to deep, with its transparency"
    )
    add_output(pigments)
    pigments.set_defaults(run=run_sheet_pigments)
    brushes = commands.add_parser("brushes", help="each brush id stroked once")
    add_output(brushes)
    brushes.set_defaults(run=run_sheet_brushes)


def run_sheet_pigments(args: argparse.Namespace) -> int:
    """Paint the pigment sheet to `args.output` and return the exit status."""
    return reported("sheet pigments", lambda: save_picture(paint_pigment_sheet(), args.output))


def run_sheet_brushes(args: argparse.Namespace) -> int:
    """Paint the brush sheet to `args.output` and return the exit status."""
    return reported("sheet brushes", lambda: save_picture(paint_brush_sheet(), args.output))
