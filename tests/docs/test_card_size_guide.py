"""The card size how-to's theme loads and sets the size the page says, and its Python line is the script's.

The page's one `yaml` block is saved as a theme file and read with `Style.from_theme`;
its `python` block sits under a `<!-- from examples/place_card.py -->` marker and is a
line of that script. Nothing is painted.
"""

from pathlib import Path

from pyntpot.maps import Style

from support.examples import EXAMPLES_DIR
from support.site_pages import DOCS, fenced_blocks

_PAGE = DOCS / "how-to" / "change-the-card-size.md"


def test_the_theme_sets_only_the_cards_size(tmp_path: Path) -> None:
    """The page's theme gives a card 1350 pixels wide painted at twice that, and changes no other group."""
    (block,) = [b for b in fenced_blocks(_PAGE.read_text()) if b.lang == "yaml"]
    theme = tmp_path / "large.yaml"
    theme.write_text(block.code, encoding="utf-8")
    style = Style.from_theme(theme)
    assert (style.card.display_px, style.card.supersample) == (1350, 2)
    assert "2700 pixels wide" in _PAGE.read_text()
    default = Style.default()
    assert style.model_copy(update={"card": default.card}) == default


def test_the_python_line_is_the_place_card_scripts() -> None:
    """The page's one Python block is marked as from `place_card.py` and is that script's text."""
    (block,) = [b for b in fenced_blocks(_PAGE.read_text()) if b.lang == "python"]
    assert block.marker == "<!-- from examples/place_card.py -->"
    assert block.code in (EXAMPLES_DIR / "place_card.py").read_text()
