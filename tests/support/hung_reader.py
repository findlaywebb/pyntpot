"""Reading a hung page as a browser would, for the tests of the gallery: its tags, its ids and where it leads.

`Seen` is a page taken apart. `stand_in_gallery` is the gallery of the repository with a sentence for
each of the texts that only MkDocs can render, in the shape in which it renders them, so that the pages
can be made without building the site. It is not used by the build.
"""

from html.parser import HTMLParser
from typing import override
from urllib.parse import urljoin

from support.hung_frame import Gallery, read_gallery
from support.pictures import families, slug

Attributes = dict[str, str | None]


class Seen(HTMLParser):
    """A page's tags with their attributes, in order, and its text.

    Attributes:
        tags: Each opening tag's name and attributes.
        text: The text, scripts' and all, in pieces.
        held: What the page holds for the gallery's script to read, or nothing.
    """

    def __init__(self, page: str) -> None:
        """Read a page."""
        super().__init__()
        self.tags: list[tuple[str, Attributes]] = []
        self.text: list[str] = []
        self.held = ""
        self.feed(page)

    @override
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Keep a tag."""
        self.tags.append((tag, dict(attrs)))

    @override
    def handle_data(self, data: str) -> None:
        """Keep a piece of text."""
        self.text.append(data)
        if self.tags and self.tags[-1][1].get("id") == "data" and not self.held:
            self.held = data

    def named(self, *names: str) -> list[Attributes]:
        """Return the attributes of every tag of these names."""
        return [attributes for name, attributes in self.tags if name in names]

    def classes(self) -> set[str]:
        """Return every class on the page."""
        return {
            each for _, attributes in self.tags for each in (attributes.get("class") or "").split()
        }

    def ids(self) -> list[str]:
        """Return every id on the page, in order."""
        return [ident for _, attributes in self.tags if (ident := attributes.get("id")) is not None]

    def leads(self) -> list[tuple[str, str]]:
        """Return each tag's name with its `href` or `src`."""
        return [
            (name, target)
            for name, attributes in self.tags
            for key in ("href", "src")
            if (target := attributes.get(key)) is not None
        ]


def absolute(target: str, page: str) -> tuple[str, str]:
    """Return the path from the site's root that an address on a page leads to, and its `#id`."""
    path, _, ident = urljoin(f"https://site/{page}", target).partition("#")
    return path.removeprefix("https://site/"), ident


def stand_in_gallery() -> Gallery:
    """Return the repository's gallery, with stand-ins for what MkDocs renders of its pages."""
    held = families()
    words = {"index#paint-one-yourself": "<p>Copy a script.</p>"}
    for family in held:
        words[f"{family.name}#{slug(family.title)}"] = f"<p>The words of {family.title}.</p>"
        for picture in family.pictures:
            data = "\n<p><strong>Data.</strong> A list.</p>" if picture.data else ""
            words[f"{family.name}#{picture.anchor}"] = (
                '<p><img alt="" src="picture.webp"></p>\n<p><em>Painted by <code>it.py</code>.</em></p>\n'
                f'<p>One wash, as in <a href="../../reference/ink/#pyntpot.ink.wash">the reference</a>.</p>{data}'
            )
    return read_gallery(held, words)
