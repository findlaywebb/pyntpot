"""Every link into this repository's `main`, and every link to the published site, names something that is there.

The pages are the site's pages and `README.md`. A link to
`https://github.com/findlaywebb/pyntpot/blob/main/<path>` names a file under the repository
root, and one to `…/tree/main/<path>` names a directory, the fragment dropped either way.
A link to the site names a page by its address there, and a heading by its fragment. The front pages of
the docs also have a line that leads a reader on GitHub to the same page on the site. Relative links are the
strict build's job, and links to anywhere else are not checked: nothing here goes on the network.
"""

import re
from pathlib import Path

import pytest

from support import REPO_ROOT
from support.pictures import families
from support.site_pages import DOCS, links, site_pages

_SITE = "https://findlaywebb.github.io/pyntpot/"
_SITE_LINK = re.compile(rf"{re.escape(_SITE)}[^)\s\"'>`]*")
_ON_GITHUB = re.compile(r'<p class="on-github" data-search-exclude>[^<]*<a href="([^"]+)">')
_HEADING = re.compile(r"^#{1,6} (.+?)\s*$", re.MULTILINE)

#: The repository's own pages that link to the site.
_LINKED_FROM = (
    "README.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "GLOSSARY.md",
    "docs/README.md",
    "examples/README.md",
    "examples/pictures/README.md",
    ".github/ISSUE_TEMPLATE/config.yml",
)

#: The pages a reader lands on when browsing `docs/` on GitHub.
_FRONT_PAGES = (
    "index.md",
    "tutorials/index.md",
    "how-to/index.md",
    "reference/index.md",
    "explanation/index.md",
    "gallery.md",
    "releases/0.4.0.md",
    "pictures/index.md",
    *(f"pictures/{family.name}.md" for family in families() if family.pictures),
)

_REPOSITORY = re.compile(
    r"^https://github\.com/findlaywebb/pyntpot/(?P<kind>blob|tree)/main/(?P<path>[^#?]*)"
)


def _source(address: str) -> Path | None:
    """Return the Markdown file behind an address on the site, or None when there is none."""
    stem = address.strip("/")
    names = [f"{stem}/index.md", f"{stem}.md"] if stem else ["index.md"]
    return next((DOCS / name for name in names if (DOCS / name).is_file()), None)


def _headings(text: str) -> set[str]:
    """Return the addresses of a page's headings, as the site makes them."""
    plain = [re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title) for title in _HEADING.findall(text)]
    return {
        re.sub(r"[\s-]+", "-", re.sub(r"[^\w\s-]", "", title).strip().lower()) for title in plain
    }


def test_every_repository_link_names_a_file_on_the_branch() -> None:
    """Each `blob/main/` link names an existing file and each `tree/main/` link an existing directory."""
    checked = 0
    missing: list[str] = []
    for page in [*site_pages(), REPO_ROOT / "README.md"]:
        for href in links(page.read_text()):
            found = _REPOSITORY.match(href)
            if found is None:
                continue
            checked += 1
            target = REPO_ROOT / found["path"]
            exists = target.is_file() if found["kind"] == "blob" else target.is_dir()
            if not exists:
                missing.append(f"{page.relative_to(REPO_ROOT).as_posix()}: {href}")
    assert checked, "no page links into the repository"
    assert missing == []


def test_every_link_to_the_site_names_a_page_and_a_heading_of_it() -> None:
    """Each link to the published site, from the site or the repository's own pages, names a page, and a heading there."""
    checked = 0
    wrong: list[str] = []
    for page in [*site_pages(), *(REPO_ROOT / name for name in _LINKED_FROM)]:
        for href in _SITE_LINK.findall(page.read_text()):
            address, _, fragment = href.removeprefix(_SITE).partition("#")
            if address.endswith(".json"):
                continue
            checked += 1
            source = _source(address)
            if source is None or (fragment and fragment not in _headings(source.read_text())):
                wrong.append(f"{page.relative_to(REPO_ROOT).as_posix()}: {href}")
    assert checked, "nothing links to the site"
    assert wrong == []


@pytest.mark.parametrize("name", _FRONT_PAGES)
def test_a_front_page_read_on_github_leads_to_itself_on_the_site(name: str) -> None:
    """A front page's line for readers on GitHub, which the site hides, links to that same page."""
    text = (DOCS / name).read_text()
    found = _ON_GITHUB.findall(text)
    assert [_source(href.removeprefix(_SITE)) for href in found] == [DOCS / name]


def test_the_site_hides_the_line_for_readers_on_github() -> None:
    """The site's style sheet takes the line for readers on GitHub off its pages."""
    style = (DOCS / "stylesheets" / "pyntpot.css").read_text()
    assert re.search(r"\.on-github \{\s*display: none;\s*\}", style)
