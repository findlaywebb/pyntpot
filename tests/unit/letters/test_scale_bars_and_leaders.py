"""Scale bars and leaders: where a bar's cells and strokes are, and where a line leaves its note."""

import numpy as np
import pytest

from pyntpot.letters.labelled_lines import TickStyle, leader, scale_bar
from pyntpot.letters.setting import Align, Setting

LEVEL = [(100.0, 50.0), (300.0, 50.0)]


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
