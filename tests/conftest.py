"""Pytest configuration: the golden options, and the split of a golden run into shards."""

import argparse
from pathlib import Path

import pytest

from support.golden_shards import Shard, keep_shard, parse_shard
from support.paths import GOLDEN_DIR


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
    """Deselect the golden tests that `--golden-shard` leaves to the other shards."""
    shard = config.getoption("--golden-shard")
    if shard is None:
        return
    kept, left = keep_shard(items, shard)
    config.hook.pytest_deselected(items=left)
    items[:] = kept


@pytest.fixture
def golden_tolerance(request: pytest.FixtureRequest) -> bool:
    """Return whether golden comparisons run in tolerance mode."""
    return bool(request.config.getoption("--golden-tolerance"))


@pytest.fixture
def golden_dir(request: pytest.FixtureRequest) -> Path:
    """Return the directory of golden outputs the parity tests compare against."""
    return Path(request.config.getoption("--golden-dir")).resolve()
