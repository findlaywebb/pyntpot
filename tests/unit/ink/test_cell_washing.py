"""A raster of cells painted in one pass: each with its own edge, body and pigments."""

from itertools import product

import numpy as np
import pytest

from pyntpot.ink.bloom import Blooms
from pyntpot.ink.cell_washing import wash_cells
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.washing import Flow, WashOptions

#: Sixteen cells of 40 pixels, with a margin of bare paper round them.
MARGIN, SIDE = 20, 40
S = 2 * MARGIN + 4 * SIDE
#: No paper in it, so what a cell lays depends on its own body and edge.
SMOOTH = WashOptions(wobble=0.0, dry=0.0, gran=0.0, uneven=0.0, tooth=0.0)


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """One sheet for every raster here."""
    return Sheet(w=S, h=S, gran_px=5.0, seed=3)


def board() -> np.ndarray:
    """Sixteen square cells, four by four, labelled 1 to 16 row by row and touching."""
    row = np.arange(4).repeat(SIDE)
    return np.pad(row[:, None] * 4 + row[None] + 1, MARGIN)


def middle(k: int) -> tuple[int, ...]:
    """The middle pixel of the board's cell of label `k`."""
    row, column = divmod(k - 1, 4)
    return tuple(MARGIN + SIDE * n + SIDE // 2 for n in (row, column))


class TestEdges:
    """Every cell has an edge of its own."""

    def test_cells_that_touch_each_keep_a_pooled_edge(self, sheet: Sheet) -> None:
        """Both cells are denser along the line they share than in their middles, at every such line."""
        body = np.full(16, 0.35)
        (dens,) = wash_cells(board(), sheet, body=body, pool_share=1.0, options=SMOOTH)
        for plane in (dens, dens.T):
            for row, seam in product(range(4), range(1, 4)):
                run = slice(MARGIN + row * SIDE + 10, MARGIN + (row + 1) * SIDE - 10)
                line = MARGIN + seam * SIDE
                west, east = plane[run, line - 4 : line], plane[run, line : line + 4]
                heart = plane[run, line - SIDE + 14 : line - 14]
                assert min(west.mean(), east.mean()) > 1.15 * heart.mean(), (row, seam)

    @pytest.mark.parametrize(
        ("share", "low", "high"),
        [(1.0, 1.35, 1.6), (0.35, 1.05, 1.2), (0.0, 0.9, 1.0)],
        ids=["all", "a-third", "none"],
    )
    def test_the_softening_takes_back_half_the_pool(
        self, sheet: Sheet, share: float, low: float, high: float
    ) -> None:
        """The line two cells share is as much denser than their middles as the docstring says."""
        labels = np.where(np.arange(S) < S // 2, 1, 2) * np.ones((S, 1), int)
        body = np.array([0.5, 0.5])
        (dens,) = wash_cells(labels, sheet, body=body, pool_share=share, options=SMOOTH)
        seam = dens[20:-20, S // 2 - 2 : S // 2 + 2].max(axis=1).mean()
        assert low < seam / dens[20:-20, 30:50].mean() < high

    def test_the_pool_is_a_share_of_the_cells_own_body(self, sheet: Sheet) -> None:
        """A cell of half the body has an edge of half the density, beside it or not."""
        labels = np.where(np.arange(S) < S // 2, 1, 2) * np.ones((S, 1), int)
        (dens,) = wash_cells(
            labels, sheet, body=np.array([0.2, 0.4]), pool_share=0.5, options=SMOOTH
        )
        (half,) = wash_cells(
            labels, sheet, body=np.array([0.4, 0.8]), pool_share=0.5, options=SMOOTH
        )
        assert np.allclose(half, 2 * dens, atol=1e-5)

    def test_a_cell_does_not_depend_on_one_far_off(self, sheet: Sheet) -> None:
        """Adding a sliver of a cell across the plate moves no pixel of another by more than rounding."""
        labels = np.zeros((S, S), int)
        labels[20:70, 20:70] = 1
        (alone,) = wash_cells(labels, sheet, body=np.array([0.5, 0.9]), pool_share=0.8)
        labels[140:143, 90:150] = 2
        (both,) = wash_cells(labels, sheet, body=np.array([0.5, 0.9]), pool_share=0.8)
        assert np.allclose(alone[:90, :90], both[:90, :90], atol=1e-5)
        assert both[141, 120] > 0.2

    def test_a_rim_of_no_width_still_paints(self, sheet: Sheet) -> None:
        """A rim of 0 pixels is held to a thin line, as a flow rim is, rather than dividing by 0."""
        (dens,) = wash_cells(
            board(), sheet, body=np.full(16, 0.4), pool_share=0.5, options=WashOptions(rim_px=0.0)
        )
        assert np.isfinite(dens).all()
        assert dens.max() > 0.3


class TestBodies:
    """Row k of the table is label k + 1's body."""

    def test_each_cell_takes_its_own_row(self, sheet: Sheet) -> None:
        """Sixteen different bodies land in the sixteen cells in label order."""
        body = np.linspace(0.1, 0.85, 16)
        (dens,) = wash_cells(board(), sheet, body=body, pool_share=0.0, options=SMOOTH)
        assert [float(dens[middle(k)]) for k in range(1, 17)] == pytest.approx(
            body.tolist(), abs=0.01
        )

    def test_two_pigments_are_split_by_the_table(self, sheet: Sheet) -> None:
        """Each column of the table comes back as its own density."""
        body = np.stack([np.linspace(0.1, 0.8, 16), np.linspace(0.7, 0.0, 16)], axis=1)
        first, second = wash_cells(board(), sheet, body=body, pool_share=0.0, options=SMOOTH)
        for k in (1, 7, 16):
            assert float(first[middle(k)]) == pytest.approx(body[k - 1, 0], abs=0.01)
            assert float(second[middle(k)]) == pytest.approx(body[k - 1, 1], abs=0.01)

    def test_bare_paper_stays_bare(self, sheet: Sheet) -> None:
        """Label 0 and a cell of body 0 hold no pigment away from their neighbours."""
        labels = board()
        labels[labels == 1] = 0
        body = np.full(16, 0.6)
        body[5] = 0.0
        (dens,) = wash_cells(labels, sheet, body=body, pool_share=0.5)
        assert dens[middle(1)] == 0.0
        assert dens[middle(6)] == 0.0

    def test_a_gap_leaves_a_line_of_paper(self, sheet: Sheet) -> None:
        """With a gap the line between two cells is bare along its centre; without one it is painted."""
        body = np.full(16, 0.6)
        seam = (slice(MARGIN + 6, S - MARGIN - 6), MARGIN + SIDE)
        (gapped,) = wash_cells(
            board(), sheet, body=body, pool_share=0.5, gap_px=6.0, options=SMOOTH
        )
        (joined,) = wash_cells(board(), sheet, body=body, pool_share=0.5, options=SMOOTH)
        assert gapped[seam].max() == 0.0
        assert joined[seam].min() > 0.5
        assert gapped[middle(6)] == pytest.approx(joined[middle(6)], abs=0.01)


@pytest.mark.parametrize("gap", [2.0, 3.0], ids=["2-px", "3-px"])
def test_a_proof_keeps_the_gaps(gap: float) -> None:
    """Stripes 40 pixels wide lose the share of their paint to the gap at a half, a quarter and a fifth that they do at full size."""
    shares = []
    for scale in (1.0, 0.5, 0.25, 0.2):
        side = round(400 * scale)
        stripes = np.tile(np.arange(side) // round(40 * scale) + 1, (side, 1))
        paper = Sheet(w=side, h=side, gran_px=5.0, seed=3, scale=scale)
        body = np.full(10, 0.4)
        whole, cut = (
            wash_cells(stripes, paper, body=body, pool_share=0.3, gap_px=wide)[0].sum()
            for wide in (0.0, gap)
        )
        shares.append(1 - cut / whole)
    assert shares[0] > 0.04
    assert min(shares) > 0.8 * shares[0]
    assert max(shares) < 1.3 * shares[0]


def test_no_cells_are_bare_paper(sheet: Sheet) -> None:
    """A raster of nothing but paper, with a table of no rows, is a bare density and no error."""
    labels = np.zeros((S, S), int)
    for body, planes in ((np.zeros(0), 1), (np.zeros((0, 2)), 2)):
        got = wash_cells(labels, sheet, body=body, pool_share=0.5)
        assert len(got) == planes
        assert not np.any(got)


class TestRefusals:
    """Arguments that mean nothing are refused by name."""

    @pytest.mark.parametrize(
        ("given", "message"),
        [
            ({"labels": np.ones((S, S))}, "labels holds float64, and a label is a whole number"),
            ({"labels": np.full((S, S), -1)}, "labels has a value under 0"),
            (
                {"labels": np.ones((S, 3), int)},
                r"labels has shape \(200, 3\), and the sheet is \(200, 200\)",
            ),
            ({"body": np.full(15, 0.5)}, "labels goes up to 16, and body has 15 rows"),
            (
                {"body": np.full((16, 1, 1), 0.5)},
                "body has 3 dimensions; it is one row a cell, one column a pigment",
            ),
            ({"body": np.full(16, -0.5)}, "body has a value under 0"),
            ({"pool_share": -1.0}, "pool_share has a value under 0"),
            ({"gap_px": float("nan")}, "gap_px has a value that is not finite"),
        ],
        ids=["float", "negative", "shape", "too-few-rows", "body-shape", "body", "pool", "gap"],
    )
    def test_a_wrong_argument_is_refused(
        self, sheet: Sheet, given: dict[str, object], message: str
    ) -> None:
        """A label, body, share or gap that means nothing raises, naming the argument."""
        settings: dict[str, object] = {
            "labels": board(),
            "body": np.full(16, 0.5),
            "pool_share": 0.5,
        }
        settings |= given
        with pytest.raises(ValueError, match=f"^{message}$"):
            wash_cells(settings.pop("labels"), sheet, **settings)  # ty: ignore[invalid-argument-type]

    @pytest.mark.parametrize(
        "options",
        [
            WashOptions(wet=np.ones((S, S), np.float32)),
            WashOptions(flow=Flow(exp=0.1, ref_frac=0.02, frac=0.4)),
            WashOptions(blooms=Blooms(seed=1, count=2, radius_frac=0.1, lift=0.4, warp=0.4)),
        ],
        ids=["wet", "flow", "blooms"],
    )
    def test_an_option_of_one_wash_is_refused(self, sheet: Sheet, options: WashOptions) -> None:
        """A wet area, a flow rim and blooms act on one wash, so a raster of cells refuses them."""
        with pytest.raises(ValueError, match=r"^wash_cells takes no wet, flow or blooms: "):
            wash_cells(board(), sheet, body=np.full(16, 0.5), pool_share=0.5, options=options)
