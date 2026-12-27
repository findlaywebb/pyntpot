"""Kerning: how much nearer or further apart a font wants two glyphs than their own widths say.

Key type: `Kerning`, which reads a font's pairs and answers for one pair at a time.

It reads the pair positioning a `GPOS` table's `kern` feature names, or a `kern` table when there
is no such feature. It reads them itself, and not through a layout library, so that a text is spaced
the same on every machine.

It moves nothing and measures nothing. It reads no other feature: no contextual kerning, no
marks, no ligatures.

Invariants: the first subtable that covers the left glyph and holds the pair answers; a pair nothing holds is 0.
"""

from typing import Any

from fontTools.ttLib import TTFont

#: The `GPOS` lookup type that holds pairs, and the one that points at another lookup.
_PAIRS, _EXTENSION = 2, 9
#: The pair format that lists glyphs one by one. The other lists classes of them.
_BY_GLYPH = 1


class Kerning:
    """One font's kerning pairs.

    Args:
        font: The opened font.
    """

    def __init__(self, font: TTFont) -> None:
        """Find the font's pair tables."""
        head: Any = font["head"]
        self._upem = int(head.unitsPerEm)
        self._subtables = _pair_subtables(font)
        self._covered = [frozenset(table.Coverage.glyphs) for table in self._subtables]
        self._listed: dict[tuple[str, str], int] = {}
        if not self._subtables and "kern" in font:
            kern: Any = font["kern"]
            for table in kern.kernTables:
                self._listed.update(getattr(table, "kernTable", {}))

    def between(self, left: str, right: str) -> float:
        """The space added between two glyphs, in em units; negative draws them together.

        Args:
            left: The first glyph's name in the font.
            right: The second glyph's name in the font.
        """
        for nth, covered in enumerate(self._covered):
            if left in covered:
                found = self._held(nth, left, right)
                if found is not None:
                    return found / self._upem
        return self._listed.get((left, right), 0) / self._upem

    def _held(self, nth: int, left: str, right: str) -> int | None:
        """What the subtable `nth`, which covers `left`, says of the pair in font units; None is nothing."""
        table = self._subtables[nth]
        if table.Format == _BY_GLYPH:
            pairs = table.PairSet[table.Coverage.glyphs.index(left)].PairValueRecord
            values = [pair.Value1 for pair in pairs if pair.SecondGlyph == right]
            if not values:
                return None
            value = values[0]
        else:
            first = table.ClassDef1.classDefs.get(left, 0)
            second = table.ClassDef2.classDefs.get(right, 0)
            if not second:
                # A glyph in none of the listed classes leaves the pair to the next subtable.
                return None
            value = table.Class1Record[first].Class2Record[second].Value1
        return int(getattr(value, "XAdvance", 0))


def _pair_subtables(font: TTFont) -> list[Any]:
    """The pair subtables of a font's `kern` feature, in the order they are looked up."""
    if "GPOS" not in font:
        return []
    layout: Any = font["GPOS"]
    table = layout.table
    if table.FeatureList is None or table.LookupList is None:
        return []
    named = {
        index
        for record in table.FeatureList.FeatureRecord
        if record.FeatureTag == "kern"
        for index in record.Feature.LookupListIndex
    }
    found = []
    for index in sorted(named):
        for subtable in table.LookupList.Lookup[index].SubTable:
            inner = subtable.ExtSubTable if subtable.LookupType == _EXTENSION else subtable
            if inner.LookupType == _PAIRS:
                found.append(inner)
    return found
