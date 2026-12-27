"""Tests for how each pigment behaves in water."""

import pytest

from pyntpot.ink import BEHAVIOURS, PIGMENT_REGISTRY
from pyntpot.ink.pigment_behaviour import behaviour

#: Pigments another branch registers.
_NOT_YET = {"pine_soot", "oil_soot", "cinnabar", "azurite", "malachite"}


def test_every_row_is_a_pigment():
    """Each row names a registered pigment, so that none is a misspelling nobody can lay."""
    assert set(BEHAVIOURS) - set(PIGMENT_REGISTRY.names()) <= _NOT_YET


def test_every_painters_colour_has_a_row():
    """The tubes and body colours a picture is painted with have a behaviour of their own."""
    tubes = {"ultramarine", "cerulean", "burnt_sienna", "raw_sienna", "yellow_ochre", "sap_green"}
    body = {"chinese_white", "lead_white", "titanium_white", "naples_yellow", "potters_pink"}
    assert tubes | body | {"indigo", "perylene_maroon", "quinacridone_rose"} <= set(BEHAVIOURS)


def test_every_rating_is_a_share():
    """A rating is from 0 to 1, whatever scale it was given on."""
    for name, row in BEHAVIOURS.items():
        ratings = (row.granulation, row.staining, row.blossom, row.diffusion)
        assert all(0 <= rating <= 1 for rating in ratings), name


@pytest.mark.parametrize(
    ("name", "ratings"),
    [
        ("ultramarine", (0.45, 0.575, 0.6, 0.35)),
        ("perylene_maroon", (0.0, 1.0, 0.75, 0.25)),
        ("potters_pink", (0.0, 0.25, 0.5, 0.5)),
        ("blue_verditer", (0.75, 0.25, 0.5, 0.25)),
    ],
    ids=["ultramarine", "maroon", "potters-pink", "verditer"],
)
def test_the_ratings_are_the_ones_read(name, ratings):
    """The rows hold the ratings as they were read from their source, over 4."""
    row = BEHAVIOURS[name]
    assert (row.granulation, row.staining, row.blossom, row.diffusion) == pytest.approx(ratings)


def test_a_row_says_what_it_rests_on():
    """A row that was not rated says so, and does not pass for one that was."""
    judged = {name for name, row in BEHAVIOURS.items() if row.source.startswith("not rated")}
    assert judged == {"lead_white", "blue_verditer", "azurite", "malachite"}


def test_a_pigment_with_no_row_is_middling():
    """A colour nobody has rated still has a behaviour, between the extremes."""
    row = behaviour("#446688")
    assert 0 < row.granulation < BEHAVIOURS["ultramarine"].granulation
    assert 0 < row.staining < 1


def test_the_table_is_read_only():
    """The shared table cannot be changed by a picture."""
    with pytest.raises(TypeError):
        BEHAVIOURS["indigo"] = BEHAVIOURS["cerulean"]  # ty: ignore[invalid-assignment]
