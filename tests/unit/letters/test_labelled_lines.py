"""Axes, scale bars and leaders: where a tick stands and where its label sits."""

import dataclasses
import math

import numpy as np
import pytest

from pyntpot.letters.glyph_run import measure_setting
from pyntpot.letters.labelled_lines import LabelledLines, TickStyle, axis, leader, scale_bar
from pyntpot.letters.setting import Align, Setting

LEVEL = [(100.0, 50.0), (300.0, 50.0)]
DOWN = [(100.0, 50.0), (100.0, 250.0)]


def ring(radius: float, turns: float = 1.0) -> np.ndarray:
    """A circle about (1000, 1000), clockwise on the page from its top."""
    turn = np.linspace(0, 2 * math.pi * turns, 1441)
    return np.stack([1000 + radius * np.sin(turn), 1000 - radius * np.cos(turn)], axis=1)


def middle(setting: Setting) -> tuple[float, float]:
    """The middle point of a setting's path."""
    path = np.array(setting.path)
    x, y = path[len(path) // 2]
    return float(x), float(y)


def reading(setting: Setting) -> np.ndarray:
    """The way a setting's words read at the middle of its path."""
    path = np.array(setting.path)
    at = len(path) // 2
    way = path[at] - path[at - 1]
    return way / np.hypot(*way)


class TestTicks:
    """Where the ticks stand."""

    def test_a_tick_stands_at_each_label(self) -> None:
        """Below a level axis, 8 pixels long, and one with no text is 0.55 as long."""
        made = axis([(0, "0"), (50, ""), (100, "10")], LEVEL, 20)
        assert [tick.tolist() for tick in made.ticks] == [
            [[100, 50], [100, 58]],
            [[200, 50], [200, 58]],
            [[150, 50], [150, 54.4]],
        ]
        assert [line.tolist() for line in made.rules] == [[[100, 50], [300, 50]]]
        assert [word.text for word in made.words] == ["0", "10"]

    def test_ticks_can_stand_between_the_labels(self) -> None:
        """Names at the middles and ticks at the boundaries, on the other side at -1."""
        style = TickStyle(side=-1, tick_px=10)
        made = axis([(50, "May"), (150, "June")], LEVEL, 20, ticks_at=[0, 100, 200], style=style)
        assert [tick[:, 0].tolist() for tick in made.ticks] == [[100] * 2, [200] * 2, [300] * 2]
        assert {tuple(tick[:, 1]) for tick in made.ticks} == {(50, 40)}
        assert [word.anchor for word in made.words] == [(150, 33), (250, 33)]

    def test_no_length_is_no_tick(self) -> None:
        """An axis can have labels alone."""
        assert not axis([(10, "a")], LEVEL, 20, style=TickStyle(tick_px=0)).ticks


class TestPlaces:
    """Where a label sits."""

    @pytest.mark.parametrize(
        ("along", "side", "anchor", "align"),
        [
            (LEVEL, 1, (150, 79), "middle"),
            (LEVEL, -1, (150, 35), "middle"),
            (DOWN, 1, (85, 107), "end"),
            (DOWN, -1, (115, 107), "start"),
        ],
        ids=["under", "over", "left", "right"],
    )
    def test_a_level_label_faces_its_tick(
        self, along: list[tuple[float, float]], side: int, anchor: tuple[float, float], align: str
    ) -> None:
        """Type of 20 on ticks of 8: its capitals hang below, stand above, or are level beside."""
        style = TickStyle(side=1 if side == 1 else -1)
        (word,) = axis([(50, "10")], along, 20, style=style).words
        assert word.anchor == pytest.approx(anchor)
        assert word.align == align

    def test_a_gap_is_from_the_ticks_end(self) -> None:
        """A gap of 2 brings the label nearer, and one under 0 sets it back between the ticks."""
        for gap, foot in ((2.0, 74), (-8.0, 64)):
            style = TickStyle(gap_px=gap)
            assert axis([(50, "10")], LEVEL, 20, style=style).words[0].anchor == (150, foot)

    def test_months_round_a_disc_are_never_upside_down(self) -> None:
        """Set along a circle, each reads left to right: outward over the top and inward round the foot."""
        style = TickStyle(side=-1, tick_px=0, gap_px=5, turned="along")
        spots = [(2 * math.pi * 300 * (k + 0.5) / 12, "March") for k in range(12)]
        words = axis(spots, ring(300), 20, style=style).words
        assert all(reading(word)[0] > 0 for word in words)
        away = [math.dist(middle(word), (1000, 1000)) for word in words]
        assert away[:3] + away[-3:] == pytest.approx([305] * 6, abs=0.1)
        assert away[3:9] == pytest.approx([319] * 6, abs=0.1)
        assert {word.align for word in words} == {"middle"}

    def test_words_inside_a_circle_change_the_other_way(self) -> None:
        """On its inner side a label at the top hangs in from the line, and one at the foot stands in."""
        style = TickStyle(side=1, tick_px=4, gap_px=6, turned="along")
        top, foot = axis([(0, "N"), (math.pi * 300, "S")], ring(300), 20, style=style).words
        assert middle(top) == pytest.approx((1000, 1000 - 300 + 24), abs=0.1)
        assert middle(foot) == pytest.approx((1000, 1000 + 300 - 10), abs=0.1)

    def test_numbers_across_an_axis_run_from_their_ticks(self) -> None:
        """Across a level axis they read up the page; round a circle they read outward or inward."""
        across = TickStyle(turned="across")
        under, over = (
            axis([(50, "10")], LEVEL, 20, style=dataclasses.replace(across, side=side)).words[0]
            for side in (1, -1)
        )
        assert under.align == "end"
        assert under.path is not None
        assert under.path[-1] == pytest.approx((157, 65))
        assert over.align == "start"
        assert over.path is not None
        assert over.path[0] == pytest.approx((157, 35))
        assert reading(under) == pytest.approx([0, -1])
        spots = [(2 * math.pi * 300 * k / 8, "1") for k in range(8)]
        words = axis(spots, ring(300), 20, style=dataclasses.replace(across, side=-1)).words
        assert all(reading(word)[0] > -0.02 for word in words)
        assert [word.align for word in words[1:4]] == ["start"] * 3
        assert [word.align for word in words[5:]] == ["end"] * 3

    def test_a_label_near_an_end_keeps_its_middle(self) -> None:
        """Its path runs on past the end of the axis, so a long word is still centred on its tick."""
        style = TickStyle(turned="along")
        (word,) = axis([(0, "September")], LEVEL, 20, style=style).words
        assert middle(word) == pytest.approx((100, 79))
        assert word.path is not None
        assert word.path[-1][0] - word.path[0][0] > 9 * 20

    def test_an_axis_may_bend(self) -> None:
        """Past a corner a tick stands on the second leg, to the right of it."""
        made = axis([(50, "a"), (130, "b")], [(0, 0), (100, 0), (100, 100)], 20)
        assert made.ticks[1].tolist() == [[100, 30], [92, 30]]
        assert made.words[1].align == "end"


class TestShowpieces:
    """The labels that four of the showpieces place by hand, within two pixels."""

    def test_the_dark_hours(self) -> None:
        """January over the panel, set back between the ticks, and six o'clock down its side."""
        months = TickStyle(side=-1, tick_px=22, gap_px=-17)
        top = axis(
            [(81.3, "January")], [(187, 241), (2101, 241)], 27, ticks_at=[162.6], style=months
        )
        assert top.words[0].anchor == pytest.approx((268.3, 236), abs=2)
        assert top.ticks[0] == pytest.approx(np.array([[349.6, 241], [349.6, 219]]), abs=0.1)
        hours = TickStyle(tick_px=9, gap_px=7)
        down = axis([(236.5, "18:00")], [(183, 253), (183, 1199)], 27, style=hours)
        assert down.words[0].anchor == pytest.approx((167, 498.5), abs=2)
        assert down.words[0].align == "end"

    def test_the_prelude(self) -> None:
        """The name of a line of the stave, to its left."""
        style = TickStyle(tick_px=0, gap_px=14)
        (name,) = axis([(300, "C4")], [(200, 100), (200, 900)], 23, style=style).words
        assert name.anchor == pytest.approx((186, 407), abs=2)

    def test_the_hachures(self) -> None:
        """A kilometre between its ticks, over the bar."""
        style = TickStyle(side=-1, tick_px=8.8, gap_px=8.8)
        (far,) = axis(
            [(150, "1 km")], [(500, 900), (800, 900)], 27, ticks_at=[0, 300], style=style
        ).words
        assert far.anchor == pytest.approx((650, 882.4), abs=2)

    def test_the_star_chart(self) -> None:
        """The months round its rim, at 30 degrees and, turned about, at 150."""
        style = TickStyle(side=-1, tick_px=0, gap_px=3.6, turned="along")
        spots = [(898 * math.radians(ra), "October") for ra in (30, 150)]
        upper, lower = axis(spots, ring(898), 36, style=style).words
        assert middle(upper) == pytest.approx((1450.8, 219.2), abs=2)
        assert middle(lower) == pytest.approx((1462.5, 1801.1), abs=2)


class TestNamedFaces:
    """A setting that names its face is stood by how tall that face is."""

    @pytest.mark.parametrize("face", ["quick-cursive", "engraver-roman"], ids=str)
    def test_figures_beside_an_axis_are_level_with_their_tick(self, face: str) -> None:
        """Half the figures' own height is under the tick, though one face's are a third shorter."""
        pattern = Setting("", 40, anchor=(0, 0), face=face)
        (word,) = axis([(50, "1786")], [(100, 0), (100, 200)], pattern).words
        assert word.anchor is not None
        assert word.anchor[1] - measure_setting(word)[1] / 2 == pytest.approx(50)

    def test_labels_along_an_axis_share_a_baseline(self) -> None:
        """May has no letter as tall as July's, and is not hung higher for it."""
        pattern = Setting("", 40, anchor=(0, 0), face="quick-cursive")
        july, may = axis([(20, "July"), (90, "may")], LEVEL, pattern).words
        assert july.anchor is not None and may.anchor is not None
        assert july.anchor[1] == may.anchor[1]
        tall = measure_setting(july)[1]
        assert july.anchor[1] - tall == pytest.approx(LEVEL[0][1] + 8 + 0.35 * 40)

    def test_a_note_is_led_off_from_halfway_up_its_letters(self) -> None:
        """The leader starts at half the height of the note as its face sets it."""
        note = Setting("may", 40, anchor=(100, 100), face="quick-cursive")
        (line,) = leader(note, (0, 80)).rules
        assert line[0, 1] == pytest.approx(100 - measure_setting(note)[1] / 2)

    def test_a_note_of_two_lines_is_led_off_from_its_first(self) -> None:
        """The second line's taller letters do not lift the leader."""
        note = Setting("may", 40, anchor=(100, 100), face="quick-cursive")
        two = dataclasses.replace(note, lines=("may", "July"))
        assert leader(two, (0, 80)).rules[0].tolist() == leader(note, (0, 80)).rules[0].tolist()


class TestPattern:
    """What the labels are written in is the caller's."""

    def test_everything_but_the_text_and_place_is_carried(self) -> None:
        """Every other field of the pattern is on every label, and the pattern is not changed."""
        pattern = Setting(
            "x", 18.0, anchor=(1, 2), align="end", slant=0.2, tracking=0.1, ink="#224466",
            lines=("x", "y"), backing_wash=False,
        )  # fmt: skip
        placed = {"text", "anchor", "path", "align", "lines"}
        for turned in ("level", "along", "across"):
            (word,) = axis([(50, "10")], LEVEL, pattern, style=TickStyle(turned=turned)).words
            for field in dataclasses.fields(Setting):
                if field.name not in placed:
                    assert getattr(word, field.name) == getattr(pattern, field.name)
            assert word.text == "10"
            assert word.lines == ()
        assert pattern.anchor == (1, 2)

    def test_a_bare_size_is_a_plain_setting(self) -> None:
        """A number is the type size, and the rest is as `Setting` has it."""
        (word,) = axis([(50, "10")], LEVEL, 20).words
        assert word == Setting("10", 20, anchor=(150.0, 79.0), align="middle")


class TestScaleBar:
    """A bar cut into cells."""

    def test_every_other_cell_is_filled(self) -> None:
        """Three cells of 40: the first and third are filled, inside the outline and off its lines."""
        made = scale_bar([(0, "0"), (120, "3 km")], (10, 90), 20, ticks_at=[0, 40, 80, 120])
        assert {tuple(line[:, 0]) for line in made.fill} == {(10, 50), (90, 130)}
        depths = sorted({line[0, 1] for line in made.fill})
        assert 90 < depths[0] < depths[-1] < 96
        assert max(np.diff(depths)) <= 0.8
        assert len(made.rules) == 2 + 4
        assert made.rules[1].tolist() == [[10, 96], [130, 96]]

    def test_a_cell_is_filled_evenly_from_edge_to_edge(self) -> None:
        """Seven strokes three quarters of a pixel apart, as far from either edge of a bar 6 deep."""
        made = scale_bar([(0, "0"), (40, "1")], (10, 90), 20)
        assert [line[0, 1] for line in made.fill] == pytest.approx(
            [90.75 + 0.75 * k for k in range(7)]
        )
        assert scale_bar([(0, "0"), (40, "1")], (10, 90), 20, height_px=0.5).fill == []

    def test_a_bar_may_start_away_from_nought(self) -> None:
        """Its rails, its uprights and its ticks are where the cells end, wherever the label is."""
        made = scale_bar([(60, "2 km")], (10, 90), 20, ticks_at=[20, 60, 100])
        assert [line.tolist() for line in made.rules] == [
            [[30, 90], [110, 90]],
            [[30, 96], [110, 96]],
            *([[x, 90], [x, 96]] for x in (30, 70, 110)),
        ]
        assert [tick[0, 0] for tick in made.ticks] == [30, 70, 110]

    @pytest.mark.parametrize(
        ("labels", "at"),
        [([(100, "km")], [110]), ([(0, "0")], [10]), ([], [])],
        ids=["past-the-last-tick", "at-the-first-alone", "none"],
    )
    def test_labels_may_be_anywhere_along_it(
        self, labels: list[tuple[float, str]], at: list[float]
    ) -> None:
        """A label past the last cell is lettered, and the bar has all its ticks with one label or none."""
        made = scale_bar(labels, (10, 90), 20, ticks_at=[0, 40, 80])
        assert [word.anchor and word.anchor[0] for word in made.words] == at
        assert len(made.ticks) == 3

    def test_its_labels_stand_over_it(self) -> None:
        """By default, on short ticks, and the bar is on the other side of its line from them."""
        made = scale_bar([(50, "1 km")], (10, 90), 20, ticks_at=[0, 100])
        assert made.words[0].anchor == pytest.approx((60, 90 - 4 - 7))
        assert {tuple(tick[:, 1]) for tick in made.ticks} == {(90, 86)}
        under = scale_bar([(50, "1 km")], (10, 90), 20, ticks_at=[0, 100], style=TickStyle())
        assert under.rules[1][0, 1] == 84
        assert under.words[0].anchor == pytest.approx((60, 90 + 8 + 7 + 14))

    def test_one_tick_is_no_bar(self) -> None:
        """A bar has two ends."""
        for labels in ([], [(0, "0")], [(10, "0"), (10, "1")]):
            with pytest.raises(ValueError, match="first tick to its last"):
                scale_bar(labels, (0, 0), 20)


class TestLeader:
    """A line from a note to what it names."""

    @pytest.mark.parametrize(
        ("align", "to", "start"),
        [
            ("start", (20, 200), (95, 93)),
            ("end", (300, 20), (105, 93)),
            ("middle", (100, 0), (100, 81)),
            ("middle", (100, 200), (100, 112)),
            ("middle", (180, 92), (100, 81)),
            ("middle", (180, 94), (100, 112)),
        ],
        ids=["left", "right", "above", "below", "just-above-the-middle", "just-below-it"],
    )
    def test_it_leaves_the_side_the_words_are_aligned_on(
        self, align: Align, to: tuple[float, float], start: tuple[float, float]
    ) -> None:
        """Halfway up the capitals to the left or the right, or from over or under a centred note."""
        note = Setting("the col", 20, anchor=(100, 100), align=align)
        made = leader(note, to)
        assert made.words == [note]
        assert made.rules[0][0] == pytest.approx(start)
        assert made.rules[0][-1] == pytest.approx(to)
        assert len(made.rules[0]) == 2
        assert made.lines == made.rules

    def test_it_can_bow(self) -> None:
        """Its middle is off the straight by the bend, to the right of its way."""
        made = leader(Setting("a", 20, anchor=(100, 100), align="end"), (205, 93), bend_px=12)
        assert made.rules[0][8] == pytest.approx([155, 105])

    def test_words_on_a_path_have_no_side(self) -> None:
        """A note along a path is refused, and so is a line of no length."""
        with pytest.raises(ValueError, match="follow a path"):
            leader(Setting("a", 20, path=LEVEL), (0, 0))
        with pytest.raises(ValueError, match="nowhere"):
            leader(Setting("a", 20, anchor=(100, 107), align="end"), (105, 100))


class TestWhole:
    """The strokes together, and at another size."""

    def test_its_lines_are_every_stroke(self) -> None:
        """The rules, the ticks and the fill, in that order."""
        made = scale_bar([(0, "0"), (40, "1")], (10, 90), 20)
        assert len(made.lines) == len(made.rules) + len(made.ticks) + len(made.fill)
        assert made.lines[0] is made.rules[0]
        assert made.lines[-1] is made.fill[-1]

    def test_twice_the_size_is_everything_doubled(self) -> None:
        """Strokes, places and type all double, for a level label and for one along its axis."""
        for turned in ("level", "along"):
            style = TickStyle(turned=turned)
            made = axis([(50, "10")], LEVEL, 20, style=style)
            large = made.scaled(2)
            double = axis(
                [(100, "10")], 2 * np.array(LEVEL), 40, style=TickStyle(tick_px=16, turned=turned)
            )
            assert isinstance(large, LabelledLines)
            for one, other in zip(large.lines, double.lines, strict=True):
                assert one == pytest.approx(other)
            assert large.words[0].size == 40
            for name in ("anchor", "path"):
                one, other = getattr(large.words[0], name), getattr(double.words[0], name)
                assert (one is None) == (other is None)
                assert one is None or np.array(one) == pytest.approx(np.array(other))

    def test_a_bar_at_twice_the_size_is_filled_as_far(self) -> None:
        """The strokes that fill a cell double with its outline."""
        made = scale_bar([(0, "0"), (40, "1")], (10, 90), 20)
        for one, other in zip(made.scaled(2).fill, made.fill, strict=True):
            assert one == pytest.approx(2 * other)


class TestRefusals:
    """What is no axis."""

    @pytest.mark.parametrize("at", [-1.0, 200.1])
    def test_a_value_off_the_axis_is_refused(self, at: float) -> None:
        """For a label and for a tick, and the message gives the axis's length."""
        with pytest.raises(ValueError, match="200 long"):
            axis([(at, "a")], LEVEL, 20)
        with pytest.raises(ValueError, match="200 long"):
            axis([(10, "a")], LEVEL, 20, ticks_at=[at])

    def test_a_rounding_error_past_the_end_is_not(self) -> None:
        """A label at a sum of tenths stands at the end."""
        made = axis([(200 + 1e-9, "a")], LEVEL, 20)
        assert made.ticks[0][0] == pytest.approx([300, 50])

    @pytest.mark.parametrize(
        ("along", "says"),
        [([(1, 1)], "shape"), ([(1, 1, 1), (2, 2, 2)], "shape"), ([(1, 1), (1, 1)], "length"),
         ([(1, 1), (math.nan, 1)], "finite")],
        ids=["point", "three", "still", "nan"],
    )  # fmt: skip
    def test_a_path_that_is_none_is_refused(
        self, along: list[tuple[float, ...]], says: str
    ) -> None:
        """The message says what is wrong with it."""
        with pytest.raises(ValueError, match=says):
            axis([(0, "a")], np.array(along), 20)
