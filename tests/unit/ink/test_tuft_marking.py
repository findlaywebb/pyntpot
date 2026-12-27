"""Tests for the mark a soft brush leaves: its shape, where it runs dry, its tone and its water."""

import numpy as np
import pytest

from pyntpot.ink import BrushMark, BrushStroke, Dip, Sheet, Tuft, brush_mark, lay_strokes

W, H = 420, 160


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """A sheet wide enough for a stroke of a few brush widths."""
    return Sheet(w=W, h=H, gran_px=4, seed=3)


def _stroke(points=((60, 80), (360, 80)), width: float = 50.0, **changed) -> BrushStroke:
    """A straight stroke across the sheet, with the brush's, the dip's and its own fields changed."""
    tuft = {k: changed.pop(k) for k in ("length", "split", "grain") if k in changed}
    dip = {
        k: changed.pop(k) for k in ("ink", "belly", "edge", "wet", "carry", "ends") if k in changed
    }
    return BrushStroke(points=points, tuft=Tuft(width_px=width, **tuft), dip=Dip(**dip), **changed)


def _laid(sheet: Sheet, *strokes: BrushStroke, **options) -> np.ndarray:
    """The strokes on bare paper."""
    return lay_strokes(np.zeros((sheet.h, sheet.w), np.float32), strokes, sheet, **options)


def _cover(mark: BrushMark, wet: float) -> np.ndarray:
    """The share of each pixel a mark covers, from its water."""
    return mark.water / (0.2 + 0.8 * wet)


class TestShape:
    """How wide a stroke is, and how it begins and ends."""

    def test_a_pressed_stroke_is_the_brushs_width(self, sheet):
        """Pressed right down, a loaded brush covers its own width."""
        cover = _laid(sheet, _stroke(split=0.0)) > 0.3
        assert cover[:, 150:300].sum(axis=0).mean() == pytest.approx(50, rel=0.05)

    def test_a_stroke_lifted_to_nothing_comes_to_a_point(self, sheet):
        """The last twentieth of a leaf is under a fifth as wide as its widest."""
        cover = _laid(sheet, _stroke(press=(0.2, 1.0, 0.02))) > 0.3
        wide = cover.sum(axis=0)
        assert wide[345:360].mean() < 0.2 * wide.max()
        assert wide[345:352].min() > 0

    def test_an_open_start_shows_the_tip_and_a_hidden_one_does_not(self, sheet):
        """Set down open, the mark reaches back over half a brush's width; tucked, under 0.4 of it."""
        starts = [
            np.flatnonzero((_laid(sheet, _stroke(hidden=(tucked, False))) > 0.3).any(axis=0))[0]
            for tucked in (False, True)
        ]
        assert 60 - starts[0] > 0.5 * 50
        assert 5 < 60 - starts[1] < 0.4 * 50

    def test_a_hidden_dot_is_round(self, sheet):
        """A short stroke tucked at both ends fills its box as a disc does, and is as wide as high."""
        dot = _stroke(points=((200, 80), (208, 80)), width=40.0, hidden=(True, True), split=0.0)
        cover = _laid(sheet, dot) > 0.3
        high, wide = (np.ptp(np.flatnonzero(cover.any(axis=a))) + 1 for a in (1, 0))
        assert wide == pytest.approx(high, rel=0.2)
        assert cover.sum() / (high * wide) == pytest.approx(np.pi / 4, abs=0.07)

    def test_a_brush_on_its_side_marks_its_length(self, sheet):
        """Leaned right over, the stroke is as wide as the tip trails, all to one side of the hand."""
        cover = _laid(sheet, _stroke(lean=1.0, length=1.5, split=0.0)) > 0.3
        rows = np.flatnonzero(cover[:, 200:300].all(axis=1))
        assert np.ptp(rows) == pytest.approx(0.8 * 1.5 * 50, rel=0.12)
        assert abs(rows.max() - 80) < 4
        other = _laid(sheet, _stroke(lean=-1.0, length=1.5, split=0.0)) > 0.3
        assert abs(np.flatnonzero(other[:, 200:300].all(axis=1)).min() - 80) < 4

    def test_a_brush_on_its_side_ends_with_no_hook(self, sheet):
        """Where it lifts, a leaning brush leaves nothing wider than the stroke just before."""
        slab = _stroke(lean=0.8, press=(0.9, 0.9, 0.2), split=0.2, wet=0.9)
        wide = (_laid(sheet, slab) > 0.3).sum(axis=0)
        end = np.flatnonzero(wide)[-1]
        assert wide[end - 5 : end + 1].max() <= wide[end - 25 : end - 10].max()

    def test_a_brush_off_the_paper_leaves_nothing(self, sheet):
        """No pressure is no mark."""
        assert not _laid(sheet, _stroke(press=0.0)).any()


class TestDry:
    """Where a stroke breaks."""

    @staticmethod
    def _bare(sheet: Sheet, part: slice, **changed) -> float:
        """The share of bare paper well inside a long stroke's edges, over some columns."""
        stroke = _stroke(points=((30, 80), (400, 80)), split=0.0, **changed)
        return float((_laid(sheet, stroke)[62:98, part] < 0.1).mean())

    def test_it_runs_dry_as_it_goes(self, sheet):
        """A brush with little to carry is whole at first and broken at the end."""
        start, end = (self._bare(sheet, slice(a, a + 80), carry=6.0) for a in (50, 310))
        assert start < 0.01
        assert end > 0.2

    def test_a_wet_brush_is_whole(self, sheet):
        """Four widths in, a brimming brush has missed nothing."""
        assert self._bare(sheet, slice(50, 230)) == 0

    def test_a_drier_dip_misses_more(self, sheet):
        """Bare paper rises as the dip is drier."""
        bare = [self._bare(sheet, slice(60, 380), wet=wet) for wet in (0.8, 0.45, 0.2)]
        assert bare[0] < bare[1] < bare[2]

    def test_a_fast_stroke_misses_more(self, sheet):
        """The same dip breaks sooner at speed."""
        slow, fast = (self._bare(sheet, slice(60, 380), wet=0.4, speed=v) for v in (0.0, 1.0))
        assert fast > slow + 0.05

    def test_its_gaps_run_along_it(self, sheet):
        """With no grain, bare paper is alike along the stroke and changes quickly across it."""
        stroke = _stroke(points=((30, 80), (400, 80)), split=0.0, grain=0.0, wet=0.3)
        inside = _laid(sheet, stroke)[62:98, 60:380]
        along, across = (np.abs(np.diff(inside, axis=a)).mean() for a in (1, 0))
        assert across > 3 * along

    def test_grain_makes_it_break_on_the_tooth(self, sheet):
        """What is bare follows the paper's height at a grain of 1, and hardly does at 0."""
        tooth = sheet._ranked_tooth()[62:98, 60:380]
        follows = [
            np.corrcoef(
                tooth.ravel(),
                _laid(sheet, _stroke(points=((30, 80), (400, 80)), grain=grain, wet=0.3))[
                    62:98, 60:380
                ].ravel(),
            )[0, 1]
            for grain in (0.0, 1.0)
        ]
        assert abs(follows[0]) < 0.1
        assert follows[1] > 0.4

    def test_another_paper_breaks_it_elsewhere(self, sheet):
        """Handed a height, the stroke is held against it and not the sheet's own."""
        height = np.where(np.arange(W) % 40 < 20, 0.98, 0.02) * np.ones((H, 1))
        dry = _stroke(points=((30, 80), (400, 80)), grain=1.0, wet=0.25)
        inside = _laid(sheet, dry, height=height)[62:98, 100:380]
        ridge = height[0, 100:380] > 0.5
        assert inside[:, ridge].mean() > 2 * inside[:, ~ridge].mean()

    def test_the_belly_is_the_drier_side(self, sheet):
        """A leaning brush leaves the paper bare on its belly's side: the right of travel at 1."""
        for lean, belly in ((0.8, slice(50, 80)), (-0.8, slice(80, 110))):
            dens = _laid(sheet, _stroke(lean=lean, wet=0.4, split=0.0, length=1.5))[:, 120:340]
            tip = slice(20, 50) if lean > 0 else slice(110, 140)
            assert (dens[tip] > 0.1).mean() > (dens[belly] > 0.1).mean() + 0.1


class TestTone:
    """How dark a stroke is, and where."""

    @staticmethod
    def _across(sheet: Sheet, **changed) -> np.ndarray:
        """The mean tone of each row of a wet stroke, away from its ends."""
        return _laid(sheet, _stroke(wet=1.0, split=0.0, **changed))[:, 140:300].mean(axis=1)

    def test_it_is_the_ink_it_was_dipped_in(self, sheet):
        """The middle of a stroke has the density of its dip, within a tenth."""
        assert self._across(sheet, ink=0.52)[70:90].mean() == pytest.approx(0.52, rel=0.1)

    def test_a_pale_belly_pales_the_edges(self, sheet):
        """Water in the belly and ink at the tip grade the stroke from its edges to its middle."""
        rows = self._across(sheet, ink=0.8, belly=0.1)
        assert rows[76:84].mean() > 2.5 * rows[58:62].mean()
        assert rows[76:84].mean() > 2.5 * rows[99:103].mean()

    @pytest.mark.parametrize(("edge", "dark"), [(0.5, slice(90, 100)), (-0.5, slice(60, 70))])
    def test_ink_on_one_side_darkens_that_side(self, sheet, edge, dark):
        """Over 0 the right of travel is darker, and under 0 the left."""
        rows = self._across(sheet, ink=0.5, edge=edge)
        pale = slice(160 - dark.stop, 160 - dark.start)
        assert rows[dark].mean() > 1.5 * rows[pale].mean()

    @pytest.mark.parametrize("ends", [-0.6, 0.6])
    def test_the_ends_are_paler_or_pooled(self, sheet, ends):
        """`ends` changes the tone where a stroke lands and leaves, and not in its middle."""
        plain, changed = (
            _laid(sheet, _stroke(ink=0.5, split=0.0, hidden=(True, True), ends=e))[70:90]
            for e in (0.0, ends)
        )
        rise = changed.mean(axis=0) / np.maximum(plain.mean(axis=0), 1e-6)
        assert rise[47:51].mean() == pytest.approx(1 + ends, abs=0.12)
        assert rise[360:372].mean() == pytest.approx(1 + ends, abs=0.12)
        assert rise[150:270] == pytest.approx(1.0, abs=0.01)


class TestMark:
    """What `brush_mark` hands over."""

    def test_its_box_and_arrays_agree(self, sheet):
        """Both arrays are the box's shape, in `float32`, and hold every pixel of the stroke."""
        stroke = _stroke(wet=0.6)
        mark = brush_mark(stroke, sheet)
        x0, y0, x1, y1 = mark.box
        assert mark.ink.shape == mark.water.shape == (y1 - y0, x1 - x0)
        assert mark.ink.dtype == mark.water.dtype == np.float32
        whole = np.zeros((H, W), np.float32)
        whole[y0:y1, x0:x1] = mark.ink
        assert whole == pytest.approx(_laid(sheet, stroke), abs=1e-6)

    @pytest.mark.parametrize("wet", [1.0, 0.5])
    def test_its_water_is_a_depth_where_it_touched(self, sheet, wet):
        """A loaded brush leaves about 1, a drier one less, and there is none off the stroke."""
        mark = brush_mark(_stroke(wet=wet), sheet)
        assert mark.water.max() == pytest.approx(0.2 + 0.8 * wet, abs=1e-5)
        assert (mark.water[mark.ink > 0] > 0).all()
        assert not mark.water[0].any()

    def test_a_stroke_over_the_edge_is_cut_at_the_sheet(self, sheet):
        """The box stays inside the sheet, and what is on it is what a wider sheet would show."""
        mark = brush_mark(_stroke(points=((-80, 10), (500, 150))), sheet)
        assert mark.box == (0, 0, W, H)
        assert mark.ink.shape == (H, W)

    def test_a_stroke_off_the_sheet_is_empty(self, sheet):
        """A stroke that misses the sheet has an empty box, and lays nothing."""
        far = _stroke(points=((900, 900), (980, 900)))
        x0, y0, x1, y1 = brush_mark(far, sheet).box
        assert (x1 - x0) * (y1 - y0) == 0
        assert not _laid(sheet, far).any()

    @pytest.mark.parametrize(
        ("height", "words"),
        [(np.zeros((3, 3)), "height has shape"), (np.full((H, W), 1.5), "height has a value over")],
    )
    def test_a_height_that_is_not_the_sheets_is_refused(self, sheet, height, words):
        """A height of another shape or out of 0 to 1 is refused."""
        with pytest.raises(ValueError, match=words):
            brush_mark(_stroke(), sheet, height=height)


class TestTogether:
    """Many strokes laid as one density."""

    CROSS = (_stroke(ink=0.4), _stroke(points=((210, 5), (210, 155)), ink=0.4))

    def test_dry_strokes_darken_where_they_cross(self, sheet):
        """Two strokes, the first dry, multiply what they leave of the paper."""
        apart = [_laid(sheet, stroke) for stroke in self.CROSS]
        both = _laid(sheet, *self.CROSS)
        assert both == pytest.approx(1 - (1 - apart[0]) * (1 - apart[1]), abs=1e-6)
        assert both[70:90, 200:220].mean() > 1.4 * both[70:90, 100:150].mean()

    def test_wet_strokes_run_into_one_tone(self, sheet):
        """Laid wet together, a crossing is no darker than the strokes."""
        both = _laid(sheet, *self.CROSS, run_px=6.0)
        assert both[70:90, 200:220].mean() == pytest.approx(both[70:90, 100:150].mean(), rel=0.1)

    def test_wet_strokes_close_a_narrow_gap(self, sheet):
        """Two strokes with 6 pixels between them join at a `run_px` of 14 and not at 0."""
        pair = tuple(_stroke(points=((60, y), (360, y)), width=40.0) for y in (57, 103))
        gap = slice(79, 82), slice(150, 280)
        assert _laid(sheet, *pair)[gap].mean() < 0.1
        assert _laid(sheet, *pair, run_px=14.0)[gap].mean() > 0.5

    def test_what_was_there_is_kept_under_them(self, sheet):
        """Strokes go over the density handed in, which is itself unchanged."""
        under = np.full((H, W), 0.3, np.float32)
        for run_px in (0.0, 5.0):
            out = lay_strokes(under, self.CROSS[:1], sheet, run_px=run_px)
            assert out[2, 2] == pytest.approx(0.3)
            assert out[80, 200] > 0.5
            assert (under == np.float32(0.3)).all()

    def test_no_strokes_change_nothing(self, sheet):
        """An empty list gives the density back, as a new array."""
        under = np.full((H, W), 0.3, np.float32)
        out = lay_strokes(under, [], sheet)
        assert out is not under
        assert (out == under).all()

    def test_a_density_in_double_precision_comes_back_single(self, sheet):
        """Whatever it is handed in, the density that comes back is 32-bit, as every field of the ink is."""
        assert lay_strokes(np.zeros((H, W)), self.CROSS[:1], sheet).dtype == np.float32

    @pytest.mark.parametrize("run_px", [-1.0, float("nan")])
    def test_a_run_that_is_no_length_is_refused(self, sheet, run_px):
        """A length under 0 or not a number is refused."""
        with pytest.raises(ValueError, match="run_px has a value"):
            _laid(sheet, run_px=run_px)

    def test_a_density_of_another_shape_is_refused(self, sheet):
        """The density is the sheet's own shape."""
        with pytest.raises(ValueError, match="dens has shape"):
            lay_strokes(np.zeros((4, 4), np.float32), [], sheet)


class TestDraws:
    """What each stroke's hairs are drawn from."""

    SHORT = _stroke(points=((60, 40), (150, 40)), width=30.0, wet=0.1)

    def _moved(self, dx: float, dy: float) -> BrushStroke:
        """The short stroke somewhere else."""
        x, y = self.SHORT.points[0]
        return _stroke(points=((x + dx, y + dy), (x + dx + 90, y + dy)), width=30.0, wet=0.1)

    def test_equal_strokes_in_two_places_are_not_twins(self, sheet):
        """The same stroke with the same seed breaks differently where it lies elsewhere."""
        dens = _laid(sheet, self.SHORT, self._moved(200, 80))
        first, second = dens[20:60, 40:170], dens[100:140, 240:370]
        assert np.abs(first - second).mean() > 0.05

    def test_a_stroke_laid_twice_is_not_its_own_twin(self, sheet):
        """A repeat of the very same stroke touches paper the first one missed."""
        once, twice = _laid(sheet, self.SHORT), _laid(sheet, self.SHORT, self.SHORT)
        assert (twice > 0.1).sum() > 1.1 * (once > 0.1).sum()

    def test_a_stroke_does_not_depend_on_the_others(self, sheet):
        """Another stroke laid before it, elsewhere, moves no hair of it."""
        alone = _laid(sheet, self.SHORT)
        among = _laid(sheet, self._moved(200, 80), self.SHORT)
        assert (among[:80, :200] == alone[:80, :200]).all()

    def test_a_seed_draws_other_hairs(self, sheet):
        """The same seed is the same mark, and another is not."""
        again = _stroke(points=self.SHORT.points, width=30.0, wet=0.1)
        other = _stroke(points=self.SHORT.points, width=30.0, wet=0.1, seed=1)
        first = _laid(sheet, self.SHORT)
        assert (_laid(sheet, again) == first).all()
        assert np.abs(_laid(sheet, other) - first).max() > 0.2
