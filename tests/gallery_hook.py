"""The MkDocs hook that hangs the gallery: its pages take the place of what the theme makes of `docs/pictures/*.md`.

`mkdocs.yml` names this file under `hooks`. The Markdown pages stay the source: MkDocs reads them for its
search, its nav and its strict check of links, and the words on the hung pages are what it rendered of
them. Then `support.hung_pages` writes each page, and this gives it out at the address the Markdown page
has, or adds a file where it has none.

The build stops when an address of a heading, `pictures/atlas/#carbon-in-electricity`, is not on the page
that takes the place of the heading's. It is here and not under `docs/`, which is published, so that
every gate of `tests/` holds for it. MkDocs loads it by its path, with its folder to import from.
"""

import re
import shutil
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.exceptions import PluginError
from mkdocs.livereload import LiveReloadServer
from mkdocs.structure.files import File, Files
from mkdocs.structure.pages import Page
from mkdocs.structure.toc import AnchorLink

from support.hung_frame import (
    BY_ROOM,
    PAINTED_WITH,
    Gallery,
    parts,
    picture_address,
    read_gallery,
)
from support.hung_pages import copied_files, hung_pages
from support.pictures import PICTURES_DIR, families


@dataclass
class _Build:
    """What one build keeps from its first event to its last."""

    words: dict[str, str] = field(default_factory=dict)
    added: dict[str, File] = field(default_factory=dict)
    pages: dict[str, str] = field(default_factory=dict)
    gallery: Gallery | None = None


_builds: list[_Build] = []


def _is_of_the_gallery(page: Page) -> bool:
    """Return whether a page is one of `docs/pictures/*.md`."""
    return Path(page.file.src_uri).parent.as_posix() == "pictures"


def on_files(files: Files, config: MkDocsConfig) -> Files:
    """Start again, and add a file for each page of a picture and each order of the index."""
    _builds[:] = [_Build()]
    addresses = [picture_address(family, each) for family in families() for each in family.pictures]
    for address in (*addresses, BY_ROOM, PAINTED_WITH):
        made = File.generated(config, f"{address}index.html", content="")
        _builds[0].added[address] = made
        files.append(made)
    return files


def on_page_content(html: str, page: Page, config: MkDocsConfig, files: Files) -> None:
    """Keep what MkDocs rendered of a page of the gallery, by its headings."""
    if _is_of_the_gallery(page):
        stem = Path(page.file.src_uri).stem
        _builds[0].words |= {f"{stem}#{ident}": part for ident, part in parts(html).items()}


def on_env(env: object, config: MkDocsConfig, files: Files) -> None:
    """Write the hung pages, now that every Markdown page is rendered, and fill the files that were added."""
    build = _builds[0]
    build.gallery = read_gallery(families(), build.words)
    build.pages = hung_pages(build.gallery)
    for address, made in build.added.items():
        made.content_string = build.pages[address]


def _idents(anchors: Iterable[AnchorLink]) -> set[str]:
    """Return the ids of a page's headings, of every level."""
    return {each.id for each in anchors} | {
        ident for each in anchors for ident in _idents(each.children)
    }


def on_post_page(output: str, page: Page, config: MkDocsConfig) -> str:
    """Give out a page of the gallery hung.

    Raises:
        PluginError: When a heading of the Markdown page has no place on the hung one.
    """
    if not _is_of_the_gallery(page):
        return output
    hung = _builds[0].pages[page.url]
    lost = _idents(page.toc) - set(re.findall(r' id="([^"]+)"', hung))
    if lost:
        raise PluginError(f"{page.url} has lost the addresses {sorted(lost)}")
    return hung


def on_post_build(config: MkDocsConfig) -> None:
    """Copy the tiles, the stages and the face that the pages lead to."""
    gallery = _builds[0].gallery
    if gallery is None:
        return
    for target, source in copied_files(gallery).items():
        path = Path(config.site_dir) / target
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, path)


def on_serve(
    server: LiveReloadServer, config: MkDocsConfig, builder: Callable[..., None]
) -> LiveReloadServer:
    """Build again when a family's file or a script changes, as when a page does."""
    server.watch(str(PICTURES_DIR))
    return server
