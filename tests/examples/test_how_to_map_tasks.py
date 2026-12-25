"""The map-task how-to scripts run on the Ambleside fixture with providers that cannot reach a network.

Five scripts, one per guide: marking a stretch, pinning journal notes, mapping a planned
route, choosing names from the candidate export, and handling a failed fetch. Each paints
from a cache holding the fixture's payloads, with shipped providers whose budget is 0, so
a request would raise before it was sent. The card is painted small, 450 pixels wide and
not supersampled, to keep the run short; the look is otherwise the default. Each guide's
quoted code is held to its script's own text here.
"""

import logging
import shutil
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from pyntpot.maps import (
    BoundingBox,
    Cache,
    Credit,
    OpenTopoData,
    OverpassFeatures,
    ProviderError,
    Style,
    Track,
    candidate_export,
    fetch,
    paint,
)

from support import REPO_ROOT
from support.examples import load_example
from support.paths import AMBLESIDE_KEY, FIXTURES
from support.site_pages import fenced_blocks

AMBLESIDE = FIXTURES / "ambleside"
#: How the providers name the caller; never sent, since no request is made.
CONTACT = "pyntpot-tests@example.invalid"
#: Each script's stem with the guide that teaches it.
GUIDES: dict[str, str] = {
    "how_to_mark_a_stretch": "mark-a-stretch-of-the-route.md",
    "how_to_journal_notes": "pin-journal-notes.md",
    "how_to_planned_route": "map-a-planned-route.md",
    "how_to_choose_names": "choose-names-from-the-candidates.md",
    "how_to_fetch_failures": "handle-a-failed-fetch.md",
}


def _features() -> OverpassFeatures:
    """The shipped feature provider with no budget, at an address nothing listens on."""
    return OverpassFeatures(CONTACT, ("http://127.0.0.1:9/api/interpreter",), budget=0)


def _elevation() -> OpenTopoData:
    """The shipped elevation provider with no budget, at an address nothing listens on."""
    return OpenTopoData(CONTACT, "http://127.0.0.1:9", budget=0)


def _small() -> Style:
    """The default look on a card 450 pixels wide, painted at that size."""
    style = Style.default()
    return style.model_copy(update={"card": replace(style.card, display_px=450, supersample=1)})


@pytest.fixture(scope="module")
def painted(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A cache holding the Ambleside payloads and the small card's plates, painted once and then only read."""
    cache_dir = tmp_path_factory.mktemp("ambleside") / "cache"
    shutil.copytree(AMBLESIDE, cache_dir)
    cache, route = Cache(cache_dir), Track.from_gpx(cache_dir / "track.gpx")
    basemap = fetch(route, cache, _features(), _elevation(), _small())
    assert basemap.key == AMBLESIDE_KEY
    paint(basemap, _small(), cache.plates_dir(basemap.key))
    return cache_dir


def _run(stem: str, out: Path, cache_dir: Path, **options: Any) -> Path | None:
    """Call a script's `main` on the cache with the budgetless providers and the small card."""
    if "route_file" not in options:
        options.setdefault("track", cache_dir / "track.gpx")
    written = load_example(stem, f"example_{stem}")["main"](
        out,
        cache_dir=cache_dir,
        features=_features(),
        elevation=_elevation(),
        style=_small(),
        **options,
    )
    assert written is None or isinstance(written, Path)
    return written


def _is_a_small_card(path: Path | None) -> bool:
    """Whether a path is an RGB image 450 pixels wide."""
    assert path is not None
    with Image.open(path) as card:
        return card.mode == "RGB" and card.width == 450


class TestMarkAStretch:
    """`how_to_mark_a_stretch.py` marks both of its stretches beside the Ambleside route."""

    def test_both_stretches_land_on_the_route(
        self, painted: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The map is written, and each stretch is marked between the points its kilometres name."""
        caplog.set_level(logging.INFO)
        written = _run("how_to_mark_a_stretch", tmp_path, painted)
        assert written == tmp_path / "stretch.png"
        assert _is_a_small_card(written)
        marked = sorted(r.getMessage() for r in caplog.records if "marked" in r.getMessage())
        assert marked == [
            "marked Loughrigg Fell, points 112 to 216",
            "marked Rydal Water, points 277 to 353",
        ]


class TestJournalNotes:
    """`how_to_journal_notes.py` pins both of its notes to the Ambleside map."""

    def test_both_notes_are_lettered(
        self, painted: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The map is written, and each note is among the labels the map letters."""
        caplog.set_level(logging.INFO)
        written = _run("how_to_journal_notes", tmp_path, painted)
        assert written == tmp_path / "notes.png"
        assert _is_a_small_card(written)
        pinned = sorted(r.getMessage() for r in caplog.records if "pinned" in r.getMessage())
        assert pinned == [
            "pinned 'Lunch on the terrace, Grasmere below'",
            "pinned 'Pelter Bridge: boots off, feet in'",
        ]


class TestPlannedRoute:
    """`how_to_planned_route.py` builds a track from a GPX route or a file of points."""

    @pytest.fixture
    def recorded(self) -> Track:
        """The Ambleside fixture's recorded track."""
        return Track.from_gpx(AMBLESIDE / "track.gpx")

    def test_a_gpx_route_reads_as_its_points(self, recorded: Track, tmp_path: Path) -> None:
        """A GPX file of `rtept` elements, which `Track.from_gpx` refuses, reads as a track of those points."""
        plan = tmp_path / "plan.gpx"
        plan.write_text(_gpx_route(recorded))
        with pytest.raises(ValueError, match="at least two points"):
            Track.from_gpx(plan)
        route = load_example("how_to_planned_route", "example_planned")["planned_route"](plan)
        assert (route.lat, route.lng) == (recorded.lat, recorded.lng)

    def test_a_file_of_points_reads_as_its_points(self, recorded: Track, tmp_path: Path) -> None:
        """A text file of `latitude,longitude` lines, one of them blank, reads as a track of those points."""
        plan = tmp_path / "plan.csv"
        lines = [f"{lat},{lng}" for lat, lng in zip(recorded.lat, recorded.lng, strict=True)]
        plan.write_text("\n".join([*lines[:5], "", *lines[5:]]) + "\n")
        route = load_example("how_to_planned_route", "example_planned")["points_file"](plan)
        assert (route.lat, route.lng) == (recorded.lat, recorded.lng)

    def test_the_planned_route_is_mapped_from_the_cache(
        self, recorded: Track, painted: Path, tmp_path: Path
    ) -> None:
        """A planned route over the fixture's box is painted from the cached payloads alone."""
        plan = tmp_path / "plan.gpx"
        plan.write_text(_gpx_route(recorded))
        written = _run("how_to_planned_route", tmp_path / "out", painted, route_file=plan)
        assert written == tmp_path / "out" / "planned.png"
        assert _is_a_small_card(written)


def _gpx_route(track: Track) -> str:
    """A GPX 1.1 file holding a track's points as a planned route."""
    points = "".join(
        f'<rtept lat="{lat}" lon="{lng}"/>' for lat, lng in zip(track.lat, track.lng, strict=True)
    )
    return (
        '<?xml version="1.0"?>'
        '<gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<rte>{points}</rte></gpx>"
    )


class TestChooseNames:
    """`how_to_choose_names.py` chooses landmarks from the candidate export."""

    def test_the_nearest_summits_are_chosen_nearest_first(self, painted: Path) -> None:
        """Within 600 m of the Ambleside loop the export's summits are these four, nearest first, at their own points."""
        route = Track.from_gpx(painted / "track.gpx")
        export = candidate_export(route, Cache(painted), AMBLESIDE_KEY)
        nearest = load_example("how_to_choose_names", "example_choose")["nearest"]
        chosen = nearest(export, "summit", 600.0)
        assert [landmark.name for landmark in chosen] == [
            "Todd Crag",
            "Loughrigg Fell",
            "Fox How",
            "Lanty Scar",
        ]
        assert (chosen[1].lat, chosen[1].lng) == (54.437455, -3.00837)

    def test_a_class_the_export_lacks_chooses_nothing(self, painted: Path) -> None:
        """A class no candidate has gives no landmarks."""
        route = Track.from_gpx(painted / "track.gpx")
        export = candidate_export(route, Cache(painted), AMBLESIDE_KEY)
        nearest = load_example("how_to_choose_names", "example_choose")["nearest"]
        assert nearest(export, "lighthouse", 600.0) == ()

    def test_the_map_is_written(self, painted: Path, tmp_path: Path) -> None:
        """The script writes the map lettered with its chosen summits."""
        written = _run("how_to_choose_names", tmp_path, painted)
        assert written == tmp_path / "chosen.png"
        assert _is_a_small_card(written)


class UnpluggedFeatures:
    """A feature provider of the reader's own whose server is down: every call raises `ProviderError`."""

    id = "unplugged"
    credit = Credit(text="none", url="https://example.invalid/", short="none")

    def features(self, box: BoundingBox) -> str:
        """Refuse, as a provider whose every endpoint failed does."""
        raise ProviderError(f"no answer for {box}")

    def landcover(self, box: BoundingBox) -> str:
        """Refuse, as a provider whose every endpoint failed does."""
        raise ProviderError(f"no answer for {box}")


class TestFetchFailures:
    """`how_to_fetch_failures.py` says why a fetch failed and paints when it did not."""

    def test_a_spent_budget_is_reported_and_no_map_written(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """With an empty cache and no budget, `main` returns `None`, writes nothing and logs the budget."""
        empty = tmp_path / "cache"
        empty.mkdir()
        written = _run(
            "how_to_fetch_failures", tmp_path / "out", empty, track=AMBLESIDE / "track.gpx"
        )
        assert written is None
        assert not (tmp_path / "out").exists()
        assert [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING] == [
            "out of budget, nothing was sent: Overpass budget of 0 queries spent on this provider",
            "run again with a new provider, or tomorrow",
        ]

    def test_a_provider_that_cannot_answer_is_reported(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A provider error that is not the budget is logged with the cache directory a rerun reads."""
        script = load_example("how_to_fetch_failures", "example_failures")
        cache = Cache(tmp_path / "cache")
        route = Track.from_gpx(AMBLESIDE / "track.gpx")
        got = script["fetch_or_explain"](route, cache, UnpluggedFeatures(), _elevation(), _small())
        assert got is None
        messages = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
        assert messages[0].startswith("the fetch failed: a provider could not answer: no answer")
        assert messages[1] == f"run again later; what was fetched is kept in {tmp_path / 'cache'}"

    def test_a_full_cache_paints_the_map(self, painted: Path, tmp_path: Path) -> None:
        """With the payloads cached, nothing is fetched and the map is written."""
        written = _run("how_to_fetch_failures", tmp_path, painted)
        assert written == tmp_path / "map.png"
        assert _is_a_small_card(written)


@pytest.mark.parametrize("stem", list(GUIDES), ids=list(GUIDES))
def test_the_guide_quotes_its_script(stem: str) -> None:
    """Every Python block of the guide is marked as from its script and is the script's own text."""
    page = REPO_ROOT / "docs" / "how-to" / GUIDES[stem]
    source = (REPO_ROOT / "examples" / f"{stem}.py").read_text()
    blocks = [block for block in fenced_blocks(page.read_text()) if block.lang == "python"]
    assert blocks, f"{page.name} quotes nothing"
    for block in blocks:
        assert block.marker == f"<!-- from examples/{stem}.py -->", f"{page.name}:{block.line}"
        assert block.code in source, f"{page.name}:{block.line} is not the script's text"
