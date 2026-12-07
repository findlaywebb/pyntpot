"""The `pyntpot theme` commands: list the packaged themes, check a theme, start a theme file.

Key names: `add_theme_commands`, which gives the `theme` parser its three commands;
`run_theme_list`, `run_theme_check` and `run_theme_new`, which run them; `themed`, the
style a theme names with its problems logged, which `pyntpot map --style` shares; and
`OUTPUT`, the logger a command's text result is written through.

`pyntpot theme list` writes `Style.themes()`, one name a line, to standard output.
`pyntpot theme check THEME` loads a packaged theme's name or a `.yaml` theme file with
`Style.from_theme` and logs each problem. `pyntpot theme new FILE [--extends THEME]`
writes a theme file holding the schema directive and an `extends` line, so the new theme
is the theme it extends until its author adds a key.

It does not paint, fetch or copy a theme's values: a new theme file overrides nothing, and
`theme new` never overwrites a file.

Invariants: each command returns 0 on success and 2 when the theme has a problem;
`theme new` returns 1 when the file exists and writes nothing unless the theme it extends
loads. A relative `.yaml` path given to `--extends` is written relative to the new file's
directory, because that is where a theme's `extends` is read from.
"""

import argparse
import json
import logging
from pathlib import Path

from pyntpot.maps.style import Style
from pyntpot.maps.theme_errors import ThemeError

log = logging.getLogger(__name__)

#: The logger a command's text result is written through; `pyntpot.maps.cli.main` sends it
#: to standard output.
OUTPUT = logging.getLogger("pyntpot.maps.cli.output")

#: The help text of the `theme` command.
THEME_HELP = "list, check or start a theme"

#: The first line of a new theme file: the directive an editor reads the theme schema from.
SCHEMA_DIRECTIVE = (
    "# yaml-language-server: "
    "$schema=https://findlaywebb.github.io/pyntpot/reference/theme.schema.json"
)


def add_theme_commands(theme: argparse.ArgumentParser) -> None:
    """Give the `theme` parser its `list`, `check` and `new` commands."""
    commands = theme.add_subparsers(dest="theme_command", required=True)
    listing = commands.add_parser("list", help="list the packaged themes, one name a line")
    listing.set_defaults(run=run_theme_list)
    check = commands.add_parser("check", help="check that a theme loads, without painting")
    check.add_argument("theme", help="a theme name or a .yaml theme file to check")
    check.set_defaults(run=run_theme_check)
    new = commands.add_parser("new", help="start a theme file that extends another theme")
    new.add_argument("file", type=Path, help="the .yaml theme file to write; never overwritten")
    new.add_argument(
        "--extends",
        default="default",
        metavar="THEME",
        help="the theme name or .yaml theme file the new theme extends (default: default)",
    )
    new.set_defaults(run=run_theme_new)


def themed(theme: str | None, command: str) -> Style | None:
    """The style a theme names, or `None` after logging each of its problems.

    Args:
        theme: A packaged theme's name or a `.yaml` theme file; `None` for the default look.
        command: The command the problems are logged for, such as `map` or `theme check`.

    Returns:
        The style, `Style()` when `theme` is `None`, or `None` when the theme has a problem.
    """
    try:
        return Style() if theme is None else Style.from_theme(theme)
    except ThemeError as exc:
        problems = exc.problems
    for problem in problems:
        log.error("pyntpot %s: %s", command, problem)
    return None


def run_theme_list(args: argparse.Namespace) -> int:
    """Write the packaged themes' names to standard output, one a line, and return 0."""
    for name in Style.themes():
        OUTPUT.info("%s", name)
    return 0


def run_theme_check(args: argparse.Namespace) -> int:
    """Load the theme `args.theme` names; return 0, or 2 after logging its problems."""
    if themed(args.theme, "theme check") is None:
        return 2
    log.info("%s loads", args.theme)
    return 0


def run_theme_new(args: argparse.Namespace) -> int:
    """Write a theme file that extends `args.extends` and overrides nothing.

    Args:
        args: The parsed arguments: `file`, the `.yaml` file to write, and `extends`, a
            packaged theme's name or a `.yaml` theme file.

    Returns:
        0 when the file was written; 2 when the file's name does not end `.yaml` or the
        theme to extend has a problem; 1 when the file exists or cannot be written.
    """
    file = Path(args.file)
    if file.suffix != ".yaml":
        log.error("pyntpot theme new: error: %s does not end in .yaml", file)
        return 2
    if themed(args.extends, "theme new") is None:
        return 2
    text = f"{SCHEMA_DIRECTIVE}\nextends: {_target(args.extends, file)}\n"
    refusal = _refusal(file, text)
    if refusal is not None:
        log.error("pyntpot theme new: error: %s", refusal)
        return 1
    log.info("wrote %s", file)
    return 0


def _refusal(file: Path, text: str) -> str | None:
    """Write `text` to a file that does not exist yet; return why not when it cannot be."""
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("x", encoding="utf-8") as handle:
            handle.write(text)
    except FileExistsError:
        return f"{file} exists; it is not overwritten"
    except OSError as exc:
        return f"{file}: {exc.strerror}"
    return None


def _target(extends: str, file: Path) -> str:
    """How `file` writes the theme it extends: a name as given, a path from its own directory."""
    if not extends.endswith(".yaml"):
        return extends
    base = Path(extends).resolve()
    try:
        path = base.relative_to(file.resolve().parent, walk_up=True)
    except ValueError:
        path = base
    return json.dumps(path.as_posix(), ensure_ascii=False)
