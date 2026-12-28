"""What a picture was painted with is followed from its script's `main`, and is only what the script reaches."""

import importlib
from pathlib import Path

import pytest

from support.painted_with import MARKS, painted_with, reference_address
from support.pictures import families
from support.site_pages import DOCS

_KIT = '''
"""A kit."""

from pyntpot.ink import hatch, stipple, wash

SHADE = lambda sheet: stipple(sheet)


class Leaf:
    def __init__(self, sheet):
        self.sheet = sheet

    def draw(self):
        self.vein()

    def vein(self):
        hatch(self.sheet)

    def never(self):
        wash(self.sheet)


def shaded(sheet):
    SHADE(sheet)


def unused(sheet):
    wash(sheet)
'''


def _found(folder: Path, script: str) -> tuple[str, ...]:
    """Return what a script beside the kit was painted with."""
    folder.joinpath("leaf_kit.py").write_text(_KIT, encoding="utf-8")
    folder.joinpath("leaf.py").write_text(script, encoding="utf-8")
    return painted_with("leaf", folder)


@pytest.mark.parametrize(
    ("script", "found"),
    [
        (
            "from pyntpot.ink import wash as lay\n\ndef main():\n    part()\n\ndef part():\n    lay(1)\n",
            ("ink.wash",),
        ),
        (
            "from pyntpot.ink import hatch, wash\n\ndef main():\n    wash(1)\n\ndef other():\n    hatch(1)\n",
            ("ink.wash",),
        ),
        (
            "from pyntpot import charts\n\ndef main():\n    charts.Bars(1)\n    charts.Scale(1)\n",
            ("charts.Bars",),
        ),
        ("from leaf_kit import shaded\n\ndef main():\n    shaded(1)\n", ("ink.stipple",)),
        ("from leaf_kit import Leaf\n\ndef main():\n    Leaf(1).draw()\n", ("ink.hatch",)),
        (
            "from pyntpot.ink import Paper, wash\n\nSKY = [wash]\n\ndef main():\n    Paper(1)\n    SKY[0](1)\n",
            ("ink.wash",),
        ),
        ("def main():\n    print_(1)\n", ()),
    ],
    ids=[
        "through-a-function-and-by-another-name",
        "not-what-is-only-imported",
        "through-the-module",
        "through-a-kit",
        "through-a-method-that-is-used",
        "through-a-constant-and-not-paper",
        "nothing",
    ],
)
def test_it_follows_a_script(tmp_path: Path, script: str, found: tuple[str, ...]) -> None:
    """What `main` reaches counts, by any way, and what it does not reach does not."""
    assert _found(tmp_path, script) == found


def test_every_mark_is_public_and_described() -> None:
    """Each name is its module's own to give, and the reference has a place for it."""
    for module, names in MARKS.items():
        held = importlib.import_module(f"pyntpot.{module}")
        source = (DOCS / "reference" / f"{module}.md").read_text(encoding="utf-8")
        assert names <= set(held.__all__)
        assert {name for name in names if f"::: pyntpot.{module}.{name}" not in source} == set()


def test_most_pictures_of_the_gallery_say_what_they_were_painted_with() -> None:
    """The scripts are written as they are read here: nine in ten reach a mark."""
    scripts = [picture.script for family in families() for picture in family.pictures]
    assert sum(bool(painted_with(script)) for script in scripts) >= 0.9 * len(scripts)


def test_the_address_is_the_references() -> None:
    """A name leads to its own place on its module's page."""
    assert reference_address("ink.wash") == "reference/ink/#pyntpot.ink.wash"
