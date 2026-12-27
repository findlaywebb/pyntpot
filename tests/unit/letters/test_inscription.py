"""Lettering a picture in a period face: where the letters lie, whose hand it is, and what is refused."""

import math
from dataclasses import replace

import numpy as np
import pytest

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.sheet import Sheet
from pyntpot.letters import (
    ENGRAVED,
    PENCILLED,
    PENNED,
    FaceStyle,
    Hand,
    HandStyle,
    InkingStyle,
    Setting,
    TickStyle,
    Turned,
    axis,
    inscribe,
    lettering_density,
    measure_setting,
)
from pyntpot.letters.glyph_run import glyph_run
from pyntpot.letters.inscription import _dips, _place_key

#: Letters exactly as the face draws them, in even ink.
PLAIN = InkingStyle(
    strength=1, wander=0, spread_px=0, rough_px=0, swell=0, breaks=0, mottle=0, starve=0
)


@pytest.fixture(scope="module")
def paper() -> Sheet:
    """A sheet 400 by 240, which nothing here changes."""
    return Sheet(w=400, h=240, gran_px=3, seed=4)


def words(text: str = "Rydal", size: float = 40, **how: object) -> Setting:
    """A setting in the engraver's roman from (40, 120)."""
    place = {} if "path" in how else {"anchor": (40.0, 120.0)}
    return Setting(text, size, **{"face": "engraver-roman", **place, **how})  # ty: ignore[invalid-argument-type]


def box(ink: np.ndarray) -> tuple[int, int, int, int]:
    """The first and last columns and rows with ink in them."""
    rows, columns = np.nonzero(ink > 0.2)
    return int(columns.min()), int(columns.max()), int(rows.min()), int(rows.max())


class TestPlaces:
    """Where a setting's letters lie."""

    def test_letters_stand_on_their_baseline(self, paper: Sheet) -> None:
        """A capital's foot is on the anchor's row and its left side is at the anchor."""
        left, right, top, foot = box(lettering_density([words("H")], paper, PLAIN))
        width, height = measure_setting(words("H"))
        assert (left, foot) == (pytest.approx(41, abs=1.5), 119)
        assert right < 40 + width
        assert top == pytest.approx(120 - height, abs=1)

    @pytest.mark.parametrize(("align", "middle"), [("start", 240), ("middle", 200), ("end", 160)])
    def test_it_is_held_where_it_is_aligned(self, paper: Sheet, align: str, middle: float) -> None:
        """A word 80 wide about, from 200, lies after it, about it or before it."""
        setting = words("HHH", 36, anchor=(200, 120), align=align)
        left, right, _, _ = box(lettering_density([setting], paper, PLAIN))
        wide = measure_setting(setting)[0]
        assert (left + right) / 2 == pytest.approx(200 + (middle - 200) / 40 * wide / 2, abs=1.5)

    def test_rows_are_a_hands_rows(self, paper: Sheet) -> None:
        """Three lines are three rows, 1.06 of the size apart, aligned on the widest."""
        block = words("HHH H HH", 40, anchor=(300, 60), align="end", lines=("HHH", "H", "HH"))
        ink = lettering_density([block], paper, PLAIN)
        for nth in range(3):
            row = ink[round(60 + nth * 42.4) - 26 : round(60 + nth * 42.4) + 2]
            _, right, _, foot = box(row)
            assert right == pytest.approx(298, abs=2)
            assert foot == pytest.approx(25, abs=1)

    def test_letters_turn_with_their_path(self, paper: Sheet) -> None:
        """Down a path that runs down the page the letters lie on their sides, their feet to its left."""
        setting = words("HH", path=[(200, 40), (200, 230)])
        left, right, top, _ = box(lettering_density([setting], paper, PLAIN))
        assert left == pytest.approx(200, abs=1)
        assert right == pytest.approx(200 + measure_setting(setting)[1], abs=1.5)
        assert top == pytest.approx(41, abs=1.5)

    def test_a_dot_stays_over_its_stem_on_a_curve(self, paper: Sheet) -> None:
        """An i is turned whole: on a slope its dot is square over its stem and not over the line."""
        slope = [(100, 200), (300, 100)]
        flat = np.concatenate(glyph_run(words("i", 80)).words[0].glyphs[0].contours)
        ink = lettering_density([words("i", 80, path=slope, align="middle")], paper, PLAIN)
        turn = math.atan2(-100, 200)
        rows, columns = np.nonzero(ink > 0.5)
        x = (columns + 0.5 - 200) * math.cos(turn) + (rows + 0.5 - 150) * math.sin(turn)
        assert np.ptp(x) == pytest.approx(np.ptp(flat[:, 0]), abs=2)

    def test_text_longer_than_its_path_runs_on(self, paper: Sheet) -> None:
        """It starts at the path's start and goes on straight past its end, whichever way it is aligned."""
        short = words("HHHH", path=[(40, 120), (60, 120)], align="end")
        long = words("HHHH", path=[(40, 120), (390, 120)])
        np.testing.assert_allclose(
            lettering_density([short], paper, PLAIN), lettering_density([long], paper, PLAIN)
        )

    def test_text_runs_on_the_way_its_path_was_going(self, paper: Sheet) -> None:
        """Past the end of a path that bends, it goes on along the last part of it, as if that were longer."""
        bent = [(40, 120), (80, 120), (92, 113)]
        short, long = (
            lettering_density([words("HHHH", path=path)], paper, PLAIN)
            for path in (bent, [*bent, (188, 57)])
        )
        np.testing.assert_allclose(short, long, atol=1e-6)

    def test_each_row_of_a_block_is_its_own_text(self, paper: Sheet) -> None:
        """A block's rows are lettered, and not its text once for each."""
        block = words("Rydal Water", anchor=(40, 60), lines=("Rydal", "Water"))
        rows = [words("Rydal", anchor=(40, 60)), words("Water", anchor=(40, 60 + 1.06 * 40))]
        whole, apart = (lettering_density(them, paper, PLAIN) for them in ([block], rows))
        np.testing.assert_allclose(whole, apart, atol=1e-6)

    def test_a_repeated_point_is_no_corner(self, paper: Sheet) -> None:
        """A path that gives a point twice is the path without it."""
        once, twice = (
            lettering_density([words(path=path)], paper, PLAIN)
            for path in ([(40, 120), (390, 100)], [(40, 120), (40, 120), (390, 100), (390, 100)])
        )
        np.testing.assert_array_equal(once, twice)

    def test_a_path_that_goes_nowhere_is_level(self, paper: Sheet) -> None:
        """Text on a path of one point given twice runs level from it, as from an anchor."""
        still, anchored = (
            lettering_density([setting], paper, PLAIN)
            for setting in (words(path=[(40, 120), (40, 120)]), words())
        )
        np.testing.assert_array_equal(still, anchored)

    def test_a_joined_face_is_bent_and_another_is_not(self, paper: Sheet) -> None:
        """Round an arc a long dash follows the line in a script, and is a straight chord in the roman."""
        turn = np.linspace(-1.2, 1.2, 90)
        arc = np.stack([200 + 60 * np.sin(turn), 180 - 60 * np.cos(turn)], 1)
        spread = {}
        for face in ("copperplate", "engraver-roman"):
            setting = words("\u2014", 60, face=face, path=arc, align="middle")
            ink = lettering_density([setting], paper, PLAIN)
            rows, columns = np.nonzero(ink > 0.5)
            spread[face] = np.ptp(np.hypot(columns + 0.5 - 200, rows + 0.5 - 180))
        assert spread["copperplate"] < 3.5
        assert spread["engraver-roman"] > 5


class TestHand:
    """Whose hand a setting is in."""

    def test_a_seed_paints_one_picture(self, paper: Sheet) -> None:
        """The same seed lays the same ink, and another seed does not."""
        first, again, other = (lettering_density([words()], paper, seed=s) for s in (3, 3, 4))
        np.testing.assert_array_equal(first, again)
        assert np.abs(first - other).max() > 0.2

    def test_adding_a_setting_moves_no_other(self, paper: Sheet) -> None:
        """A word is the same alone and after another."""
        other = words("Ambleside", 20, anchor=(200, 40))
        alone, both = (lettering_density(s, paper) for s in ([words()], [other, words()]))
        np.testing.assert_array_equal(alone[80:], both[80:])

    def test_the_same_word_elsewhere_is_written_again(self, paper: Sheet) -> None:
        """Two of one word on a page are not a stamp's."""
        ink = lettering_density([words(), words(anchor=(200, 120))], paper, PENNED)
        assert np.abs(ink[:, 30:180] - ink[:, 190:340]).max() > 0.3

    @pytest.mark.parametrize("scale", [1 / 3, 1 / 5, 1 / 2, 2])
    def test_a_place_is_the_same_place_at_any_scale(self, scale: float) -> None:
        """A centre on a half pixel names the same hand on a proof as on the print."""
        for x in np.arange(0, 300, 0.5):
            assert _place_key((x * scale, 7.5 * scale), scale) == _place_key((x, 7.5), 1.0)

    @pytest.mark.parametrize("inking", [ENGRAVED, PENNED, PENCILLED], ids=["ink", "pen", "pencil"])
    def test_a_proof_is_the_print_seen_smaller(self, inking: InkingStyle) -> None:
        """At a quarter of the size the letters are where the print's are, in the same weight of ink."""
        full = Sheet(w=400, h=240, gran_px=3, seed=4)
        small = Sheet(w=100, h=60, gran_px=3, seed=4, scale=0.25)
        setting = words("Glaslyn", 60, face="notebook-cursive")
        shrunk = replace(setting, size=15, anchor=(10, 30))
        print_ink = lettering_density([setting], full, inking)
        print_ink = print_ink.reshape(60, 4, 100, 4).mean((1, 3))
        proof = lettering_density([shrunk], small, inking)
        assert proof.sum() == pytest.approx(print_ink.sum(), rel=0.1)
        assert np.corrcoef(print_ink.ravel(), proof.ravel())[0, 1] > 0.97


class TestDips:
    """When a pen is dipped."""

    def test_a_pen_is_dipped_before_a_word_and_never_in_one(self) -> None:
        """Along a page of words each goes on from the last or starts a dip, and none outruns one."""
        run = glyph_run(words("Found in the hedge above the river petals five pale falling " * 3))
        dips = _dips(run, 40, PENNED, 5)
        starts = [word.start / 40 for word in run.words]
        fresh = 0
        for nth in range(1, len(dips)):
            on = dips[nth - 1] + starts[nth] - starts[nth - 1]
            assert dips[nth] in (0, pytest.approx(on))
            fresh += dips[nth] == 0
        assert fresh >= 5
        ends = [d + (w.end - w.start) / 40 for d, w in zip(dips, run.words, strict=True)]
        assert max(ends[1:]) <= 16 * 1.2

    def test_a_word_longer_than_a_dip_is_written_on_one(self) -> None:
        """Nothing is dipped for twice, however little a dip carries."""
        run = glyph_run(words("Windermere Ambleside"))
        assert _dips(run, 40, replace(PENNED, dip_em=1), 5)[1] == 0


class TestPicture:
    """What `inscribe` does to a picture."""

    def test_the_picture_passed_in_is_left(self, paper: Sheet) -> None:
        """The result is another array of its own type, darker where the letters are and nowhere else."""
        image = np.full((240, 400, 3), 0.9, np.float32)
        out = inscribe(image, [words()], paper)
        assert (image == np.float32(0.9)).all()
        assert out.dtype == np.float32
        changed = np.any(out != image, axis=2)
        np.testing.assert_array_equal(changed, lettering_density([words()], paper) > 0)

    @pytest.mark.parametrize(
        ("given", "got"),
        [(np.float64, np.float64), (np.float16, np.float32)],
        ids=["double", "half"],
    )
    def test_the_result_is_no_coarser_than_float32(
        self, paper: Sheet, given: type[np.floating], got: type[np.floating]
    ) -> None:
        """A finer picture keeps its type and a coarser one is made `float32`, as the ink alone is."""
        assert inscribe(np.ones((240, 400, 3), given), [words()], paper).dtype == got
        assert lettering_density([words()], paper).dtype == np.float32

    def test_the_ink_is_the_inking_s_or_the_setting_s(self, paper: Sheet) -> None:
        """A setting is laid in the inking's colour unless it names one of its own."""
        white = np.ones((240, 400, 3), np.float32)
        solid = replace(PLAIN, ink="#ff0000")
        red = inscribe(white, [words()], paper, solid)
        blue = inscribe(white, [words(ink="#0000ff")], paper, solid)
        at = np.unravel_index(np.argmax(lettering_density([words()], paper, PLAIN)), (240, 400))
        np.testing.assert_allclose(red[at], [1, 0, 0], atol=1e-6)
        np.testing.assert_allclose(blue[at], [0, 0, 1], atol=1e-6)

    def test_what_runs_off_the_sheet_is_cut(self, paper: Sheet) -> None:
        """A word half off is half there, and one wholly off leaves the picture as it was."""
        image = np.ones((240, 400, 3), np.float32)
        half = lettering_density([words(anchor=(360, 120))], paper)
        assert half[:, 396:].max() > 0.5
        np.testing.assert_array_equal(
            inscribe(image, [words(anchor=(900, 120)), words("")], paper), image
        )

    @pytest.mark.parametrize("shape", [(240, 400), (240, 400, 4), (400, 240, 3)])
    def test_a_picture_that_is_not_the_sheet_s_is_refused(
        self, paper: Sheet, shape: tuple[int, ...]
    ) -> None:
        """The refusal gives the shape it wanted and the one it got."""
        with pytest.raises(ValueError, match=r"\(240, 400, 3\), got"):
            inscribe(np.ones(shape, np.float32), [words()], paper)

    def test_a_map_s_ink_is_refused(self, paper: Sheet) -> None:
        """A token only a map knows is no colour here."""
        with pytest.raises(ValueError, match="water"):
            inscribe(np.ones((240, 400, 3), np.float32), [words(ink="water")], paper)


class TestHandsRefusal:
    """What a hand does with a setting made for `inscribe`."""

    @pytest.mark.parametrize(
        "how",
        [{"face": "copperplate"}, {"small_caps": True}, {"rise": 0.3}, {"word_space": 0.3}],
        ids=lambda h: next(iter(h)),
    )
    def test_a_hand_refuses_what_it_would_not_write(self, how: dict[str, object]) -> None:
        """A face, small capitals, a rise or a word space is refused by name of the function that sets them."""
        setting = Setting("a", 20, anchor=(0, 0), **how)  # ty: ignore[invalid-argument-type]
        with pytest.raises(ValueError, match="with inscribe"):
            Hand(FaceStyle(), HandStyle()).write(setting, keyed_rng(1))


class TestAxis:
    """An axis lettered in a period face."""

    @pytest.mark.parametrize("turned", ["level", "along", "across"])
    @pytest.mark.parametrize("side", [1, -1])
    @pytest.mark.parametrize("inking", [ENGRAVED, PENNED], ids=["engraved", "penned"])
    def test_its_labels_are_clear_of_its_ticks(
        self, paper: Sheet, turned: Turned, side: int, inking: InkingStyle
    ) -> None:
        """In the engraver's italic, no ink of a label comes within two pixels of the line or a tick."""
        style = TickStyle(side=1 if side == 1 else -1, turned=turned)
        pattern = words("", 20, face="engraver-italic")
        labels = [(40.0, "1700"), (160.0, "1740"), (280.0, "1780")]
        made = axis(labels, [(40, 120), (360, 120)], pattern, style=style)
        assert {word.face for word in made.words} == {"engraver-italic"}
        ink = lettering_density(made.words, paper, inking)
        assert ink.max() > 0.7
        assert ink[116:124].max() == 0
        for tick in made.ticks:
            (x, _), y = tick[0], sorted(tick[:, 1])
            assert ink[int(y[0]) - 2 : int(y[1]) + 2, int(x) - 2 : int(x) + 3].max() == 0
