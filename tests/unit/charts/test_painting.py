"""The painter: the order things are laid in, the grid that stops, a proof, and values read back off the paint."""

import logging
from dataclasses import dataclass, replace

import numpy as np
import pytest

from pyntpot.charts import (
    COPPER_ENGRAVING,
    GOUACHE,
    LITHOGRAPH,
    Bars,
    Chart,
    Coloured,
    Curve,
    Drawn,
    Grid,
    Inked,
    Linear,
    Manner,
    Panel,
    Striped,
    chart_layers,
    paint_chart,
)
from pyntpot.ink import Colour, resized, rgb
from pyntpot.letters import Setting, measure_setting

PANEL = Panel((40, 40, 360, 240), across=Linear(0, 10), up=Linear(0, 20))
#: A manner with no plate mark, for charts a few hundred pixels across.
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)


def _box(left: float, top: float, right: float, bottom: float) -> np.ndarray:
    return np.array([(left, top), (right, top), (right, bottom), (left, bottom)], float)


def test_ink_is_over_colour_whatever_the_order_of_the_parts() -> None:
    """A line given before the shape that covers it is as black as one given after."""
    line = Drawn(lines=[Inked([np.array([[50, 100], [150, 100]])], "heavy")])
    shape = Drawn(colours=[Coloured([_box(40, 60, 160, 140)], "#e0a838")])
    first, last = (
        paint_chart(Chart((200, 200), parts, manner=PLAIN))
        for parts in ((line, shape), (shape, line))
    )
    assert np.array_equal(first, last)
    assert first[100, 100].max() < 0.35
    assert first[80, 100, 2] < first[20, 100, 2] - 0.1


@pytest.mark.parametrize("manner", [COPPER_ENGRAVING, LITHOGRAPH], ids=["engraving", "lithograph"])
def test_a_value_is_read_back_off_the_painted_line(manner) -> None:
    """In every column the line's middle is within the hand's stated stray of the value it stands for."""
    values = [3, 11, 7, 18, 12, 14]
    line = Curve(PANEL, range(0, 11, 2), values, colour="")
    layers = chart_layers(Chart((400, 300), [line], manner=manner), seed=3)
    density = layers.ink[0][0]
    columns = np.arange(45, 355, 5)
    middle = (density[:, columns] * (np.arange(300)[:, None] + 0.5)).sum(axis=0) / density[
        :, columns
    ].sum(axis=0)
    _, read = PANEL.read(np.stack([columns + 0.5, middle], axis=1))
    exact = np.interp((columns + 0.5 - 40) / 32, range(0, 11, 2), values)
    per_px = 20 / 200
    slope = np.hypot(1, np.gradient(exact) / per_px / 5)
    assert np.abs(read - exact).max() <= manner.stray_px * per_px * slope.max()


def test_a_grid_stops_at_a_bar_and_round_a_word() -> None:
    """A level line has no ink inside the bar or about the word, and has some between them."""
    parts = [
        Grid(PANEL, across=(), up=[10]),
        Bars(PANEL, [1], [15], wide=2, shaded=False),
        Drawn(words=[Setting("Trade", 24, anchor=(260, 146), align="middle")]),
    ]
    layers = chart_layers(Chart((400, 300), parts, manner=PLAIN))
    row = layers.ink[0][0][138:143].max(axis=0)
    assert row[80:128].max() < 0.05
    assert row[235:285].max() < 0.05
    assert row[150:210].min() > 0.2


def test_parts_with_no_colour_take_the_pots_in_turn() -> None:
    """Two lines have different stripes, and a colour asked for is not given to the next."""
    lines = [
        Curve(PANEL, [0, 10], [1, 2]),
        Curve(PANEL, [0, 10], [2, 3], colour=PLAIN.pots[1]),
        Curve(PANEL, [0, 10], [3, 4]),
    ]
    drawn = Chart((400, 300), lines, manner=PLAIN).drawn()
    assert [part.stripes[0].colour for part in drawn] == list(PLAIN.pots[:3])


def test_the_title_is_over_the_chart_and_the_note_under_it() -> None:
    """Both are in the clear, whatever the panel's box."""
    chart = Chart((400, 300), [Grid(PANEL)], title="Trade", note="In tons.", manner=PLAIN)
    title, note = chart.drawn()[-2:]
    feet = [word.anchor[1] for part in (title, note) for word in part.words if word.anchor]
    assert 0 < feet[0] < 40
    assert 240 < feet[1] < 300


def test_a_title_keeps_off_the_page_s_edge_and_off_the_chart() -> None:
    """Its capitals are under a margin of 13.5 pixels, a share of the page's height, and over the grid at 40."""
    (title,) = Chart((400, 300), [Grid(PANEL)], title="Trade", manner=PLAIN).drawn()[-1].words
    assert title.anchor is not None
    foot = title.anchor[1]
    assert foot - measure_setting(title)[1] - 13.5 > 3
    assert 40 - foot > 3


def test_a_note_of_many_rows_is_made_to_fit_under_the_chart() -> None:
    """Three rows in the 46 pixels from the grid to the margin are set smaller, tails and all."""
    text = "In tons.\nBy sea.\nBy land."
    rows = Chart((400, 300), [Grid(PANEL)], note=text, manner=PLAIN).drawn()[-1].words
    first, last = rows[0], rows[-1]
    assert first.anchor is not None
    assert last.anchor is not None
    assert first.anchor[1] - 0.72 * first.size > 240
    assert last.anchor[1] + 0.22 * last.size < 300 - 13.5


def test_layers_take_ink_of_the_caller_s_own() -> None:
    """What is added to the ink is over the colour and under the letters."""
    shape = Drawn(colours=[Coloured([_box(20, 20, 180, 180)], "#e0a838")])
    layers = chart_layers(Chart((200, 200), [shape], manner=PLAIN))
    before = layers.composited()
    mine = np.zeros((200, 200), np.float32)
    mine[90:110, 90:110] = 1
    layers.ink.append((mine, np.array([0.0, 0.0, 1.0], np.float32)))
    after = layers.composited()
    assert after[100, 100].tolist() == [0, 0, 1]
    assert np.array_equal(after[:80], before[:80])


def test_a_proof_is_the_picture_made_smaller() -> None:
    """At half the size every line and shape is where the picture has it."""
    parts = [
        Grid(PANEL),
        Bars(PANEL, range(6), [4, 9, 14, 6, 12, 0]),
        Curve(PANEL, [0, 10], [18, 2]),
    ]
    chart = Chart((400, 300), parts, manner=PLAIN)
    whole, proof = (paint_chart(chart, scale=scale, seed=5).mean(axis=2) for scale in (1, 0.5))
    brought_down = resized(whole.astype(np.float32), w=200, h=150)
    assert np.corrcoef(brought_down.ravel(), proof.ravel())[0, 1] > 0.95


def test_the_same_seed_paints_the_same_chart() -> None:
    """Twice over it is the same to the bit, and another seed is another hand."""
    chart = Chart(
        (200, 200), [Curve(Panel((20, 20, 180, 180), Linear(0, 1)), [0, 1], [0, 1])], manner=PLAIN
    )
    first, again, other = (paint_chart(chart, seed=seed) for seed in (1, 1, 2))
    assert np.array_equal(first, again)
    assert not np.array_equal(first, other)


def test_no_colour_is_laid_under_a_stripe_or_a_solid_shape() -> None:
    """Thin colour over colour is mud, so a tint leaves bare the place of a stripe and of a bar."""
    under = Drawn(colours=[Coloured([_box(20, 20, 180, 180)], "#e0a838")])
    bar = Drawn(colours=[Coloured([_box(40, 40, 80, 160)], "#b3243c", solid=True)])
    stripe = Drawn(stripes=[Striped([np.array([(100.0, 100), (170, 100)])], "#4f86a0", 12)])
    layers = chart_layers(Chart((200, 200), [under, bar, stripe], manner=PLAIN))
    yellow, red, blue = (np.asarray(density) for density, *_ in layers.colour)
    assert np.minimum(yellow, red)[45:155, 45:75].max() < 0.02
    assert np.minimum(yellow, blue)[98:103, 105:165].max() < 0.05
    assert yellow[50, 140] > 0.1


def test_thin_colours_lie_on_one_another_when_neither_is_solid() -> None:
    """Two tints that are not solid are glazed, as two washes are."""
    both = [
        Drawn(colours=[Coloured([_box(20, 20, 180, 180)], each)]) for each in ("#e0a838", "#4f86a0")
    ]
    layers = chart_layers(Chart((200, 200), both, manner=PLAIN))
    assert min(float(np.asarray(density)[100, 100]) for density, *_ in layers.colour) > 0.1


def test_a_credit_is_small_at_the_foot_and_the_note_over_it() -> None:
    """The two are apart, both under the chart and both on the page."""
    chart = Chart(
        (800, 600),
        [Grid(Panel((80, 80, 720, 440), Linear(0, 10)))],
        note="In tons.",
        credit="By the Board.",
    )
    note, credit = (part.words[0] for part in chart.drawn()[-2:])
    assert note.anchor is not None
    assert credit.anchor is not None
    assert 440 < note.anchor[1] < credit.anchor[1] - credit.size < 580
    assert credit.size < note.size


def test_a_wash_laid_evenly_is_as_dark_all_over() -> None:
    """Block by block an even wash strays from its mean by less than a third of what one left to pool does."""
    strays = []
    for even in (True, False):
        colour = Coloured([_box(20, 20, 580, 380)], "#4f86a0", strength=2.5, even=even)
        layers = chart_layers(Chart((600, 400), [Drawn(colours=[colour])], manner=PLAIN))
        blocks = np.asarray(layers.colour[0][0])[40:360, 40:560].reshape(8, 40, 13, 40)
        means = blocks.mean(axis=(1, 3))
        strays.append(means.std() / means.mean())
    assert strays[0] < strays[1] / 3


class TestDrawingBoard:
    """Body colour and ruled capitals."""

    def test_colour_covers_and_is_streaked_the_way_it_is_brushed(self) -> None:
        """A level bar's colour changes more from row to row than along a row, and lets hardly any paper through."""
        bar = Coloured(
            [_box(20, 20, 380, 80)], "#b0182f", brushed=np.array([(20.0, 50), (380, 50)])
        )
        layers = chart_layers(Chart((400, 100), [Drawn(colours=[bar])], manner=GOUACHE))
        density = np.asarray(layers.colour[0][0])[30:70, 150:350]
        assert density.min() > 0.6
        assert density.mean(axis=1).std() > 2 * density.mean(axis=0).std()

    def test_a_word_is_ruled_where_its_face_would_have_it(self) -> None:
        """Its ink begins and ends where the word measures, and stands on its foot."""
        word = Setting("Workers", 24, anchor=(60, 100), face="engraver-roman")
        layers = chart_layers(Chart((300, 140), [Drawn(words=[word])], manner=GOUACHE))
        rows, columns = np.nonzero(layers.words[0][0] > 0.3)
        assert columns.min() == pytest.approx(60, abs=5)
        assert columns.max() == pytest.approx(60 + measure_setting(word)[0], abs=5)
        assert (rows.min(), rows.max()) == (
            pytest.approx(100 - 0.66 * 24, abs=3),
            pytest.approx(100, abs=3),
        )

    @pytest.mark.parametrize("size", [17.0, 20.0, 25.0, 30.3])
    def test_a_character_alone_is_ruled_in_its_place(self, size) -> None:
        """One figure or letter has nothing to be spread between, and stands with its middle where it was set."""
        letters = "0258EHOX"
        words = [
            Setting(char, size, anchor=(50 + 50 * n, 60), align="middle", face="engraver-roman")
            for n, char in enumerate(letters)
        ]
        layers = chart_layers(Chart((450, 100), [Drawn(words=words)], manner=GOUACHE))
        ink = layers.words[-1][0] > 0.1
        middles = []
        for n in range(len(letters)):
            columns = np.flatnonzero(ink[:, 25 + 50 * n : 75 + 50 * n].any(axis=0))
            middles.append((columns.min() + columns.max() + 1) / 2)
        assert middles == pytest.approx([25] * len(letters), abs=1.5)

    def test_a_character_with_no_strokes_is_left_to_the_face(self) -> None:
        """The word is lettered all the same, and by the other way."""
        words = [Setting(text, 24, anchor=(60, 100)) for text in ("Work", "Wörk")]
        ruled, faced = (
            chart_layers(Chart((300, 140), [Drawn(words=[word])], manner=GOUACHE)).words
            for word in words
        )
        assert (len(ruled), len(faced)) == (1, 1)
        assert not np.array_equal(ruled[0][0], faced[0][0])
        assert faced[0][0].max() > 0.5

    def test_body_colour_is_its_pot_s_own(self) -> None:
        """However it is streaked a filled square is as a whole within a tenth of the colour that was asked for."""
        square = Coloured([_box(20, 20, 380, 180)], "#596aa1")
        image = paint_chart(Chart((400, 200), [Drawn(colours=[square])], manner=GOUACHE))
        assert image[40:160, 40:360].mean(axis=(0, 1)) == pytest.approx(
            rgb(Colour("#596aa1")), rel=0.1
        )


class TestWhatCannotBePainted:
    """Shapes and lines with a hole in their points, and words off the page, are not left out in silence."""

    GOOD = np.array([(50.0, 50), (150, 50), (150, 150)])
    BROKEN = np.array([(50.0, 50), (150, np.nan), (150, 150)])

    @pytest.mark.parametrize(
        ("drawn", "message"),
        [
            (
                Drawn(colours=[Coloured([GOOD, BROKEN], "#b0182f")]),
                "shape 1 in #b0182f has a missing point",
            ),
            (
                Drawn(stripes=[Striped([GOOD, BROKEN], "#b0182f")]),
                "stripe 1 in #b0182f has a missing point",
            ),
            (Drawn(stripes=[Striped([GOOD[:1]], "#b0182f")]), "stripe 0 in #b0182f goes nowhere"),
            (Drawn(stripes=[Striped([GOOD[:0]], "#b0182f")]), "stripe 0 in #b0182f goes nowhere"),
            (
                Drawn(stripes=[Striped([GOOD[[0, 0]]], "#b0182f")]),
                "stripe 0 in #b0182f goes nowhere",
            ),
            (Drawn(lines=[Inked([GOOD, BROKEN], "fine")]), "line 1 .* has a missing point"),
        ],
        ids=["shape", "stripe", "stripe-of-a-point", "empty-stripe", "stripe-in-place", "line"],
    )
    def test_a_hole_in_the_points_is_refused(self, drawn, message) -> None:
        """The message says which, where all of the part used to go unpainted."""
        with pytest.raises(ValueError, match=message):
            paint_chart(Chart((200, 200), [drawn], manner=PLAIN))

    @pytest.mark.parametrize(
        "off", [(-110, 0), (0, -110), (250, 0), (0, 250)], ids=["left", "top", "right", "foot"]
    )
    def test_each_side_of_the_page_is_an_edge(self, off, caplog) -> None:
        """A shape past any one of them is told of, and one over the page's corner is not."""
        there = self.GOOD - self.GOOD.min(axis=0)
        shapes = [there + off, there - np.ptp(there, axis=0) / 2]
        Chart((200, 200), [Drawn(colours=[Coloured(shapes, "#b0182f")])], manner=PLAIN).drawn()
        assert caplog.messages == ["1 of 2 shapes in #b0182f: off the page, and not seen"]

    def test_a_thing_off_the_page_is_told_of(self, caplog) -> None:
        """Words and colour that no part of the page has are named in the log, and what is half on it is not."""
        far = np.array([1000.0, 0])
        words = [
            Setting("Kendal", 20, anchor=(1000, 50)),
            Setting("Keswick", 20, anchor=(-10, 50)),
            Setting("Penrith", 20, path=[(0, 900), (100, 900)]),
        ]
        off = Drawn(
            colours=[Coloured([self.GOOD, self.GOOD + far], "#b0182f")],
            stripes=[Striped([self.GOOD + far], "#e0a838")],
            words=words,
        )
        with caplog.at_level(logging.WARNING, logger="pyntpot.charts"):
            Chart((200, 200), [off], manner=PLAIN).drawn()
        assert [message.split(":")[0] for message in caplog.messages] == [
            "1 of 2 shapes in #b0182f",
            "1 of 1 stripes in #e0a838",
            "'Kendal'",
            "'Penrith'",
        ]


def test_shapes_of_one_colour_share_their_layers() -> None:
    """Six squares in one crayon and one in another are two sets of layers, and the first and the sixth are both in the first."""
    boxes = [Coloured([_box(20 + 60 * n, 20, 60 + 60 * n, 80)], "#5f7fa8") for n in range(6)]
    chart = Chart(
        (400, 200),
        [Drawn(colours=[*boxes, Coloured([_box(20, 120, 80, 180)], "#b0182f")])],
        manner=LITHOGRAPH,
    )
    layers = chart_layers(chart).colour
    assert len(layers) == 2 * len(
        chart_layers(replace(chart, parts=[Drawn(colours=boxes[:1])])).colour
    )
    flat = np.asarray(layers[0][0])
    assert min(flat[30:70, 30:50].mean(), flat[30:70, 330:350].mean()) > 0.05
    assert flat[120:180].max() == 0


@dataclass(frozen=True, eq=False)
class _Sample:
    """A key to a line: one box in the line's colour."""

    pots_of: Curve

    def drawn(self, manner: Manner) -> Drawn:
        """A box in the first pot there is."""
        return Drawn(colours=[Coloured([_box(50, 250, 60, 260)], manner.pots[0])])


@pytest.mark.parametrize("key_at", [0, 1, 2, 3])
def test_a_key_takes_the_pots_of_its_part(key_at: int) -> None:
    """A key to the first of three lines is crimson wherever it stands, and the lines have the pots that they have without it."""
    lines = [Curve(PANEL, (0, 5), (1, high)) for high in (4, 8, 12)]
    parts = [*lines[:key_at], _Sample(lines[0]), *lines[key_at:]]
    drawn = list(Chart((400, 300), parts, manner=PLAIN).drawn())
    assert drawn.pop(key_at).colours[0].colour == "#b3243c"
    assert [each.stripes[0].colour for each in drawn] == ["#b3243c", "#e0a838", "#4f86a0"]
