"""Kerning: how much nearer or further apart a font wants two glyphs than their own widths say.

Key type: `Kerning`, which reads a font's pairs and answers for one pair at a time.

It reads the pair positioning a `GPOS` table's `kern` feature names, or a `kern` table when there
is no such feature. It reads them itself, and not through a layout library, so that a text is spaced
the same on every machine.

It moves nothing and measures nothing. It reads no other feature: no contextual kerning, no
marks, no ligatures.

Invariants: in each lookup the first subtable that covers the left glyph and holds the pair answers, and
the lookups' answers are added; a pair nothing holds is 0.
"""

from dataclasses import dataclass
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
        self._lookups = [
            [_Subtable(table, frozenset(table.Coverage.glyphs)) for table in lookup]
            for lookup in _pair_lookups(font)
        ]
        self._listed: dict[tuple[str, str], int] = {}
        if not self._lookups and "kern" in font:
            kern: Any = font["kern"]
            for table in kern.kernTables:
                self._listed.update(getattr(table, "kernTable", {}))

    def between(self, left: str, right: str) -> float:
        """The space added between two glyphs, in em units; negative draws them together.

        Args:
            left: The first glyph's name in the font.
            right: The second glyph's name in the font.
        """
        space = self._listed.get((left, right), 0)
        for lookup in self._lookups:
            answers = (table.held(left, right) for table in lookup if left in table.covered)
            space += next((found for found in answers if found is not None), 0)
        return space / self._upem


@dataclass(frozen=True, eq=False)
class _Subtable:
    """One table of pairs, and the glyphs that come first in them."""

    table: Any
    covered: frozenset[str]

    def held(self, left: str, right: str) -> int | None:
        """What it says of a pair whose left glyph it covers, in font units; None is nothing."""
        table = self.table
        if table.Format == _BY_GLYPH:
            pairs = table.PairSet[table.Coverage.glyphs.index(left)].PairValueRecord
            values = [pair.Value1 for pair in pairs if pair.SecondGlyph == right]
            if not values:
                return None
            value = values[0]
        else:
            first = table.ClassDef1.classDefs.get(left, 0)
            second = table.ClassDef2.classDefs.get(right, 0)
            value = table.Class1Record[first].Class2Record[second].Value1
        return int(getattr(value, "XAdvance", 0))


def _pair_lookups(font: TTFont) -> list[list[Any]]:
    """The pair subtables of each lookup a font's `kern` feature names, in the order they are read."""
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
    lookups = []
    for index in sorted(named):
        subtables = [
            table.ExtSubTable if table.LookupType == _EXTENSION else table
            for table in layout.table.LookupList.Lookup[index].SubTable
        ]
        lookups.append([table for table in subtables if table.LookupType == _PAIRS])
    return lookups
