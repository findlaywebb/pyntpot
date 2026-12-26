"""`pyntpot map --placement-report` and `pyntpot placement compare`, end to end and offline."""

import shutil
from pathlib import Path

import pytest
from PIL import Image

from pyntpot.maps import (
    NameMove,
    NameReport,
    PlacementMetrics,
    PlacementReport,
    SeatReport,
    compare_placements,
    draw_comparison,
)
from pyntpot.maps.cli import main

from support.paths import FIXTURE_DIR

METRICS = PlacementMetrics(
    names=1,
    dropped=0,
    wrapped=0,
    on_lakes=0,
    leaders=0,
    crossed_leaders=0,
    leaders_over_route=0,
    leader_water_px=0.0,
    mean_leader_px=0.0,
    longest_leader_px=0.0,
    cost=5.0,
)


def _seat(x: float, *lines: str) -> SeatReport:
    """A seat 40 by 10 pixels with its left edge at `x`."""
    return SeatReport(box=(x, 50.0, x + 40.0, 60.0), costs={"dark": 5.0}, lines=lines or ("a",))


def _report(*names: tuple[str, SeatReport | None], width: int = 200) -> PlacementReport:
    """A report of the names given, each about the point (100, 80)."""
    reports = tuple(
        NameReport(name=name, kind="cave", anchor=(100.0, 80.0), seat=seat) for name, seat in names
    )
    return PlacementReport(width=width, height=100, names=reports, metrics=METRICS)


def _map(cache: Path, out: Path, *options: str) -> int:
    """Run `pyntpot map` over the fixture track at 240 pixels with `options`."""
    argv = ["map", str(FIXTURE_DIR / "track.gpx"), "--cache", str(cache), "--contact", "test"]
    return main([*argv, "--size", "240", "--offline", "-o", str(out), *options])


class TestComparePlacements:
    """The names of two reports are paired, and those that moved are returned."""

    def test_a_name_that_moved_came_or_went_is_a_move_and_one_that_stayed_is_not(self) -> None:
        """Rydal stays, Grasmere moves, Loughrigg comes and Elterwater goes."""
        before = _report(("Rydal", _seat(0.0)), ("Grasmere", _seat(20.0)), ("Elterwater", _seat(0)))
        after = _report(("Rydal", _seat(0.3)), ("Grasmere", _seat(50.0)), ("Loughrigg", _seat(0)))
        moves = compare_placements(before, after)
        assert [move.words() for move in moves] == [
            "Grasmere: moved 30 px, cost 5.0 to 5.0",
            "Loughrigg: new",
            "Elterwater: gone",
        ]
        assert [move.shift_px for move in moves] == [30.0, None, None]

    def test_a_river_named_twice_is_compared_turn_by_turn(self) -> None:
        """The second Rothay is held against the second, not against the first."""
        before = _report(("Rothay", _seat(0.0)), ("Rothay", _seat(100.0)))
        after = _report(("Rothay", _seat(0.0)), ("Rothay", _seat(110.0)))
        assert [move.shift_px for move in compare_placements(before, after)] == [10.0]

    def test_a_name_broken_where_it_stood_is_a_move(self) -> None:
        """The same box on another number of lines is another seat, and the words say so."""
        one, two = (
            _report(("Garnedd Ugain", _seat(0.0))),
            _report(("Garnedd Ugain", _seat(0, "a", "b"))),
        )
        assert "on 2 lines" in compare_placements(one, two)[0].words()
        assert "on one line" in compare_placements(two, one)[0].words()

    def test_a_name_with_a_seat_on_neither_card_is_no_move(self) -> None:
        """A river dropped from both cards has not moved."""
        assert compare_placements(_report(("Brathay", None)), _report(("Brathay", None))) == ()

    def test_two_sizes_of_card_are_refused(self) -> None:
        """Positions on cards of two sizes cannot be compared."""
        with pytest.raises(ValueError, match="differ in size"):
            compare_placements(_report(), _report(width=300))


class TestDrawComparison:
    """Each move is a row: the earlier card's crop, then the later card's."""

    def test_the_earlier_card_is_on_the_left(self) -> None:
        """A crop of a red card and one of a blue card sit left and right."""
        move = NameMove(name="Rydal", anchor=(100.0, 80.0), before=_seat(80.0), after=_seat(90.0))
        red, blue = Image.new("RGB", (400, 200), "red"), Image.new("RGB", (400, 200), "blue")
        sheet = draw_comparison(red, blue, [move], 200)
        # The crop runs from 24 display pixels left of the box at 80 to 24 right of it at 130.
        assert sheet.width == 2 * 2 * (130 + 24 - (80 - 24)) + 3 * 16
        middle = sheet.height // 2 + 20
        assert sheet.getpixel((sheet.width // 4, middle)) == (255, 0, 0)
        assert sheet.getpixel((3 * sheet.width // 4, middle)) == (0, 0, 255)

    def test_no_moves_is_nothing_to_draw(self) -> None:
        """A sheet of no rows is refused rather than drawn empty."""
        card = Image.new("RGB", (400, 200))
        with pytest.raises(ValueError, match="no name moved"):
            draw_comparison(card, card, [], 200)


class TestTheCommand:
    """The report is written beside the map, and two maps' reports are compared."""

    def test_two_maps_lettered_at_two_prices_are_compared(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A theme that prices the dark ground at nothing moves names, and the sheet shows them."""
        cache = tmp_path / "cache"
        shutil.copytree(FIXTURE_DIR, cache)
        theme = tmp_path / "theme.yaml"
        theme.write_text("lettering:\n  placement:\n    leader_rails_px: [40, 50, 60, 70]\n")
        before, after, sheet = (tmp_path / f"{name}.png" for name in ("before", "after", "sheet"))
        assert _map(cache, before, "--placement-report") == 0
        assert _map(cache, after, "--placement-report", "--style", str(theme)) == 0
        assert (tmp_path / "before.placement.png").is_file()
        assert main(["placement", "compare", str(before), str(after), "-o", str(sheet)]) == 0
        lines = capsys.readouterr().out.splitlines()
        assert any(": moved " in line for line in lines)
        assert any(line.startswith("mean_leader_px: ") for line in lines)
        with Image.open(sheet) as drawn:
            assert drawn.mode == "RGB"
        sheet.unlink()
        assert main(["placement", "compare", str(before), str(before), "-o", str(sheet)]) == 0
        assert capsys.readouterr().out.splitlines()[0] == "no name moved"
        assert not sheet.exists()

    @pytest.mark.parametrize(
        ("report", "message"),
        [
            pytest.param(None, "No such file or directory", id="no report"),
            pytest.param("{}", "is not a placement report", id="not a report"),
        ],
    )
    def test_a_map_without_its_report_is_one_line_and_status_1(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture, report: str | None, message: str
    ) -> None:
        """A missing or malformed report ends the command with one line and no traceback."""
        path = tmp_path / "map.png"
        if report is not None:
            (tmp_path / "map.placement.json").write_text(report)
        args = ["placement", "compare", str(path), str(path), "-o", str(tmp_path / "sheet.png")]
        assert main(args) == 1
        (record,) = caplog.records
        assert record.getMessage().startswith("pyntpot placement compare: error: ")
        assert message in record.getMessage()

    def test_a_map_that_is_no_image_is_one_line_and_status_1(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Two reports that differ over files that are not images end in one line."""
        for name, x in (("before", 0.0), ("after", 50.0)):
            (tmp_path / f"{name}.png").write_text("not a map")
            report = _report(("Rydal", _seat(x)))
            (tmp_path / f"{name}.placement.json").write_text(report.to_json())
        args = [str(tmp_path / f"{name}.png") for name in ("before", "after")]
        assert main(["placement", "compare", *args, "-o", str(tmp_path / "sheet.png")]) == 1
        assert "cannot identify image file" in caplog.records[-1].getMessage()
