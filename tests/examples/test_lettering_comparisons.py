"""The how-to figures that need no map are painted at page width, and each script refuses a figure it lacks."""

import pytest
from PIL import Image

from support.examples import run_example


@pytest.mark.parametrize(
    "stem",
    ["lettering_comparisons", "how_to_wash_colour", "how_to_own_shapes", "period_lettering"],
    ids=["lettering", "wash-colour", "own-shapes", "period"],
)
def test_an_unknown_figure_is_refused(stem, tmp_path) -> None:
    """A figure the script does not have is a ValueError before anything is painted."""
    with pytest.raises(ValueError, match="no such figure"):
        run_example(stem, tmp_path / "out", figure="nonesuch")
    assert not (tmp_path / "out").exists() or not list((tmp_path / "out").iterdir())


@pytest.mark.parametrize(
    ("stem", "figure", "name"),
    [
        ("lettering_comparisons", "traces", "lettering-traces.png"),
        ("lettering_comparisons", "words", "lettering-words.png"),
        ("lettering_comparisons", "title-inks", "lettering-title-inks.png"),
        ("how_to_wash_colour", "named", "wash_colours_named.png"),
        ("how_to_own_shapes", "more", "own-shapes-more.png"),
        ("period_lettering", "plate", "period-plate.png"),
        ("period_lettering", "notebook", "period-notebook.png"),
        ("period_lettering", "poster", "period-poster.png"),
    ],
    ids=["traces", "words", "title-inks", "named", "more", "plate", "notebook", "poster"],
)
def test_a_figure_is_one_picture_at_page_width(stem, figure, name, tmp_path) -> None:
    """Each figure writes one RGB PNG, 720 pixels wide, under the name its docstring gives."""
    path = run_example(stem, tmp_path / "out", figure=figure)
    assert list(path.parent.iterdir()) == [path]
    assert path.name == name
    with Image.open(path) as image:
        assert (image.mode, image.width) == ("RGB", 720)
