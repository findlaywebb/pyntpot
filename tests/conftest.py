"""Pytest configuration: the golden options, the shared default paint, and the split of a golden run into shards."""

import argparse
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from support.golden_shards import Shard, keep_shard, parse_shard
from support.paths import GOLDEN_DIR

if TYPE_CHECKING:
    from support.default_paint import DefaultPaint

#: The xdist group of every test that reads `default_paint`, so one worker paints it.
DEFAULT_PAINT_GROUP = "default_paint"


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register the golden options: the tolerance, the directory compared with, and the shard."""
    parser.addoption(
        "--golden-tolerance",
        action="store_true",
        default=False,
        help="compare golden plates within a tolerance instead of exactly",
    )
    parser.addoption(
        "--golden-dir",
        type=Path,
        default=GOLDEN_DIR,
        help="directory of golden outputs to compare against (default: the committed goldens)",
    )
    parser.addoption(
        "--golden-shard",
        type=_shard,
        default=None,
        metavar="K/N",
        help="run only shard K of N of the golden tests (default: all of them)",
    )


def _shard(text: str) -> Shard:
    """Read the shard option, so that a shard that does not exist is a usage error."""
    try:
        return parse_shard(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Group the tests that share the default paint, then deselect what `--golden-shard` leaves out."""
    for item in items:
        if "default_paint" in getattr(item, "fixturenames", ()):
            item.add_marker(pytest.mark.xdist_group(DEFAULT_PAINT_GROUP))
    shard = config.getoption("--golden-shard")
    if shard is None:
        return
    kept, left = keep_shard(items, shard)
    config.hook.pytest_deselected(items=left)
    items[:] = kept


@pytest.fixture(scope="session")
def default_paint(tmp_path_factory: pytest.TempPathFactory) -> Iterator["DefaultPaint"]:
    """The test place painted once in the default style, for every test that reads it (ADR 0104).

    The only fixture wider than a module. Teardown fails the run if a test changed the paint.
    """
    # Imported here, because this file also loads in sessions that must not load `pyntpot`.
    from support.default_paint import shared_default_paint  # noqa: PLC0415

    with shared_default_paint(tmp_path_factory.mktemp("test-place")) as paint:
        yield paint


@pytest.fixture
def golden_tolerance(request: pytest.FixtureRequest) -> bool:
    """Return whether golden comparisons run in tolerance mode."""
    return bool(request.config.getoption("--golden-tolerance"))


@pytest.fixture
def golden_dir(request: pytest.FixtureRequest) -> Path:
    """Return the directory of golden outputs the parity tests compare against."""
    return Path(request.config.getoption("--golden-dir")).resolve()
