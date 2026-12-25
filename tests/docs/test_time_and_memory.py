"""The time and memory page states the facts it takes from the code as the code holds them.

The page's timings are measurements and are not checked. What it says about the code is:
the default card size, the count of elevation calls and the pause after each, the style
keys it names, and that it says what machine and how the figures were taken.
"""

import dataclasses
import re

from pyntpot.maps import CardStyle, Style
from pyntpot.maps.cache import ELEVATION_SAMPLES
from pyntpot.maps.providers.opentopodata import PAUSE_S

from support.site_pages import DOCS

PAGE = DOCS / "reference" / "time-and-memory.md"
#: The points one OpenTopoData call carries, as the self-hosting guide states it.
POINTS_A_CALL = 100
_STYLE_KEY = re.compile(r"`(\w+)\.(\w+)(?:: [\w]+)?`")


def test_the_default_card_size_is_the_models() -> None:
    """The page gives `display_px` and `supersample` their `CardStyle` defaults."""
    card = CardStyle()
    assert f"The defaults are {card.display_px} and {card.supersample}." in PAGE.read_text()


def test_the_cold_run_counts_the_providers_calls() -> None:
    """The page's elevation calls and pause are the cache's sample count and the provider's pause."""
    calls = ELEVATION_SAMPLES * ELEVATION_SAMPLES // POINTS_A_CALL
    text = PAGE.read_text()
    assert f"{calls} OpenTopoData calls" in text
    assert f"a pause of {PAUSE_S} seconds after each call" in text
    assert f"at least {int(calls * PAUSE_S)} seconds of pauses" in text


def test_every_style_key_the_page_names_is_a_field() -> None:
    """Each backticked `group.field` on the page whose group is a style group is a field of it."""
    style = Style()
    found = [
        (group, name)
        for group, name in _STYLE_KEY.findall(PAGE.read_text())
        if group in Style.model_fields
    ]
    assert found, "the page names no style field"
    for group, name in found:
        fields = {f.name for f in dataclasses.fields(getattr(style, group))}
        assert name in fields, f"{group}.{name} is not a style field"


def test_the_page_says_how_the_figures_were_taken() -> None:
    """The page has the machine, the versions, the date and the command in its method table."""
    text = PAGE.read_text()
    for row in ("| Machine |", "| Load |", "| Versions |", "| Date |", "| Command |"):
        assert row in text, f"the method table lacks {row}"
