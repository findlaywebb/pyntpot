"""The watercolour tutorial and the first map quote the scripts they teach.

The watercolour tutorial is one page per rung under `docs/tutorials/paint-a-watercolour/`.
Each rung's page is titled with its studio step and quotes its script under a
`<!-- from examples/<stem>.py -->` marker, the nav lists the rungs in the painter's order,
and the vector drawing page links the drawing it reads. That each quote is verbatim is
`test_tutorial_quotes.py`'s job; that each command names a script is
`test_docs_commands.py`'s.
"""

import re
from pathlib import Path

from support import REPO_ROOT
from support.examples import EXAMPLES_DIR
from support.site_pages import MKDOCS, nav

_TUTORIALS = REPO_ROOT / "docs" / "tutorials"
_WATERCOLOUR = _TUTORIALS / "paint-a-watercolour"
_FIRST_MAP = _TUTORIALS / "first-map.md"
_VECTOR = _TUTORIALS / "painting-with-python" / "vector-drawing.md"

#: The rung scripts in the painter's order, each with its page and the title that page carries.
_WATERCOLOUR_RUNGS: tuple[tuple[str, str, str], ...] = (
    ("paper", "stretch-the-paper.md", "Stretch the paper"),
    ("wash", "lay-a-wash.md", "Lay a wash"),
    ("brush_stroke", "pull-a-brush.md", "Pull a brush"),
    ("pigments", "mix-two-pigments.md", "Mix two pigments"),
    ("nib_line", "take-up-the-pen.md", "Take up the pen"),
    ("lettering", "letter-a-name.md", "Letter a name"),
    ("composition", "compose-the-painting.md", "Compose the painting"),
)

_MARKED_BLOCK = re.compile(
    r"<!--\s*from examples/(?:(?P<stem>\w+)\.py|(?P<svg>drawings/\w+\.svg))\s*-->\s*\n"
    r"(?P<fence>```|~~~)[^\n]*\n(?P<code>.*?)\n(?P=fence)[ \t]*$",
    re.DOTALL | re.MULTILINE,
)
_TITLE = re.compile(r"^# (?P<title>.+?)\s*$", re.MULTILINE)


def _text(path: Path) -> str:
    """Return a tutorial page's text, or an empty string when the page is not written yet."""
    return path.read_text() if path.is_file() else ""


def test_the_vector_page_links_the_drawing_it_reads() -> None:
    """The vector drawing page links `examples/drawings/fell.svg`, which exists, instead of quoting it."""
    assert "examples/drawings/fell.svg" in _text(_VECTOR)
    assert (EXAMPLES_DIR / "drawings" / "fell.svg").is_file()


def test_every_watercolour_rung_is_quoted_on_its_page() -> None:
    """Each of the seven rung pages quotes its own rung's script at least once."""
    missing = [
        f"{page} does not quote examples/{stem}.py"
        for stem, page, _ in _WATERCOLOUR_RUNGS
        if stem
        not in {found["stem"] for found in _MARKED_BLOCK.finditer(_text(_WATERCOLOUR / page))}
    ]
    assert not missing, missing


def test_the_first_map_quotes_the_route_map_script() -> None:
    """The first map page quotes `route_map.py`, the first map's script."""
    quoted = {found["stem"] for found in _MARKED_BLOCK.finditer(_text(_FIRST_MAP))}
    assert "route_map" in quoted


def test_each_rung_page_is_titled_with_its_studio_step() -> None:
    """Each rung page's first heading is its studio step."""
    titles = [
        found["title"] if (found := _TITLE.search(_text(_WATERCOLOUR / page))) else None
        for _, page, _ in _WATERCOLOUR_RUNGS
    ]
    assert titles == [title for _, _, title in _WATERCOLOUR_RUNGS]


def test_the_rungs_come_in_the_painters_order_in_the_nav() -> None:
    """The nav's Paint a watercolour section is its index, then the seven rung pages in order."""
    section = ("Tutorials", "Paint a watercolour")
    pages = [entry.path for entry in nav(MKDOCS.read_text()) if entry.sections == section]
    root = "tutorials/paint-a-watercolour"
    assert pages == [f"{root}/index.md", *(f"{root}/{page}" for _, page, _ in _WATERCOLOUR_RUNGS)]
