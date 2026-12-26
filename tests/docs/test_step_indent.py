"""The numbered steps of the docs pages keep their numbers on the built site.

The site's Markdown puts a line inside a numbered step only when it is indented by four spaces. At
three, the line ends the list, and the next step starts again at 1. GitHub accepts either, so the
fault shows on the site alone.
"""

import re
from pathlib import Path

import pytest

DOCS = Path(__file__).parents[2] / "docs"
#: A numbered step at the start of a line, and a line indented by one to three spaces.
STEP = re.compile(r"\d+\. ")
SHALLOW = re.compile(r" {1,3}\S")

#: The directories `mkdocs.yml` keeps off the site, whose pages only GitHub renders.
OFF_SITE = {"decisions", "features", "includes", "issues", "runbooks"}
PAGES = sorted(
    page
    for page in DOCS.rglob("*.md")
    if page.relative_to(DOCS).parts[0] not in OFF_SITE and STEP.search(page.read_text())
)


def _shallow_lines(text: str) -> list[str]:
    """List the lines that follow a blank line in a numbered step, indented by under four spaces."""
    found: list[str] = []
    in_step = after_blank = False
    for line in text.splitlines():
        if STEP.match(line):
            in_step = True
        elif line and not line.startswith(" "):
            in_step = in_step and not after_blank
        elif in_step and after_blank and SHALLOW.match(line):
            found.append(line)
        after_blank = not line.strip()
    return found


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.relative_to(DOCS).as_posix())
def test_a_step_holds_its_content_by_four_spaces(page: Path) -> None:
    """No paragraph, code block or picture in a numbered step is indented too little to stay in it."""
    assert _shallow_lines(page.read_text()) == []


def test_a_step_indented_by_three_is_found() -> None:
    """Three spaces are reported and four are not, so the page check can fail."""
    assert _shallow_lines("1. Paint.\n\n   ```\n\n2. Look.\n\n    ```\n") == ["   ```"]
