"""The pigment sheet and the brush sheet hold everything there is to choose from, named."""

import numpy as np
import pytest

from pyntpot.ink import (
    PAINTERS_PIGMENTS,
    PIGMENT_REGISTRY,
    PIGMENTS,
    Canvas,
    PaperStyle,
    Sheet,
    brush_from_id,
    brush_ids,
    composite,
    paper_plate,
    rgb,
    wash,
)
from pyntpot.letters import (
    LabelStyle,
    Setting,
    label_grid,
    paint_brush_sheet,
    paint_pigment_sheet,
)
from pyntpot.letters.reference_sheets import STRENGTHS, wash_rows

#: A small width, so a sheet paints quickly.
SMALL = 360


def _darkness(cell: np.ndarray) -> float:
    """How dark a painted cell is: one minus its mean luminance."""
    return float(1.0 - (cell @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean())


class TestPigmentSheet:
    """Each pigment is three washes of its own colour, light to deep."""

    def test_every_registry_pigment_that_does_not_cover_is_a_row(self):
        """Named no pigments, the sheet holds the map's and the painter's, in the registry's order."""
        assert wash_rows(width=SMALL).names == PIGMENT_REGISTRY.names()[:25]

    def test_a_pigment_that_covers_is_laid_on_a_dark_ground(self):
        """Named, a white is paler the thicker it is laid, over indigo and not over the paper."""
        painted = wash_rows(["chinese_white"], strengths=(0.05, 0.4, 1.0), width=SMALL)
        thin, middle, thick = (
            _darkness(painted.image[y + 3 : y + h - 3, x + 3 : x + w - 3])
            for x, y, w, h in painted.boxes[0]
        )
        assert thin > 0.45
        assert middle < thin - 0.15
        assert thick < middle - 0.08

    def test_a_dark_pigment_that_covers_is_laid_on_the_paper(self):
        """An ink covers too, and is darker the thicker it is laid; over indigo it would begin at 0.7."""
        painted = wash_rows(["pine_soot"], strengths=(0.05, 0.4, 1.0), width=SMALL)
        thin, middle, thick = (
            _darkness(painted.image[y + 3 : y + h - 3, x + 3 : x + w - 3])
            for x, y, w, h in painted.boxes[0]
        )
        assert thin < 0.5
        assert thin + 0.2 < middle < thick - 0.05

    def test_the_layout_at_the_design_width(self):
        """The boxes and the size are the pinned roles figure's."""
        painted = wash_rows(tuple(PIGMENTS))
        assert painted.boxes[0] == [(215, 40, 109, 26), (332, 40, 109, 26), (449, 40, 109, 26)]
        assert painted.boxes[14][0] == (215, 516, 109, 26)
        assert painted.image.shape == (556, 720, 3)

    @pytest.mark.parametrize("names", [PIGMENTS, PAINTERS_PIGMENTS], ids=["map", "painters"])
    def test_the_washes_darken_with_strength(self, names):
        """For every pigment the 0.9 wash is darker than the 0.6, and the 0.6 than the 0.3."""
        assert STRENGTHS == (0.3, 0.6, 0.9)
        painted = wash_rows(tuple(names), width=SMALL)
        for name, row in zip(painted.names, painted.boxes, strict=True):
            tones = [_darkness(painted.image[y : y + h, x : x + w]) for x, y, w, h in row]
            assert tones[0] < tones[1] < tones[2], (name, tones)

    def test_a_wash_is_glazed_at_its_pigments_transparency(self):
        """At half the design width, a wash is the wash of its box glazed on the sheet's own paper."""
        painted = wash_rows(["relief"], width=SMALL)
        assert painted.boxes == [[(108, 20, 54, 13), (166, 20, 54, 13), (224, 20, 54, 13)]]
        sheet = Sheet(w=360, h=40, gran_px=20.0, seed=7)
        paper = paper_plate(sheet, Canvas.pixels(w=360, h=40), PaperStyle(paper_foxing=0.0))
        mask = np.zeros((40, 360), np.float32)
        mask[20:33, 166:220] = 1.0
        layer = (wash(mask, sheet, body=0.6, pool=0.25), rgb(PIGMENTS["relief"]), 0.30)
        expected = composite([layer], paper, PaperStyle(km_glazing=True))
        assert np.allclose(painted.image[20:33, 166:220], expected[20:33, 166:220], atol=1e-6)
        assert np.allclose(painted.image[:, :100], paper[:, :100], atol=1e-6)

    def test_the_lettering_is_the_names_the_strengths_and_the_values(self):
        """At half the design width, every heading, name and value is where and what it should be."""
        washes = wash_rows(["wood", "cerulean"], width=SMALL)
        extra = [
            Setting(text, px, anchor=at, backing_wash=False)
            for text, px, at in [
                ("transp.", 7.0, (287, 14.0)),
                ("CI", 7.0, (320, 14.0)),
                ("0.05", 10.5, (287, 30.0)),
                ("0.22", 10.5, (287, 47.0)),
                ("PB35", 10.5, (320, 47.0)),
            ]
        ]
        style = LabelStyle(px=10.5, pen_px=0.75, gran_px=3.0, col_dy=6, row_dx=6, row_dy=3.5)
        expected = label_grid(
            washes.image, washes.boxes, [0.3, 0.6, 0.9], ["wood", "cerulean"], style, extra=extra
        )
        assert (paint_pigment_sheet(["wood", "cerulean"], width=SMALL) == expected).all()

    def test_the_codes_are_lettered_only_where_there_are_any(self):
        """A map pigment has no Colour Index code, so its sheet's last column is bare."""
        coded, bare = (paint_pigment_sheet([name]) for name in ("cerulean", "wood"))
        paper = wash_rows(["wood"]).image
        column = (slice(None), slice(636, 700))
        assert (bare[column] == paper[column]).all()
        assert _darkness(coded[column]) > _darkness(bare[column])

    def test_the_names_and_values_are_lettered_beside_the_washes(self):
        """Lettering darkens the room left of the washes and the transparency's column, no wash."""
        washes, sheet = wash_rows(["wood"]), paint_pigment_sheet(["wood"])
        changed = (sheet != washes.image).any(axis=-1)
        assert changed[40:66, :215].any() and changed[40:66, 576:630].any()
        assert not changed[40:66, 215:558].any()

    def test_the_strengths_are_the_callers(self):
        """Two strengths are two washes a row, the first now the deeper, sharing the same room."""
        painted = wash_rows(["indigo"], strengths=(1.0, 0.2))
        assert painted.boxes == [[(215, 40, 168, 26), (391, 40, 168, 26)]]
        deep, light = (
            _darkness(painted.image[y : y + h, x : x + w]) for x, y, w, h in painted.boxes[0]
        )
        assert deep > light + 0.2
        sheet = paint_pigment_sheet(["indigo"], strengths=(1.0, 0.2))
        assert (sheet[40:66, 215:559] == painted.image[40:66, 215:559]).all()

    def test_no_strengths_are_refused(self):
        """A row of no washes is refused in words."""
        with pytest.raises(ValueError, match=r"^a pigment is painted at one strength or more, got"):
            paint_pigment_sheet(strengths=())

    @pytest.mark.parametrize(
        ("names", "width", "message"),
        [
            (["ceruleum"], SMALL, "no pigment 'ceruleum'; did you mean cerulean?"),
            (None, 0, "a sheet is at least 1 pixel wide, got 0"),
        ],
        ids=["name", "width"],
    )
    def test_refusals(self, names, width, message):
        """A name not in the registry and a width under 1 are refused in words."""
        with pytest.raises(ValueError) as raised:
            paint_pigment_sheet(names, width=width)
        assert str(raised.value) == message


class TestBrushSheet:
    """Every brush id is stroked in its own cell, in its own ink."""

    def test_each_cell_holds_its_brush_in_its_ink(self):
        """A cell's darkest pixels lean the way its id's ink does, for each of the 112 ids."""
        sheet = paint_brush_sheet()
        assert sheet.shape == (704, 876, 3)
        rows: dict[tuple[str, str], list[str]] = {}
        for brush_id in brush_ids():
            rows.setdefault((brush_id[:3], brush_id[-1]), []).append(brush_id)
        assert [len(row) for row in rows.values()] == [8] * 14
        for r, row in enumerate(rows.values()):
            for c, brush_id in enumerate(row):
                assert brush_id[3] == str(c + 1)
                cell = sheet[44 + 46 * r : 90 + 46 * r, 92 + 96 * c : 188 + 96 * c].reshape(-1, 3)
                darkest = cell[cell.sum(axis=1).argmin()]
                ink = np.asarray(rgb(brush_from_id(brush_id, 7.0)[1]))
                assert _darkness(cell.min(axis=0)) > 0.25, f"{brush_id} is not stroked"
                assert np.abs(darkest - ink).max() < 0.45, (brush_id, darkest, ink)

    def test_a_stroke_is_one_wave_across_its_cell(self):
        """The pen's stroke starts 8 pixels in, ends 12 short, dips first and rises after."""
        cell = paint_brush_sheet()[44:90, 92 + 96 * 5 : 92 + 96 * 6]
        inked = cell[..., 0] < 0.45
        rows, columns = np.nonzero(inked)
        assert abs(columns.min() - 8) <= 4 and abs(columns.max() - 84) <= 4
        middles = [float(rows[columns == x].mean()) - 23 for x in (27, 46, 65)]
        assert middles[0] == pytest.approx(7, abs=2)
        assert middles[1] == pytest.approx(0, abs=2)
        assert middles[2] == pytest.approx(-7, abs=2)

    def test_a_row_is_named_by_its_first_id(self):
        """The names left of the cells are the first ids', as `label_grid` writes them on white."""
        sheet = paint_brush_sheet()
        firsts = [brush_id for brush_id in brush_ids() if brush_id[3] == "1"]
        boxes = [[(92 + 96 * c, 44 + 46 * r, 96, 46) for c in range(8)] for r in range(14)]
        white = np.ones_like(sheet)
        named = label_grid(white, boxes, range(1, 9), firsts, LabelStyle(col_dy=12))
        # Halfway between the ink and the ground, on the paper and on the white.
        band = (slice(44, None), slice(16, 90))
        written, expected = sheet[band].sum(axis=-1) < 1.5, named[band].sum(axis=-1) < 1.6
        assert expected.sum() > 1000
        assert (written ^ expected).sum() < 0.1 * expected.sum()

    def test_the_rows_and_columns_are_named(self):
        """There is lettering left of every row and above every column."""
        dark = paint_brush_sheet().sum(axis=-1) < 1.5
        assert all(dark[44 + 46 * r : 90 + 46 * r, :92].any() for r in range(14))
        assert all(dark[:44, 92 + 96 * c : 188 + 96 * c].any() for c in range(8))
