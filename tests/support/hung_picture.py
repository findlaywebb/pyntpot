"""A picture's own page: the picture as large as the window allows, how it was painted, and what to see beside it.

`picture_page` writes it from the picture's entry, the words that MkDocs rendered of it, its script, and
what there is of the sheet at full size (`support.painted`) and of readings (`support.readings`). The
page is whole as it is: with no script running, the picture leads to its own file and a table has every
reading. What the script needs to add the close view, the stages and the readings is in one block of
data, which is there only when there is something to add.

A sheet with fewer than four stages has none here. No control is written in the page that only the script
could work.
"""

import html
import json
import math
import re
from typing import NamedTuple

from pygments import highlight
from pygments.formatters.html import HtmlFormatter
from pygments.lexers.python import PythonLexer

from support.hung_frame import (
    EDGE_TO_EDGE,
    PAINTED_WITH,
    SCRIPTS_URL,
    Gallery,
    document,
    image,
    link,
    picture_address,
    room_address,
)
from support.painted import FEWEST_STAGES, TILE_PX, FullSize
from support.pictures import Family, Picture, picture_path, thumbnail_path
from support.readings import Readings

#: The height there is for a picture on a laptop's first screen, 1,440 by 900, what a slider takes of it,
#: and the width up to which a picture is better a little smaller, with its label beside it there. The
#: style has the same heights.
_HIGH, _SLIDER, _ASIDE = 724, 71, 1100

#: The letters that are sure to fit on a line under a picture on a phone.
_PHONE_LINE = 36

#: What a stage shows, by the name it was recorded under: a function's, or a chart's part's.
_STAGES = {
    "paper_plate": "the bare paper",
    "composite": "a layer of paint",
    "inscribe": "the lettering",
    "write_over": "the words",
    "letter_over": "the words",
    "ChartLayers.ink": "the chart's pen lines",
    "ChartLayers.words": "the chart's lettering",
    "ChartLayers.composited": "the chart",
    "pastel": "chalk",
    "print_block": "a block is printed",
    "emboss": "the plate is pressed in",
    "hand_colour": "colour by hand",
    "glow": "a glow",
    "shadow": "a shadow",
    "paint_drawing": "the drawing",
    "paint_by_recipe": "the drawing",
    "lay_strokes": "brush strokes",
}

#: What a picture's part of its family's page opens with, and its own page says otherwise: the picture and
#: its script's name.
_OPENING = re.compile(r"\A<p><img [^>]*></p>\s*<p><em>Painted by .*?</em></p>\s*", re.DOTALL)
_DATA = "<p><strong>Data.</strong>"
_RELATIVE = re.compile(r'(?<= )(href|src)="(?![a-z][a-z0-9+.-]*:|#|/)')


class Behind(NamedTuple):
    """What is behind a picture, beside its entry.

    Attributes:
        script: The text of its script.
        names: What it was painted with, as `support.painted_with` names it.
        full: Its sheet at full size, when it is painted.
        reading: What can be read off it, when anything can.
    """

    script: str
    names: tuple[str, ...]
    full: FullSize | None = None
    reading: Readings | None = None


def told(gallery: Gallery, family: Family, picture: Picture) -> tuple[str, str]:
    """Return how a picture was painted and where its data came from, as MkDocs rendered them.

    Their relative links are a folder further up than they were on the family's page.

    Raises:
        ValueError: When the family's page no longer opens a picture's part as it did.
    """
    rendered = gallery.words[f"{family.name}#{picture.anchor}"]
    if not _OPENING.match(rendered):
        raise ValueError(f"{family.name}#{picture.anchor} does not open with its picture")
    how, mark, data = _OPENING.sub("", rendered).partition(_DATA)
    if bool(mark) != bool(picture.data):
        raise ValueError(f"{family.name}#{picture.anchor} does not say where its data came from")
    return (
        _RELATIVE.sub(r'\1="../', how).strip(),
        _RELATIVE.sub(r'\1="../', f"<p>{data.strip()}") if mark else "",
    )


def _shape(ratio: float, sliders: int) -> str:
    """Return how the page is laid out: with the label aside, under the picture, or under one from edge to edge.

    A picture that nearly fills its place is flush with the words under it, and a narrower one is in the middle.
    """
    if ratio > EDGE_TO_EDGE:
        return "wide"
    across = (_HIGH - sliders * _SLIDER) * ratio
    if across > _ASIDE:
        return "under flush"
    return "aside flush" if across > _ASIDE * 0.75 else "aside"


def _lines(reading: Readings | None) -> int:
    """Return how many lines a phone needs for the longest reading, so that none moves what is under it."""
    longest = max((len(mark.says) for mark in reading.marks), default=0) if reading else 0
    return max(1, math.ceil(longest / _PHONE_LINE))


def _table(reading: Readings) -> str:
    """Return the readings as a table."""
    head = "".join(f'<th scope="col">{html.escape(each)}</th>' for each in reading.head)
    rows = "".join(
        f'<tr><th scope="row">{html.escape(mark.row[0])}</th>'
        + "".join(f"<td>{html.escape(cell) or 'none given'}</td>" for cell in mark.row[1:])
        + "</tr>"
        for mark in reading.marks
    )
    return (
        '<details class="figures"><summary>The figures as a table</summary><div class="scroll" tabindex="0" role="region"'
        f' aria-label="The figures"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div></details>'
    )


def _data(full: FullSize | None, reading: Readings | None, small: str) -> str:
    """Return what the script reads, or nothing when there is nothing for it to add."""
    held: dict[str, object] = {}
    if full:
        held |= {"size": full.size, "tile": TILE_PX, "small": small}
        if len(full.stages) >= FEWEST_STAGES:
            said = [(name, _STAGES.get(name, "a change to the sheet")) for name in full.stages]
            held["stages"] = [{"by": name, "says": says} for name, says in said]
    if reading:
        marks = [{"box": mark.box, "says": mark.says} for mark in reading.marks]
        held["reading"] = {"name": reading.name, "near": reading.near, "marks": marks}
    if not held:
        return ""
    # `</` would end the block from inside a string.
    text = json.dumps(held, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/json" id="data">{text}</script>'


def _beside(gallery: Gallery, picture: Picture, here: str) -> str:
    """Return the pictures to see beside this one, each with what to look for."""
    if not picture.beside:
        return ""
    every = {each.script: (family, each) for family, each in gallery.order()}
    shown = []
    for script, reason in picture.beside.items():
        family, other = every[script]
        small = image(gallery, picture_path(family, other), here, "")
        shown.append(
            f'<li><a href="{link(picture_address(family, other), here)}">{small}'
            f"<cite>{html.escape(other.title)}</cite></a><p>{html.escape(reason)}</p></li>"
        )
    return f'<section class="beside"><h2>See beside it</h2><ul>{"".join(shown)}</ul></section>'


def _before_and_after(gallery: Gallery, picture: Picture, here: str) -> str:
    """Return the ways to the pictures that hang before and after this one."""
    order = gallery.order()
    at = next(number for number, (_, each) in enumerate(order) if each.script == picture.script)
    ways = []
    for rel, says, step in (("prev", "Before", -1), ("next", "After", 1)):
        family, other = order[(at + step) % len(order)]
        ways.append(
            f'<a rel="{rel}" href="{link(picture_address(family, other), here)}">'
            f"<span>{says}</span> {html.escape(other.title)}</a>"
        )
    return f'<nav class="next" aria-label="Pictures before and after">{"".join(ways)}</nav>'


def _script(picture: Picture, text: str) -> str:
    """Return the picture's script: its name and length, and the whole of it to read in place."""
    shown = highlight(text, PythonLexer(), HtmlFormatter(nowrap=True))
    return f"""<h2>The script</h2>
<p><a href="{SCRIPTS_URL}/{picture.script}.py"><code>{picture.script}.py</code></a>, {len(text.splitlines())} lines.</p>
<details><summary>Read it here</summary><pre tabindex="0"><code>{shown}</code></pre></details>"""


def _painted_with(names: tuple[str, ...], here: str) -> str:
    """Return the functions the picture was painted with, each leading to the others painted with it."""
    if not names:
        return ""
    page = link(PAINTED_WITH, here)
    listed = "".join(
        f'<li><a href="{page}#{name}"><code>{name.rpartition(".")[2]}</code></a></li>'
        for name in names
    )
    return f'<aside class="facts"><h2>Painted with</h2><ul>{listed}</ul></aside>'


def picture_page(gallery: Gallery, family: Family, picture: Picture, behind: Behind) -> str:
    """Return the page of a picture of a family."""
    here = picture_address(family, picture)
    path = picture_path(family, picture)
    wide, high = gallery.sizes[path]
    how, data = told(gallery, family, picture)
    label = f'<p class="medium">{html.escape(picture.label)}</p>' if picture.label else ""
    source = f"<h2>Where the data came from</h2>\n{data}" if data else ""
    sliders = bool(behind.reading) + (
        len(behind.full.stages) >= FEWEST_STAGES if behind.full else 0
    )
    kind = _shape(wide / high, sliders) + (" closer" if behind.full else "")
    body = f"""<article class="picture {kind}" style="--r:{wide / high:.4f};--sliders:{sliders};--lines:{_lines(behind.reading)}">
<div class="plate"><div class="sheet"><a href="{link("pictures/" + path, here)}" id="plate">{image(gallery, path, here, picture.alt, first=True)}</a></div>
<div class="tools"></div></div>
<div class="label"><h1>{html.escape(picture.title)}</h1>{label}
<p class="act"></p>
<p class="where"><a href="{link(room_address(family), here)}">{html.escape(family.title)}</a></p></div>
<section class="how"><h2>How it was painted</h2>
{how}
{_table(behind.reading) if behind.reading else ""}
{source}
{_script(picture, behind.script)}</section>
{_painted_with(behind.names, here)}
</article>
{_beside(gallery, picture, here)}
{_before_and_after(gallery, picture, here)}
{_data(behind.full, behind.reading, link("pictures/" + thumbnail_path(family, picture), here))}"""
    return document(
        gallery, here, f"{picture.title} | pyntpot", body, about=picture.alt, room=family
    )
