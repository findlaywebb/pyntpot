"""The pigment sheet and the brush sheet hold everything there is to choose from, named."""

import numpy as np
import pytest

from pyntpot.ink import PAINTERS_PIGMENTS, PIGMENT_REGISTRY, PIGMENTS, brush_from_id, brush_ids, rgb
from pyntpot.letters import paint_brush_sheet, paint_pigment_sheet
from pyntpot.letters.reference_sheets import STRENGTHS, wash_rows

#: A small width, so a sheet paints quickly.
SMALL = 360


def _darkness(cell: np.ndarray) -> float:
    """How dark a painted cell is: one minus its mean luminance."""
    return float(1.0 - (cell @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean())


class TestPigmentSheet:
    """Each pigment is three washes of its own colour, light to deep."""

    def test_every_registry_pigment_is_a_row(self):
        """Named no pigments, the sheet holds the whole registry in its order."""
        assert wash_rows(width=SMALL).names == PIGMENT_REGISTRY.names()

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

    def test_the_rows_and_columns_are_named(self):
        """There is lettering left of every row and above every column."""
        dark = paint_brush_sheet().sum(axis=-1) < 1.5
        assert all(dark[44 + 46 * r : 90 + 46 * r, :92].any() for r in range(14))
        assert all(dark[:44, 92 + 96 * c : 188 + 96 * c].any() for c in range(8))
