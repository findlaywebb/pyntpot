"""The candidate value: a frozen record compared by value."""

import dataclasses

import pytest

from pyntpot.maps.candidates.candidate import Candidate


def _ambleside() -> Candidate:
    """A place candidate, built from literals."""
    return Candidate("place", "Ambleside", 1, 104.8, (3692.1, 96.4), (5, 5), {"km": 0.1})


def test_a_candidate_cannot_be_changed() -> None:
    """Assigning to a field of a candidate raises."""
    field = "rank"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(_ambleside(), field, 2)


def test_candidates_compare_by_value() -> None:
    """Two candidates built from the same fields are equal, and a changed field breaks it."""
    assert _ambleside() == _ambleside()
    assert _ambleside() != dataclasses.replace(_ambleside(), rank=2)
