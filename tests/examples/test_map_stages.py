"""The map stages script takes one map apart, offline, and refuses a figure it does not have."""

import pytest
from golden.make_docs_images import fixture_options

from support.examples import run_example


def test_an_unknown_figure_is_refused(tmp_path) -> None:
    """A figure the script does not have is a ValueError before any provider is read."""
    options = fixture_options("ambleside", tmp_path / "cache")
    with pytest.raises(ValueError, match="no such figure"):
        run_example("map_stages", tmp_path / "out", figure="nonesuch", **options)
