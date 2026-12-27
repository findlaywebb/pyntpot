"""The `pyntpot letter` command: a word written in the hand on a piece of paper.

Key names: `add_letter_arguments`, which gives the `letter` parser its arguments;
`run_letter`, which runs it.

It calls `pyntpot.letters.paint_word` and saves the picture. It does not letter over a
picture of the caller's, wrap a text or set one along a line.

Invariants: `run_letter` returns 0 when the picture was written; 1 when the font cannot be
read or the picture cannot be written; 2 when an option's value or the text is refused.
"""

import argparse
from pathlib import Path

from fontTools.ttLib import TTLibError

from pyntpot.letters.style import FaceStyle
from pyntpot.letters.word import WORD_PX, paint_word
from pyntpot.maps.cli_support import CommandError, add_output, reported, save_picture, seed

#: The help text of the `letter` command.
LETTER_HELP = "write a word in the hand on paper"


def add_letter_arguments(letter: argparse.ArgumentParser) -> None:
    """Give the `letter` parser its text, its output and its options."""
    letter.add_argument("text", help="the word or the line to write; quote one with spaces")
    add_output(letter)
    letter.add_argument(
        "--type-size",
        type=float,
        default=WORD_PX,
        metavar="PX",
        help=f"the size of the letters in pixels (default: {WORD_PX:g}); the paper fits the word",
    )
    letter.add_argument(
        "--ink", metavar="COLOUR", help="the ink's colour as #rrggbb (default: the nib's dark ink)"
    )
    letter.add_argument(
        "--font",
        type=Path,
        metavar="FACE",
        help="the face to write in: the path of a .ttf, or the name of one pyntpot ships, "
        "such as copperplate (default: print-hand)",
    )
    letter.add_argument(
        "--seed",
        type=seed,
        default=0,
        metavar="N",
        help="another number is another writing of the same word (default: 0)",
    )
    letter.set_defaults(run=run_letter)


def run_letter(args: argparse.Namespace) -> int:
    """Write the text to `args.output` and return the exit status."""
    return reported("letter", lambda: _letter(args))


def _letter(args: argparse.Namespace) -> None:
    """Paint the word and save it."""
    face = None if args.font is None else FaceStyle(label_face=str(args.font))
    try:
        image = paint_word(args.text, size=args.type_size, ink=args.ink, face=face, seed=args.seed)
    except OSError as exc:
        raise CommandError(1, f"{args.font}: {exc.strerror or exc}") from exc
    except TTLibError as exc:
        raise CommandError(1, f"{args.font} is not a font: {exc}") from exc
    except ValueError as exc:
        raise CommandError(2, str(exc)) from exc
    save_picture(image, args.output, dither=args.seed)
