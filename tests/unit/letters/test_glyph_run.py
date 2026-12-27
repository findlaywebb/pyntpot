"""One line of text set as outlines: kerning, small capitals, raised letters and built accents."""

import numpy as np
import pytest

from pyntpot.letters import Setting, measure_setting
from pyntpot.letters.faces import face_path
from pyntpot.letters.font import load
from pyntpot.letters.glyph_run import GlyphRun, glyph_run


def setting(text: str, face: str = "engraver-roman", **how: object) -> Setting:
    """A setting of 100 pixels in a face, so that a measure reads as hundredths of an em."""
    return Setting(text, 100, anchor=(0, 0), face=face, **how)  # ty: ignore[invalid-argument-type]


def ink(run: GlyphRun) -> np.ndarray:
    """Every point of a line."""
    return np.concatenate(
        [ring for word in run.words for glyph in word.glyphs for ring in glyph.contours]
    )


class TestKerning:
    """Pairs drawn together as the font asks."""

    @pytest.mark.parametrize(
        ("face", "pair", "space"),
        [
            ("engraver-roman", "AV", -0.164),
            ("engraver-roman", "nn", 0.0),
            ("quick-cursive", "AV", 0.111),
            ("copperplate", ".'", -0.093),
            ("notebook-cursive", "AV", 0.0),
        ],
        ids=["by-class", "no-pair", "by-glyph", "in-a-second-lookup", "no-table"],
    )
    def test_a_pair_is_spaced_as_the_font_says(self, face: str, pair: str, space: float) -> None:
        """Pairs listed by class, by glyph and not at all come out in em units, as HarfBuzz spaces them."""
        assert load(str(face_path(face))).kern(*pair) == pytest.approx(space, abs=5e-4)

    def test_a_pair_with_a_character_the_face_lacks_is_not_kerned(self) -> None:
        """A missing character has no pairs."""
        assert load(str(face_path("engraver-roman"))).kern("A", "\u2640") == 0

    def test_a_kerned_pair_is_narrower_than_its_letters(self) -> None:
        """A line's width is its advances and its kerning."""
        apart = measure_setting(setting("A"))[0] + measure_setting(setting("V"))[0]
        assert measure_setting(setting("AV"))[0] == pytest.approx(apart - 16.4, abs=0.1)


class TestSetting:
    """How a setting's fields shape the line."""

    def test_small_capitals_are_capitals_of_a_smaller_size(self) -> None:
        """A small letter is its capital at 0.78 of the size, and a capital is itself."""
        small = ink(glyph_run(setting("h", small_caps=True)))
        np.testing.assert_allclose(small, ink(glyph_run(setting("H"))) * 0.78)
        np.testing.assert_array_equal(
            ink(glyph_run(setting("H", small_caps=True))), ink(glyph_run(setting("H")))
        )

    def test_a_letter_with_no_single_capital_keeps_its_form(self) -> None:
        """The sharp s, whose capital is two letters, is not made a small capital."""
        plain, small = (ink(glyph_run(setting("\u00df", small_caps=on))) for on in (False, True))
        np.testing.assert_array_equal(plain, small)

    def test_raised_letters_are_lifted_and_not_widened(self) -> None:
        """A rise moves the ink up by its share of the size and changes no width."""
        flat, raised = glyph_run(setting("st")), glyph_run(setting("st", rise=0.4))
        np.testing.assert_allclose(ink(raised) - ink(flat), np.tile([0, 40], (len(ink(flat)), 1)))
        assert raised.width == flat.width

    def test_tracking_is_between_letters_and_not_after_the_last(self) -> None:
        """Three letters are held apart twice."""
        plain, spaced = (measure_setting(setting("ooo", tracking=t))[0] for t in (0, 0.1))
        assert spaced - plain == pytest.approx(20)

    def test_a_word_space_is_put_at_each_space_and_nowhere_else(self) -> None:
        """Two spaces take it twice, and the letters of a word lie as near as they did."""
        plain, wide = (glyph_run(setting("of it Ayr", word_space=w)) for w in (0, 0.2))
        assert wide.width - plain.width == pytest.approx(40)
        moved = [b.start - a.start for a, b in zip(plain.words, wide.words, strict=True)]
        assert moved == pytest.approx([0, 20, 40])
        for a, b in zip(plain.words, wide.words, strict=True):
            assert b.end - b.start == pytest.approx(a.end - a.start)

    def test_a_notebooks_word_space_of_its_own_space_is_a_space_doubled(self) -> None:
        """The face's space is 0.35 em, so that much more is what two spaces were typed for."""
        typed = ink(glyph_run(setting("a  ragged  rim", "notebook-cursive")))
        spaced = setting("a ragged rim", "notebook-cursive", word_space=0.35)
        np.testing.assert_allclose(ink(glyph_run(spaced)), typed, atol=0.1)

    def test_a_slant_shears_the_letters(self) -> None:
        """A point leans by its height."""
        upright, leaned = ink(glyph_run(setting("l"))), ink(glyph_run(setting("l", slant=0.3)))
        np.testing.assert_allclose(leaned[:, 0] - upright[:, 0], upright[:, 1] * 0.3)

    def test_words_are_what_lies_between_spaces(self) -> None:
        """Two words are kept apart, each with its letters and where it starts and ends."""
        run = glyph_run(setting("of  Ayr "))
        assert [len(word.glyphs) for word in run.words] == [2, 3]
        of, ayr = run.words
        assert of.start == 0
        assert of.end < ayr.start < ayr.end < run.width

    def test_a_letter_holds_its_counter_and_its_dot(self) -> None:
        """An i is one letter of two contours, about the middle of its own width."""
        glyph = glyph_run(setting("i")).words[0].glyphs[0]
        assert len(glyph.contours) == 2
        assert glyph.centre == pytest.approx(measure_setting(setting("i"))[0] / 2)


class TestMissingCharacters:
    """What is done for a character the face has not got."""

    @pytest.mark.parametrize(
        ("asked", "likeness"),
        [("\u2032", "'"), ("\u2033", '"')],
        ids=["prime", "double-prime"],
    )
    def test_a_sign_is_set_as_its_likeness(self, asked: str, likeness: str) -> None:
        """A cursive with no prime writes a straight quote for it."""
        got, want = (ink(glyph_run(setting(ch, "quick-cursive"))) for ch in (asked, likeness))
        np.testing.assert_array_equal(got, want)

    @pytest.mark.parametrize("sign", ["\u2032", "\u2033", "\u2212", "\u2044"])
    def test_a_face_s_own_sign_is_kept(self, sign: str) -> None:
        """The engraver's roman has all four signs, so none is set as what looks like it."""
        assert load(str(face_path("engraver-roman"))).likeness(sign) == sign

    @pytest.mark.parametrize("face", ["quick-cursive", "notebook-cursive"])
    def test_a_welsh_accent_is_built_over_its_letter(self, face: str) -> None:
        """A w with a circumflex is the face's w with the accent above it and within its width."""
        letter, built = (glyph_run(setting(ch, face)).words[0].glyphs[0] for ch in "w\u0175")
        assert len(built.contours) == len(letter.contours) + 1
        w, accent = np.concatenate(letter.contours), built.contours[-1]
        assert accent[:, 1].min() > w[:, 1].max()
        assert w[:, 0].min() < accent[:, 0].min() < accent[:, 0].max() < w[:, 0].max()
        assert built.centre == letter.centre

    def test_a_built_accent_is_centred_and_leans_with_its_letter(self) -> None:
        """The accent's middle is 0.12 of the letter's height past the letter's, a twentieth of an em above it."""
        run = glyph_run(setting("\u0175", "quick-cursive"))
        *letter, accent = run.words[0].glyphs[0].contours
        w = np.concatenate(letter)
        middles = [(ring[:, 0].min() + ring[:, 0].max()) / 2 for ring in (w, accent)]
        assert middles[1] - middles[0] == pytest.approx(0.12 * w[:, 1].max())
        assert accent[:, 1].min() - w[:, 1].max() == pytest.approx(5)

    def test_a_built_letter_is_spaced_as_its_base_letter(self) -> None:
        """An R stands as far from a w with an accent as from a plain one, which is not its usual place."""
        plain, accented, apart = (
            sum(measure_setting(setting(word, "quick-cursive"))[0] for word in words)
            for words in (["Rw"], ["R\u0175"], ["R", "w"])
        )
        assert accented == plain == pytest.approx(apart + 5.2, abs=0.1)

    @pytest.mark.parametrize(
        "ch",
        ["\u2640", "\u1e63", "\u03ce"],
        ids=["a-sign", "an-accent-not-carried", "a-letter-not-carried"],
    )
    def test_a_character_it_cannot_set_is_refused(self, ch: str) -> None:
        """The refusal names the character and the face, and leaves no gap."""
        with pytest.raises(ValueError, match=f"HomemadeApple-Regular has no .*U\\+{ord(ch):04X}"):
            glyph_run(setting(ch, "notebook-cursive"))


class TestMeasure:
    """How wide and tall a setting is said to be."""

    def test_a_setting_measures_the_same_however_it_is_placed(self) -> None:
        """An anchor and a path make no difference to the size."""
        flat = setting("Rydal")
        along = Setting("Rydal", 100, path=[(0, 0), (900, 40)], face="engraver-roman")
        assert measure_setting(flat) == measure_setting(along)

    def test_the_height_is_the_tallest_ink_s(self) -> None:
        """A figure stands 0.684 of an em over its line, and a descender adds nothing."""
        assert measure_setting(setting("1"))[1] == pytest.approx(68.4, abs=0.1)
        assert measure_setting(setting("xg"))[1] == measure_setting(setting("gx"))[1] < 60

    def test_a_rise_is_no_part_of_the_height(self) -> None:
        """Raised letters are as tall as they are on the line."""
        flat, raised = (measure_setting(setting("st", rise=rise)) for rise in (0, 0.4))
        assert raised == pytest.approx(flat)

    def test_rows_measure_as_the_widest(self) -> None:
        """A block is as wide as its widest row and as tall as its first."""
        block = setting("Grasmere and Rydal", lines=("on", "Grasmere"))
        assert measure_setting(block) == (
            measure_setting(setting("Grasmere"))[0],
            measure_setting(setting("on"))[1],
        )

    def test_nothing_measures_nothing(self) -> None:
        """An empty text and a space have no height, and only the space has a width."""
        assert measure_setting(setting("", rise=0.4)) == (0, 0)
        assert measure_setting(setting(" ", rise=0.4))[1] == 0 < measure_setting(setting(" "))[0]
