"""The gallery's generated pages: the contact sheet, a page a family, and their lines in the nav.

All of it comes from the families' files, `examples/pictures/<family>.toml` (`support.pictures`), so a
picture's heading, alt text, caption and address are said once. `pages` returns the pages' text by
file name, `with_nav` the site configuration's, and `write_pages` writes them. A family with no picture has no
page and no line. Written by `golden/make_pictures.py`; `tests/docs/test_pictures.py` fails while one is stale.

It does not paint, and it does not look at a picture's file.
"""

from collections.abc import Sequence
from pathlib import Path

from support.pictures import GALLERY_DIR, Family, Picture, picture_path, thumbnail_path
from support.site_pages import MKDOCS

#: The command that writes them again.
REGENERATE = "PYTHONPATH=tests uv run python tests/golden/make_pictures.py"

#: Where the site is published.
_SITE = "https://findlaywebb.github.io/pyntpot/"

#: The lines of `mkdocs.yml` the generated part of the nav stands between.
NAV_START = f"      # The pictures' pages. To write these lines again: {REGENERATE}"
NAV_END = "      # The end of the pictures' pages."


def _comment(source: str) -> str:
    """Return the comment a generated page opens with."""
    return f"<!-- Generated from {source}. Edit that and not this, then run: {REGENERATE} -->"


def _on_github(address: str) -> str:
    """Return the line that leads a reader on GitHub to the same page on the site, which hides it."""
    return (
        '<p class="on-github" data-search-exclude>Reading this on GitHub? The same page is on '
        f'<a href="{_SITE}{address}">the documentation site</a>, with search and a menu.</p>'
    )


def _entry(family: Family, picture: Picture) -> str:
    """Return a picture's part of its family's page."""
    parts = [
        f"## {picture.title}",
        f"![{picture.alt}]({picture_path(family, picture)})",
        f"*Painted by `examples/pictures/{picture.script}.py`.*",
        picture.how,
    ]
    if picture.data:
        parts.append(f"**Data.** {picture.data}")
    return "\n\n".join(parts)


def family_page(family: Family) -> str:
    """Return a family's page: its opening, then each picture with its caption and how it was painted."""
    parts = [
        _comment(f"examples/pictures/{family.name}.toml"),
        f"# {family.title}",
        _on_github(f"{GALLERY_DIR.name}/{family.name}/"),
        family.intro,
    ]
    return "\n\n".join([*parts, *(_entry(family, picture) for picture in family.pictures)]) + "\n"


def _row(family: Family) -> str:
    """Return a family's part of the contact sheet: its thumbnails, then its pictures' names, all linked."""
    page = f"{family.name}.md"
    small = [
        f'[![{each.title}]({thumbnail_path(family, each)} "{each.title}")]({page}#{each.anchor})'
        for each in family.pictures
    ]
    names = ", ".join(f"[{each.title}]({page}#{each.anchor})" for each in family.pictures)
    return "\n\n".join([f"## [{family.title}]({page})", "\n".join(small), f"{names}."])


def contact_sheet(held: Sequence[Family]) -> str:
    """Return the gallery's first page: every picture small, by family, and how to paint one."""
    script = held[0].pictures[0].script
    foot = f"""## Paint one yourself

Each picture is one script in `examples/pictures/`, written with pyntpot's public names, so you can copy it and change it. Give it an output directory:

```bash
uv run python examples/pictures/{script}.py out/
```

Most take under a minute. `--size` sets another width. A small one is a quick proof and not the same picture, because the grain of the paper and the wobble of an edge are measured in pixels.

The scripts share `painting_kit.py`, which holds the page and the command line. Keep it beside a script you copy. A picture that shows data reads it from [`examples/pictures/data/`](https://github.com/findlaywebb/pyntpot/tree/main/examples/pictures/data), and its page names the source and the licence.

- [Paint your own shapes](../how-to/paint-your-own-shapes.md) starts from an outline of your own.
- [`pyntpot.ink`](../reference/ink.md) and [`pyntpot.letters`](../reference/letters.md) describe every function the pages name.
- [The pictures in these docs](../gallery.md) are the smaller ones that the tutorials, the guides and the reference show."""
    parts = [
        _comment("examples/pictures/*.toml"),
        "# Gallery",
        _on_github(f"{GALLERY_DIR.name}/"),
        "Finished pictures, all painted by pyntpot. Each leads to a larger one and to how it was painted.",
        *(_row(family) for family in held),
        foot,
    ]
    return "\n\n".join(parts) + "\n"


def pages(held: Sequence[Family]) -> dict[str, str]:
    """Return every generated page's text by its file name in the gallery."""
    shown = [family for family in held if family.pictures]
    return {
        "index.md": contact_sheet(shown),
        **{f"{family.name}.md": family_page(family) for family in shown},
    }


def with_nav(config: str, held: Sequence[Family], folder: str = GALLERY_DIR.name) -> str:
    """Return the site configuration with the lines between `NAV_START` and `NAV_END` written again.

    Raises:
        ValueError: When the configuration has not both lines, in that order.
    """
    before, start, rest = config.partition(f"{NAV_START}\n")
    _, end, after = rest.partition(f"{NAV_END}\n")
    if not start or not end:
        raise ValueError(f"no lines {NAV_START.strip()!r} and {NAV_END.strip()!r} in the nav")
    lines = [f"      - {folder}/index.md\n"]
    lines += [f"      - {f.title}: {folder}/{f.name}.md\n" for f in held if f.pictures]
    return "".join([before, start, *lines, end, after])


def write_pages(held: Sequence[Family], gallery: Path = GALLERY_DIR, config: Path = MKDOCS) -> None:
    """Write every page and the nav's lines, and take away the page of a family with no picture."""
    fresh = pages(held)
    gallery.mkdir(parents=True, exist_ok=True)
    for stale in gallery.glob("*.md"):
        if stale.name not in fresh:
            stale.unlink()
    for name, text in fresh.items():
        (gallery / name).write_text(text, encoding="utf-8")
    config.write_text(with_nav(config.read_text(encoding="utf-8"), held), encoding="utf-8")
