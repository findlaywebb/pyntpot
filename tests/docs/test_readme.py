"""The README keeps its order, and its Python quick start is a verbatim excerpt of `examples/wash.py`.

The README is the PyPI page, so it is written once and checked here: the tagline, the
links to the site, the wall of finished pictures, the lede and the five badges come in the
prescribed order before the first section, the sections follow in the prescribed order, each
picture on the wall leads to its own place in the gallery, and the code block under the
`<!-- from examples/<stem>.py -->` marker is a substring of that script made of whole
top-level statements, so it cannot drift from the code a reader runs.
"""

import ast
import re

from support import REPO_ROOT
from support.examples import EXAMPLES_DIR
from support.pictures import families, thumbnail_path

_README = (REPO_ROOT / "README.md").read_text()

_SITE = "https://findlaywebb.github.io/pyntpot/"
_TAGLINE = (
    "Watercolour and pen-and-ink painting in Python: pictures, charts, maps and lettering "
    "that look made by hand."
)
_LEDE = "Stretch the paper, lay a wash, pull a brush, letter a name."
_SECTIONS = [
    "What it is",
    "What you can paint",
    "Install",
    "Quick start",
    "Crediting the data",
    "Documentation",
    "Status",
    "Licence",
]
_BADGES = [
    "[![PyPI](https://img.shields.io/pypi/v/pyntpot)](https://pypi.org/project/pyntpot/)",
    "[![Python](https://img.shields.io/pypi/pyversions/pyntpot)](https://pypi.org/project/pyntpot/)",
    (
        "[![CI](https://github.com/findlaywebb/pyntpot/actions/workflows/ci.yml/badge.svg)]"
        "(https://github.com/findlaywebb/pyntpot/actions/workflows/ci.yml)"
    ),
    (
        "[![Licence](https://img.shields.io/pypi/l/pyntpot)]"
        "(https://github.com/findlaywebb/pyntpot/blob/main/LICENSE)"
    ),
    (
        "[![CodSpeed](https://img.shields.io/endpoint?url=https://codspeed.io/badge.json)]"
        "(https://codspeed.io/findlaywebb/pyntpot)"
    ),
]
_MARKED_BLOCK = re.compile(
    r"<!--\s*from examples/(?P<stem>\w+)\.py\s*-->\s*\n```python\n(?P<code>.*?)\n```", re.DOTALL
)
_ON_THE_WALL = re.compile(
    r'<a href="(?P<to>[^"]+)"><img src="[^"]+/docs/pictures/(?P<shown>[^"]+)" alt="[^"]+"'
)
_HEADING = re.compile(r"^## (?P<title>.+?)\s*$", re.MULTILINE)


def test_the_front_of_the_readme_comes_in_the_prescribed_order() -> None:
    """The wordmark, the tagline, the site, the wall, the lede and the badges come before the first section."""
    positions = [
        _README.index(marker)
        for marker in (
            "docs/images/word.webp",
            _TAGLINE,
            f"**[Documentation]({_SITE})**",
            "/docs/pictures/",
            _LEDE,
            _BADGES[0],
            "## What it is",
        )
    ]
    assert positions == sorted(positions)


def test_each_picture_on_the_wall_leads_to_its_own_place_in_the_gallery() -> None:
    """The wall is twelve different thumbnails of the gallery, each linked to that picture's heading on the site."""
    places = {
        thumbnail_path(family, picture): f"{_SITE}pictures/{family.name}/#{picture.anchor}"
        for family in families()
        for picture in family.pictures
    }
    wall = [(found["shown"], found["to"]) for found in _ON_THE_WALL.finditer(_README)]
    assert len(set(wall)) == len(wall) == _README.count("<img ") - 1 == 12
    assert [(shown, places[shown]) for shown, _ in wall] == wall


def test_the_readme_counts_the_gallerys_pictures() -> None:
    """Wherever the README says how many finished pictures there are, it is as many as the gallery has."""
    said = re.findall(r"(\d+) finished pictures", _README)
    assert said
    assert set(said) == {str(sum(len(family.pictures) for family in families()))}


def test_the_badges_are_the_five_prescribed_lines_in_order() -> None:
    """The five badge lines appear exactly as prescribed, one per line, in order."""
    lines = _README.splitlines()
    assert [i for i, line in enumerate(lines) if line in _BADGES] == [
        lines.index(_BADGES[0]) + n for n in range(5)
    ]
    assert [line for line in lines if line in _BADGES] == _BADGES


def test_the_sections_come_in_the_prescribed_order() -> None:
    """The README's second-level headings are the prescribed sections, in order."""
    assert [found["title"] for found in _HEADING.finditer(_README)] == _SECTIONS


def test_the_python_quick_start_is_a_verbatim_excerpt_of_the_wash_script() -> None:
    """The marked Python block is whole top-level statements of `examples/wash.py`, unchanged."""
    blocks = list(_MARKED_BLOCK.finditer(_README))
    assert [found["stem"] for found in blocks] == ["wash"]
    code = blocks[0]["code"]
    script = (EXAMPLES_DIR / "wash.py").read_text()
    assert code in script
    tree = ast.parse(script)
    lines = script.splitlines()
    start = script[: script.index(code)].count("\n")
    end = start + code.count("\n") + 1
    covered = [
        node
        for node in tree.body
        if node.lineno - 1 >= start and (node.end_lineno or node.lineno) <= end
    ]
    assert ast.parse(code).body, "the block holds no statements"
    assert len(covered) == len(ast.parse(code).body), "the block cuts a statement in two"
    assert lines[start:end] == code.splitlines()


def test_the_quick_start_calls_the_excerpt_so_it_runs_as_pasted() -> None:
    """A second Python block after the excerpt calls `main`, so a reader who pastes both gets a picture."""
    found = _MARKED_BLOCK.search(_README)
    assert found is not None
    after = _README[found.end() :]
    assert 'main(Path("out"))' in after.split("##", 1)[0]
