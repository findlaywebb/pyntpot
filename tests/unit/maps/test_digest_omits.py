"""The fields left out of a digest at their default: unique names, and which digest an effect moves."""

import dataclasses
from collections import Counter

import pytest

from pyntpot.ink import Casing, Reserve
from pyntpot.maps import EffectStack, Style
from pyntpot.maps.line_effects import BUILT_IN_PRESETS
from pyntpot.maps.style import DIGEST_OMITS_AT_DEFAULT

#: The default style's `digest`, `base_digest` and `lettering_digest`, measured before the effect fields.
DEFAULT_DIGESTS = ("0c921416bdec603b", "ebe16b5246aeb21f", "697f1410d401ae12")


def _digests(style: Style) -> tuple[str, str, str]:
    """The style's `digest`, `base_digest` and `lettering_digest`."""
    return style.digest(), style.base_digest(), style.lettering_digest()


def _with_basemap_stack() -> Style:
    """The default style with a `cased` stack on `major`."""
    default = Style()
    basemap = dataclasses.replace(
        default.basemap, line_effects={"major": BUILT_IN_PRESETS["cased"]}
    )
    return default.model_copy(update={"basemap": basemap})


def _with_route_stack() -> Style:
    """The default style with a `cased` stack on the route."""
    default = Style()
    ink = dataclasses.replace(default.route_ink, effects=BUILT_IN_PRESETS["cased"])
    return default.model_copy(update={"route_ink": ink})


class TestTheUnionsAndReserves:
    """An empty `casing_unions` and an absent or off reserve move no digest."""

    def test_casing_unions_is_named(self) -> None:
        """`casing_unions` is in `DIGEST_OMITS_AT_DEFAULT`."""
        assert "casing_unions" in DIGEST_OMITS_AT_DEFAULT

    def test_a_set_union_moves_the_base_and_whole_digest(self) -> None:
        """A set union moves `base_digest` and `digest`, not `lettering_digest`."""
        cased = EffectStack(effects=(Casing(width_px=1.0),))
        basemap = dataclasses.replace(
            Style().basemap,
            line_effects={"major": cased, "minor": cased},
            casing_unions=(("major", "minor"),),
        )
        digest, base, lettering = _digests(Style().model_copy(update={"basemap": basemap}))
        assert digest != DEFAULT_DIGESTS[0]
        assert base != DEFAULT_DIGESTS[1]
        assert lettering == DEFAULT_DIGESTS[2]

    def test_an_off_reserve_moves_nothing(self) -> None:
        """A reserve of width 0 is dropped, so every digest is the default's."""
        off = EffectStack(effects=(Reserve(width_px=0.0, pool=0.5),))
        basemap = dataclasses.replace(Style().basemap, line_effects={"major": off})
        assert _digests(Style().model_copy(update={"basemap": basemap})) == DEFAULT_DIGESTS

    def test_a_live_reserve_moves_the_base_digest(self) -> None:
        """A reserve of width 2 on `major` moves `base_digest`."""
        live = EffectStack(effects=(Reserve(width_px=2.0),))
        basemap = dataclasses.replace(Style().basemap, line_effects={"major": live})
        moved = Style().model_copy(update={"basemap": basemap})
        assert moved.base_digest() != DEFAULT_DIGESTS[1]


class TestTheOmitNames:
    """The names the digest leaves out at the default."""

    def test_the_two_effect_fields_are_named(self) -> None:
        """`line_effects` and `effects` are in `DIGEST_OMITS_AT_DEFAULT`."""
        assert "line_effects" in DIGEST_OMITS_AT_DEFAULT
        assert "effects" in DIGEST_OMITS_AT_DEFAULT

    def test_the_held_ends_switch_moves_a_digest_only_when_turned(self) -> None:
        """`brush.stroke_hold_ends` moves every digest a brush is in, once it leaves its default."""
        brush = Style().brush
        turned = dataclasses.replace(brush, stroke_hold_ends=not brush.stroke_hold_ends)
        digest, base, _ = _digests(Style().model_copy(update={"brush": turned}))
        assert digest != DEFAULT_DIGESTS[0]
        assert base != DEFAULT_DIGESTS[1]

    def test_the_nib_following_the_line_moves_the_lettering_digest_only_when_turned(self) -> None:
        """`nib.label_pen_follows_line` moves the lettering digest once it leaves its default."""
        nib = Style().nib
        assert "label_pen_follows_line" in DIGEST_OMITS_AT_DEFAULT
        turned = dataclasses.replace(nib, label_pen_follows_line=True)
        digest, base, lettering = _digests(Style().model_copy(update={"nib": turned}))
        assert digest != DEFAULT_DIGESTS[0]
        assert base == DEFAULT_DIGESTS[1]
        assert lettering != DEFAULT_DIGESTS[2]

    def test_a_placement_price_moves_only_the_lettering_once_it_is_changed(self) -> None:
        """Another price in `lettering.placement` letters the map again and repaints no plate."""
        lettering = Style().lettering
        dearer = dataclasses.replace(lettering.placement, wrap_cost=40.0)
        lettering = dataclasses.replace(lettering, placement=dearer)
        digest, base, lettered = _digests(Style().model_copy(update={"lettering": lettering}))
        assert digest != DEFAULT_DIGESTS[0]
        assert base == DEFAULT_DIGESTS[1]
        assert lettered != DEFAULT_DIGESTS[2]

    @pytest.mark.parametrize("name", DIGEST_OMITS_AT_DEFAULT, ids=DIGEST_OMITS_AT_DEFAULT)
    def test_each_name_matches_exactly_one_field_across_all_groups(self, name: str) -> None:
        """The rule matches by name, so a name two groups share would omit both."""
        fields = Counter(
            spec.name
            for group in Style.model_fields
            for spec in dataclasses.fields(getattr(Style(), group))
        )
        assert fields[name] == 1

    def test_the_names_are_listed_once(self) -> None:
        """No name appears twice in the tuple."""
        assert len(set(DIGEST_OMITS_AT_DEFAULT)) == len(DIGEST_OMITS_AT_DEFAULT)


class TestWhatAnEffectMoves:
    """A set stack moves the digests of the group that holds it, and no other."""

    def test_the_default_digests_are_pinned(self) -> None:
        """The default style's three digests are the ones measured before the fields existed."""
        assert _digests(Style()) == DEFAULT_DIGESTS

    def test_a_basemap_stack_moves_the_base_and_the_whole_digest(self) -> None:
        """A set `basemap.line_effects` moves `base_digest` and `digest`, not `lettering_digest`."""
        digest, base, lettering = _digests(_with_basemap_stack())
        assert digest != DEFAULT_DIGESTS[0]
        assert base != DEFAULT_DIGESTS[1]
        assert lettering == DEFAULT_DIGESTS[2]

    def test_a_route_stack_moves_only_the_whole_digest(self) -> None:
        """A set `route_ink.effects` moves `digest` and neither of the other two."""
        digest, base, lettering = _digests(_with_route_stack())
        assert digest != DEFAULT_DIGESTS[0]
        assert (base, lettering) == DEFAULT_DIGESTS[1:]

    def test_two_different_stacks_give_two_digests(self) -> None:
        """A change of a number inside a stack moves the digest."""
        wide = EffectStack(effects=(Casing(width_px=2.4),))
        basemap = dataclasses.replace(Style().basemap, line_effects={"major": wide})
        other = Style().model_copy(update={"basemap": basemap})
        assert other.base_digest() != _with_basemap_stack().base_digest()

    def test_a_value_equal_to_off_moves_nothing(self) -> None:
        """An empty or all-off stack is dropped when built, so every digest is the default's."""
        off = EffectStack(effects=(Casing(width_px=0.0),))
        basemap = dataclasses.replace(Style().basemap, line_effects={"major": off})
        ink = dataclasses.replace(Style().route_ink, effects=off)
        style = Style().model_copy(update={"basemap": basemap, "route_ink": ink})
        assert _digests(style) == DEFAULT_DIGESTS


class TestTheWaterOptions:
    """The options for what is drawn in and over the water."""

    @pytest.mark.parametrize(
        ("name", "value"),
        [
            ("water_lines", 3),
            ("water_line_brush", "RIV6-a"),
            ("water_line_gap_px", 7.0),
            ("bridge_gap_px", 3.0),
        ],
        ids=["count", "brush", "gap", "bridge"],
    )
    def test_a_water_option_moves_the_base_digest_only_when_set(
        self, name: str, value: object
    ) -> None:
        """Each field, once off its default, repaints the plates and leaves the lettering."""
        basemap = dataclasses.replace(Style().basemap, **{name: value})
        digest, base, lettering = _digests(Style().model_copy(update={"basemap": basemap}))
        assert digest != DEFAULT_DIGESTS[0]
        assert base != DEFAULT_DIGESTS[1]
        assert lettering == DEFAULT_DIGESTS[2]
