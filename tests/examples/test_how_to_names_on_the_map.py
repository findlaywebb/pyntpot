"""The names how-to figures letter one map several ways, offline, with the values their guides quote."""

import re

import numpy as np
import pytest
from golden.make_docs_images import fixture_options
from PIL import Image

from pyntpot.maps import Cache, Track, candidate_export

from support import REPO_ROOT
from support.examples import load_example, run_example
from support.paths import AMBLESIDE_KEY, FIXTURES

STEM = "how_to_names_on_the_map"


def test_an_unknown_figure_is_refused(tmp_path) -> None:
    """A figure the script does not have is a ValueError before any provider is read."""
    options = fixture_options("ambleside", tmp_path / "cache")
    with pytest.raises(ValueError, match="no such figure"):
        run_example(STEM, tmp_path / "out", figure="nonesuch", **options)


def test_the_annotations_are_the_guides_own() -> None:
    """The stretches, places, notes and summits lettered are the ones each guide's own script letters."""
    figures = load_example(STEM, "example_names")
    guides = {
        stem: load_example(stem, f"example_{stem}")
        for stem in (
            "how_to_mark_a_stretch",
            "how_to_places_and_roads",
            "how_to_journal_notes",
            "how_to_choose_names",
        )
    }
    assert figures["STRETCHES"] == guides["how_to_mark_a_stretch"]["STRETCHES"]
    assert figures["PLACES"] == guides["how_to_places_and_roads"]["ANNOTATIONS"]
    assert figures["NOTES"] == guides["how_to_journal_notes"]["NOTES"]

    chooser = guides["how_to_choose_names"]
    ambleside = FIXTURES / "ambleside"
    route = Track.from_gpx(ambleside / "track.gpx")
    export = candidate_export(route, Cache(ambleside), AMBLESIDE_KEY)
    chosen = chooser["nearest"](export, chooser["CLASS"], chooser["WITHIN_M"])
    assert figures["_summits"](export["candidates"]).landmarks == chosen


def test_the_dearer_break_is_the_guides_own_price() -> None:
    """The `wrap` figure charges what the guide's YAML and Python snippets both set."""
    page = (REPO_ROOT / "docs" / "how-to" / "move-a-name.md").read_text()
    quoted = [float(price) for price in re.findall(r"wrap_cost(?:: |=)([\d.]+)", page)]
    assert quoted == [load_example(STEM, "example_names")["WRAP_COST"]] * 2


@pytest.mark.golden
def test_only_the_marked_stretch_changes_with_the_intent(tmp_path) -> None:
    """The four intents are one RGB PNG of one map, a small part of which changes colour."""
    options = fixture_options("ambleside", tmp_path / "cache")
    path = run_example(STEM, tmp_path / "out", figure="intents", **options)

    assert list(path.parent.iterdir()) == [path]
    with Image.open(path) as image:
        assert image.mode == "RGB"
        pixels = np.asarray(image, np.int16)
    # The cells are 342 pixels wide from x = 12 and x = 366, and the first row starts at y = 40.
    note, good = pixels[40:250, 12:354], pixels[40:250, 366:708]
    changed = (np.abs(note - good).max(axis=2) > 15).mean()
    assert 0.002 < changed < 0.1
