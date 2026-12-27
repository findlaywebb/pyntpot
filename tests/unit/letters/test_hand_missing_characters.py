"""What a hand does for a character its face has not got: a likeness, or a gap and a warning."""

import logging

import numpy as np
import pytest

from pyntpot.letters.hand import Hand
from pyntpot.letters.setting import Setting
from pyntpot.letters.style import FaceStyle, HandStyle

#: Where a text of 60 pixels is set, by the name of the way it is.
PLACES: dict[str, dict[str, object]] = {
    "flat": {"anchor": (10.0, 80.0)},
    "path": {"path": ((10.0, 80.0), (390.0, 70.0))},
}


@pytest.fixture(scope="module")
def hand() -> Hand:
    """The default hand, whose face has neither a prime nor a Mars sign."""
    return Hand(FaceStyle(), HandStyle())


def lettered(hand: Hand, how: str, text: str, place: str = "flat", **more: object) -> np.ndarray:
    """Every point a text is written with, or where the ink of its filled letters is."""
    setting = Setting(text, 60.0, **PLACES[place], **more)  # ty: ignore[invalid-argument-type]
    if how == "cover":
        return np.argwhere(hand.cover(setting, hand.generator(3), w=400, h=160))[:, ::-1]
    return np.concatenate([np.array(mark.pts) for mark in hand.write(setting, hand.generator(3))])


@pytest.mark.parametrize("how", ["write", "cover"])
@pytest.mark.parametrize("place", PLACES)
class TestLikeness:
    """A sign with a plain likeness is set as that."""

    def test_a_prime_is_set_as_a_straight_quote(
        self, hand: Hand, how: str, place: str, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Feet and inches take up the room of quotes and reach as high and as far, and nothing is said."""
        sign, quote = (lettered(hand, how, text, place) for text in ("6\u2032 2\u2033", "6' 2\""))
        np.testing.assert_allclose(sign.min(axis=0), quote.min(axis=0), atol=5)
        np.testing.assert_allclose(sign.max(axis=0), quote.max(axis=0), atol=5)
        assert not caplog.records

    def test_a_sign_with_none_is_a_gap_that_is_told(
        self, hand: Hand, how: str, place: str, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The name is lettered without it, and one warning says the character, the text and the face."""
        named = lettered(hand, how, "Rydal\u2642\u2642", place)
        assert named[:, 0].max() < 10 + hand.measure("Rydal", 60.0)[0] + 10
        assert [record.levelno for record in caplog.records] == [logging.WARNING]
        said = caplog.records[0].getMessage()
        assert all(
            part in said for part in ("'\u2642'", "U+2642", "'Rydal\u2642\u2642'", hand.font.name)
        )


def test_a_sign_is_as_wide_as_its_likeness(hand: Hand) -> None:
    """A name is measured as it is written, so a sign set as its likeness takes that one's room."""
    assert hand.measure("6\u2032 2\u2033", 60.0) == hand.measure("6' 2\"", 60.0)


def test_each_row_of_a_block_is_looked_through(
    hand: Hand, caplog: pytest.LogCaptureFixture
) -> None:
    """The warning gives the row the character is in, and a row that is whole has none."""
    lettered(hand, "write", "Rydal Water\u2642", lines=("Rydal", "Water\u2642"))
    assert [("'Water\u2642'" in record.getMessage()) for record in caplog.records] == [True]


def test_a_space_the_face_lacks_is_no_loss(caplog: pytest.LogCaptureFixture) -> None:
    """A gap is what a no-break space is, so nothing is said of one."""
    cursive = Hand(FaceStyle(label_face="quick-cursive"), HandStyle())
    assert not cursive.font.has("\u00a0")
    lettered(cursive, "write", "Rydal\u00a0Water")
    assert not caplog.records
