"""Setting text: a paragraph wrapped to a width, and one line made of several pieces.

Key functions: `paragraph`, the rows of a wrapped text; `mixed_line`, pieces in different faces and
sizes set end to end as one line.

Both take settings and hand back settings, each with its own anchor, so a row or a piece can still be
varied with `dataclasses.replace` before `inscribe` lays it. A line of capitals and small
capitals needs neither: that is one setting with `small_caps` and `tracking`.

It paints nothing, breaks no word and stretches no space.

Invariants: what is handed back is flush at `start` on its own anchor, whatever the text was aligned
by; a paragraph keeps every word, in order.
"""

from collections.abc import Sequence
from dataclasses import replace

from pyntpot.letters.glyph_run import measure_setting
from pyntpot.letters.setting import Setting

#: The part of a width that lies before where a text is held.
_HELD = {"start": 0.0, "middle": 0.5, "end": 1.0}


def mixed_line(pieces: Sequence[Setting]) -> tuple[Setting, ...]:
    """Set pieces of text end to end as one line, on the first one's anchor.

    The first piece says where the line is and which part of the whole of it sits there. Make the others from
    it, so that they need no place of their own:

        first = Setting("Exports of ", 24, anchor=(700, 60), align="middle", face="engraver-roman")
        line = mixed_line([first, replace(first, text="Denmark", size=30, small_caps=True)])

    A space at the end of a piece, or at the start of one, is kept, and is how two pieces are held apart.

    Args:
        pieces: The pieces, in the order they are read. The anchors and aligns after the first are not
            read.

    Returns:
        The same pieces, each anchored where it starts.

    Raises:
        ValueError: When a piece is set along a path or has `lines`, or a face cannot write a character.
    """
    if not pieces:
        return ()
    if any(piece.lines for piece in pieces):
        raise ValueError("a piece of a mixed line is one row, so it has no lines")
    if pieces[0].anchor is None or any(piece.path is not None for piece in pieces):
        raise ValueError("a mixed line is set from an anchor, not along a path")
    widths = [measure_setting(piece)[0] + piece.tracking * piece.size for piece in pieces]
    # The last letter's own spacing is outside the line.
    whole = sum(widths) - pieces[-1].tracking * pieces[-1].size
    x, y = pieces[0].anchor
    x -= _HELD[pieces[0].align] * whole
    placed = []
    for piece, width in zip(pieces, widths, strict=True):
        placed.append(replace(piece, anchor=(x, y), align="start"))
        x += width
    return tuple(placed)


def paragraph(
    pattern: Setting, width: float, *, leading: float = 1.3, hang: float = 0.0, indent: float = 0.0
) -> tuple[Setting, ...]:
    """Wrap a setting's text to a width, one setting a row.

    Args:
        pattern: The text, and how every row is set. Its anchor is the first row's baseline, at the
            left edge, the middle or the right edge of the paragraph by `align`. A newline in the text
            starts a paragraph.
        width: How wide a row may be, in the setting's pixels. A longer word has a row to itself.
        leading: How far apart the rows are, in type sizes.
        hang: How far every row but a paragraph's first is moved in, in em units.
        indent: How far a paragraph's first row is moved in, in em units.

    Returns:
        The rows, from the top. A blank line in the text is a gap with no row.

    Raises:
        ValueError: When the pattern is set along a path or has `lines`, `width` or `leading` is not over
            0, a row is moved in where the text is not flush left, or the face cannot write a character.
    """
    if pattern.anchor is None or pattern.lines:
        raise ValueError(
            "a paragraph is wrapped from a text on an anchor, with no lines of its own"
        )
    if not (width > 0 and leading > 0):
        raise ValueError(f"a paragraph's width and leading are over 0, got {width} and {leading}")
    if pattern.align != "start" and (hang or indent):
        raise ValueError("a row is moved in with hang or indent only where the text is flush left")
    x, y = pattern.anchor
    rows: list[Setting] = []
    count = 0
    for block in pattern.text.split("\n"):
        moved = (indent * pattern.size, hang * pattern.size)
        for nth, (row, wide) in enumerate(_wrapped(block, pattern, width, moved)):
            across = x + moved[nth > 0] - _HELD[pattern.align] * wide
            down = y + count * leading * pattern.size
            if row:
                rows.append(replace(pattern, text=row, anchor=(across, down), align="start"))
            count += 1
    return tuple(rows)


def _wrapped(
    block: str, pattern: Setting, width: float, moved: tuple[float, float]
) -> list[tuple[str, float]]:
    """A block's rows and their widths, each as full as it goes; one empty row for an empty block."""
    rows: list[tuple[str, float]] = []
    row, wide = "", 0.0
    for word in block.split():
        longer = f"{row} {word}" if row else word
        reach = measure_setting(replace(pattern, text=longer))[0]
        if row and reach > width - moved[bool(rows)]:
            rows.append((row, wide))
            longer, reach = word, measure_setting(replace(pattern, text=word))[0]
        row, wide = longer, reach
    rows.append((row, wide))
    return rows
