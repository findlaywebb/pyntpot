"""A font's pair kerning, in each of the forms a font keeps it in: read from small fonts made here."""

import pytest
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._k_e_r_n import (
    KernTable_format_0,
    KernTable_format_unkown,
    table__k_e_r_n,
)

from pyntpot.letters.kerning import Kerning


def font(features: str = "") -> TTFont:
    """A font of 1000 units an em with the glyphs A, V and T, and the layout features given."""
    made = FontBuilder(1000, isTTF=True)
    built = made.font
    assert isinstance(built, TTFont)
    made.setupGlyphOrder([".notdef", "A", "V", "T"])
    made.setupCharacterMap({ord(ch): ch for ch in "AVT"})
    if features:
        addOpenTypeFeaturesFromString(built, features)
    return built


def listed(pairs: dict[tuple[str, str], int]) -> KernTable_format_0:
    """One table of an old font's kerning, a pair at a time."""
    table = KernTable_format_0()
    table.kernTable = pairs
    return table


def old(made: TTFont, *tables: dict[tuple[str, str], int]) -> TTFont:
    """The font with a `kern` table, as fonts kept their pairs before layout features."""
    kern = table__k_e_r_n()
    kern.version, kern.kernTables = 0, []
    kern.kernTables.extend(listed(pairs) for pairs in tables)
    made["kern"] = kern
    return made


class TestLayoutFeatures:
    """Pairs kept in the `kern` feature."""

    def test_a_pair_in_an_extension_lookup_is_found(self) -> None:
        """A large font keeps its pairs a step further off, and they are read all the same."""
        made = font(
            "lookup far useExtension { pos A V -50; } far; feature kern { lookup far; } kern;"
        )
        assert Kerning(made).between("A", "V") == -0.05

    def test_a_pair_that_moves_no_advance_adds_no_space(self) -> None:
        """A pair that only shifts its first glyph leaves the line as wide."""
        assert Kerning(font("feature kern { pos A V <5 0 0 0>; } kern;")).between("A", "V") == 0

    def test_a_glyph_in_no_class_is_not_a_glyph_of_the_first(self) -> None:
        """Beside a pair of classes, a second glyph that is in none of them is not drawn in."""
        made = Kerning(font("feature kern { pos [A] [V] -50; } kern;"))
        assert (made.between("A", "V"), made.between("A", "T")) == (-0.05, 0)

    def test_two_lookups_add_up(self) -> None:
        """A pair in each of two lookups is moved by both, as a shaper moves it."""
        both = "lookup a { pos A V -50; } a; lookup b { pos A V -20; } b;"
        made = font(both + " feature kern { lookup a; lookup b; } kern;")
        assert Kerning(made).between("A", "V") == pytest.approx(-0.07)

    def test_another_feature_s_pairs_are_not_kerning(self) -> None:
        """Pairs moved for another purpose are not read."""
        assert Kerning(font("feature cpsp { pos A V -50; } cpsp;")).between("A", "V") == 0

    @pytest.mark.parametrize("lacks", ["FeatureList", "LookupList"])
    def test_an_empty_layout_table_kerns_nothing(self, lacks: str) -> None:
        """A layout table with no list of features, or none of lookups, is a font with no pairs."""
        made = font("feature kern { pos A V -50; } kern;")
        setattr(made["GPOS"].table, lacks, None)
        assert Kerning(made).between("A", "V") == 0


class TestOldTable:
    """Pairs kept in a `kern` table."""

    def test_its_pairs_are_read(self) -> None:
        """An old font's pairs, from every one of its tables, are in em units."""
        made = Kerning(old(font(), {("A", "V"): -80}, {("A", "T"): -40}))
        found = [made.between(*pair) for pair in ("AV", "AT", "VA")]
        assert found == [-0.08, -0.04, 0]

    def test_a_table_of_another_form_is_passed_over(self) -> None:
        """A table that lists no pairs is no error."""
        made = old(font(), {("A", "V"): -80})
        made["kern"].kernTables.insert(0, KernTable_format_unkown(9))
        assert Kerning(made).between("A", "V") == -0.08

    def test_it_is_not_read_where_the_font_has_the_feature(self) -> None:
        """A font that keeps its pairs both ways is not kerned twice."""
        made = Kerning(old(font("feature kern { pos A V -50; } kern;"), {("A", "V"): -80}))
        assert made.between("A", "V") == -0.05
