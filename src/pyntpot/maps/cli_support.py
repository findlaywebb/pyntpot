"""What the `pyntpot` commands share: a failure in one line, option values and saving a picture.

Key names: `CommandError`, a failure the user can put right, with its exit status;
`reported`, which runs a command's work and logs such a failure; `pixels` and `seed`, the
`argparse` types of a size and of a seed; `add_output`, the `-o` option; and `save_picture`,
which writes a painted array and turns a refusal into a `CommandError`.

It parses no command line, runs no command and paints nothing.

Invariants: a `CommandError` is one logged line, `pyntpot <command>: error: <message>`; any
other exception passes through `reported` with its traceback, because it is a defect.
"""

import argparse
import logging
from collections.abc import Callable
from pathlib import Path

import numpy as np

from pyntpot.ink.io import save_image

log = logging.getLogger(__name__)


class CommandError(Exception):
    """A failure the user can put right: one message and the status the command exits with.

    Attributes:
        status: The exit status, 1 for a file or a fetch, 2 for a refused option value.
        message: What went wrong, as the command logs it.
    """

    def __init__(self, status: int, message: str) -> None:
        """Hold the status and the message."""
        super().__init__(message)
        self.status = status
        self.message = message


def reported(command: str, work: Callable[[], None]) -> int:
    """Run a command's work and return its exit status, logging a `CommandError` as one line.

    Args:
        command: The command's name, such as `map` or `sheet pigments`.
        work: What the command does.

    Returns:
        0 when the work was done, else the failure's own status.
    """
    failure = _failure(work)
    if failure is None:
        return 0
    log.error("pyntpot %s: error: %s", command, failure.message)
    return failure.status


def _failure(work: Callable[[], None]) -> CommandError | None:
    """Run the work; return the failure the user can put right, or `None`."""
    try:
        work()
    except CommandError as exc:
        return exc
    return None


def pixels(text: str) -> int:
    """Read an option's whole number of pixels, at least 1."""
    try:
        size = int(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number of pixels") from exc
    if size < 1:
        raise argparse.ArgumentTypeError(f"{size} is not at least 1 pixel")
    return size


def seed(text: str) -> int:
    """Read a seed: a whole number, 0 or more."""
    if not text.isdecimal():
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number, 0 or more")
    return int(text)


def add_output(command: argparse.ArgumentParser) -> None:
    """Give a command that paints a picture its required `-o`."""
    command.add_argument("-o", "--output", type=Path, required=True, help="the image to write")


def save_picture(image: np.ndarray, path: Path, *, dither: int = 0) -> None:
    """Write a painted array to the file `-o` names, in the format its suffix names.

    Args:
        image: The painted array.
        path: Where to write it; missing parent directories are created.
        dither: The dither's seed.

    Raises:
        CommandError: With status 2 when no image format has the suffix, 1 when the file
            cannot be written.
    """
    try:
        save_image(image, path, seed=dither)
    except ValueError as exc:
        raise CommandError(2, f"{path} does not end in an image format's suffix") from exc
    except OSError as exc:
        raise CommandError(1, f"{path}: {exc.strerror or exc}") from exc
    log.info("wrote %s", path)
