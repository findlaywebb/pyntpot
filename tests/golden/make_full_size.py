"""Paint the gallery's pictures at full size, for the close views and the stages of the site.

Run from the repository root as
`PYTHONPATH=tests uv run python tests/golden/make_full_size.py --into .gallery-painted [SCRIPT ...]`.
Each SCRIPT is a picture's `script`; with none, every picture is looked at. Only what is missing or stale
is painted (`support.full_size`), `--at-once` of them at a time, each in a process of its own.

`--tell FILE` adds `painted=true` to FILE when the first picture is done, which CI gives as its step's
outputs, so that a job that is cancelled still saves what it has painted. A picture that fails is named
in an `::error::` line, stops no other, and makes the exit code 1.

It writes nothing outside DIR and FILE: no picture, thumbnail, block means or page.
"""

import argparse
import logging
from pathlib import Path

from support.full_size import paint_missing
from support.pictures import families


def main(argv: list[str] | None = None) -> int:
    """Paint what is missing; return 1 when a picture failed."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="Paint the gallery's pictures at full size.")
    parser.add_argument("scripts", nargs="*", metavar="SCRIPT", help="a picture's script, no .py")
    parser.add_argument(
        "--into", type=Path, required=True, metavar="DIR", help="the painted folder"
    )
    parser.add_argument("--at-once", type=int, default=1, metavar="N", help="paint N at a time")
    parser.add_argument("--tell", type=Path, metavar="FILE", help="say when one is painted")
    args = parser.parse_args(argv)
    held = families()
    known = {picture.script for family in held for picture in family.pictures}
    if unknown := [script for script in args.scripts if script not in known]:
        parser.error(f"in no family's file: {unknown}")
    if args.at_once < 1:
        parser.error("--at-once is at least 1")
    failed = paint_missing(held, args.into, args.scripts, at_once=args.at_once, tell=args.tell)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
