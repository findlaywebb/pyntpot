"""`Style.with_fields` copies a style with the named fields of the named groups changed."""

import dataclasses

import pytest

from pyntpot.maps import Style


def test_only_the_named_fields_change() -> None:
    """Fields of two groups change in the copy, every other field keeps its value, and the first style is untouched."""
    style = Style.named("sepia")
    copy = style.with_fields(card={"display_px": 720}, cover={"relief_strength": 2.0})
    assert (copy.card.display_px, copy.cover.relief_strength) == (720, 2.0)
    assert dataclasses.replace(copy.card, display_px=style.card.display_px) == style.card
    assert (
        dataclasses.replace(copy.cover, relief_strength=style.cover.relief_strength) == style.cover
    )
    kept = {"card": style.card, "cover": style.cover}
    assert copy.model_copy(update=kept) == style
    assert style == Style.named("sepia")


def test_nothing_named_is_an_equal_copy() -> None:
    """With no group named the copy equals the style it came from."""
    assert Style().with_fields() == Style()


@pytest.mark.parametrize(
    ("groups", "message"),
    [
        ({"cards": {"display_px": 720}}, r"^no style group 'cards'; did you mean card\?$"),
        (
            {"card": {"display_pixels": 720}},
            r"^no field 'display_pixels' in card; did you mean display_px\?$",
        ),
    ],
    ids=["group", "field"],
)
def test_an_unknown_name_is_refused(groups: dict[str, dict[str, object]], message: str) -> None:
    """A name that is no group, or no field of its group, raises a `ValueError` naming the nearest."""
    with pytest.raises(ValueError, match=message):
        Style().with_fields(**groups)
