"""The placer's drafts are finished once into the frozen `Label` and `Span` records."""

import dataclasses

import pytest

from pyntpot.maps.lettering.drafts import LabelDraft, SpanDraft, finished
from pyntpot.maps.lettering.label import TIER_RIVER, TIER_SPAN, Label, Span

#: The fields the placer's search reads and the drawing does not.
SEARCH_ONLY_LABEL_FIELDS = ("mark", "anchors", "span_range")
SEARCH_ONLY_SPAN_FIELDS = ("side", "rank", "offset_px")


def river_draft() -> LabelDraft:
    """A river's name as the placer leaves it, set along a window of its water."""
    return LabelDraft(
        name="East Lyn",
        kind="river",
        why="the river the route follows",
        px=120.0,
        py=80.0,
        tier=TIER_RIVER,
        size=13.0,
        box=(100.0, 70.0, 160.0, 90.0),
        tx=130.0,
        ty=82.0,
        anchor="middle",
        leader=None,
        lines=[],
        baseline=[(90.0, 80.0), (130.0, 82.0), (170.0, 85.0)],
        window=[(100.0, 80.5), (130.0, 82.0), (160.0, 84.0)],
        flat=False,
        lift=-1.0,
        in_water=True,
        feature_px=9.0,
        intent="",
        mark=[(1.0, 2.0)],
        anchors=[(3.0, 4.0)],
        span_range=(5, 6),
    )


class TestFrozenRecords:
    """The public records refuse assignment and carry no search-only field."""

    def test_a_label_refuses_assignment(self) -> None:
        """Writing to a field of a `Label` raises."""
        label = Label(name="Lynmouth")
        with pytest.raises(dataclasses.FrozenInstanceError):
            label.name = "Lynton"  # ty: ignore[invalid-assignment]

    def test_a_span_refuses_assignment(self) -> None:
        """Writing to a field of a `Span` raises."""
        span = Span(name="Countisbury Hill")
        with pytest.raises(dataclasses.FrozenInstanceError):
            span.i0 = 3  # ty: ignore[invalid-assignment]

    def test_a_label_has_no_search_only_field(self) -> None:
        """The fields only the search for a seat reads are not on a `Label`."""
        names = {field.name for field in dataclasses.fields(Label)}
        assert names.isdisjoint(SEARCH_ONLY_LABEL_FIELDS)

    def test_a_span_has_no_search_only_field(self) -> None:
        """The fields only the offset ladder reads are not on a `Span`."""
        names = {field.name for field in dataclasses.fields(Span)}
        assert names.isdisjoint(SEARCH_ONLY_SPAN_FIELDS)

    def test_a_label_written_on_one_line_reads_its_name(self) -> None:
        """A label with no wrap is written on one line, its name."""
        assert Label(name="Lynmouth").text_lines == ("Lynmouth",)

    def test_a_wrapped_label_reads_its_lines(self) -> None:
        """A wrapped label is written on the lines of its wrap."""
        label = Label(name="Watersmeet House", lines=("Watersmeet", "House"))
        assert label.text_lines == ("Watersmeet", "House")

    def test_a_leader_gives_the_text_end(self) -> None:
        """`lx` and `ly` are the leader's text end, and the anchor without a leader."""
        led = Label(name="Wind Hill", px=1.0, py=2.0, leader=((1.0, 2.0), (30.0, 40.0)))
        bare = Label(name="Wind Hill", px=1.0, py=2.0)
        assert (led.lx, led.ly, bare.lx, bare.ly) == (30.0, 40.0, 1.0, 2.0)

    def test_a_climb_is_a_fact_about_the_ground(self) -> None:
        """A climb is a ground span and a fast stretch is not."""
        assert Span(name="Countisbury Hill", kind="climb").ground
        assert not Span(name="Watersmeet", kind="fast").ground


class TestFinished:
    """`finished` builds each public record once from the placer's drafts."""

    def test_a_label_keeps_every_field_the_drawing_reads(self) -> None:
        """A finished label carries the draft's kept fields, its lists as tuples."""
        (label,), spans = finished([river_draft()], [])
        assert spans == ()
        assert label == Label(
            name="East Lyn",
            kind="river",
            why="the river the route follows",
            px=120.0,
            py=80.0,
            tier=TIER_RIVER,
            size=13.0,
            box=(100.0, 70.0, 160.0, 90.0),
            tx=130.0,
            ty=82.0,
            anchor="middle",
            leader=None,
            lines=(),
            baseline=((90.0, 80.0), (130.0, 82.0), (170.0, 85.0)),
            window=((100.0, 80.5), (130.0, 82.0), (160.0, 84.0)),
            flat=False,
            lift=-1.0,
            in_water=True,
            feature_px=9.0,
            intent="",
        )

    def test_a_wrap_is_kept_as_a_tuple(self) -> None:
        """A finished label's wrap is the draft's lines, as a tuple."""
        draft = LabelDraft(name="Watersmeet House", lines=["Watersmeet", "House"], flat=True)
        (label,), _ = finished([draft], [])
        assert (label.lines, label.flat) == (("Watersmeet", "House"), True)

    def test_a_span_keeps_its_extent_line_and_ticks(self) -> None:
        """A finished span carries its extent, its line and its ticks as tuples."""
        draft = SpanDraft(
            name="Countisbury Hill",
            kind="climb",
            why="the long climb",
            intent="effort",
            i0=60,
            i1=150,
            side=-1,
            rank=2,
            offset_px=21.0,
            line=[(10.0, 10.0), (20.0, 12.0)],
            ticks=[[(10.0, 10.0), (10.0, 14.0)], [(20.0, 12.0), (20.0, 16.0)]],
        )
        _, (span,) = finished([], [draft])
        assert span == Span(
            name="Countisbury Hill",
            kind="climb",
            why="the long climb",
            intent="effort",
            i0=60,
            i1=150,
            line=((10.0, 10.0), (20.0, 12.0)),
            ticks=(((10.0, 10.0), (10.0, 14.0)), ((20.0, 12.0), (20.0, 16.0))),
            label=None,
        )

    def test_a_placed_span_name_is_one_object_in_both_places(self) -> None:
        """A span's label and its entry among the labels finish as the same record."""
        name = LabelDraft(name="Countisbury Hill", kind="climb", tier=TIER_SPAN)
        span = SpanDraft(name="Countisbury Hill", label=name)
        labels, (done,) = finished([river_draft(), name], [span])
        assert done.label is labels[1]

    def test_a_dropped_span_name_is_still_finished(self) -> None:
        """A span whose name was not placed still carries its name, finished."""
        name = LabelDraft(name="Countisbury Hill", kind="climb", tier=TIER_SPAN)
        labels, (done,) = finished([], [SpanDraft(name="Countisbury Hill", label=name)])
        assert labels == ()
        assert done.label == Label(name="Countisbury Hill", kind="climb", tier=TIER_SPAN)

    def test_the_order_is_the_placers(self) -> None:
        """Finished labels and spans come back in the order they were given."""
        labels, spans = finished(
            [LabelDraft(name="Lynton"), LabelDraft(name="Barbrook")],
            [SpanDraft(name="Countisbury Hill"), SpanDraft(name="Watersmeet")],
        )
        assert [lb.name for lb in labels] == ["Lynton", "Barbrook"]
        assert [sp.name for sp in spans] == ["Countisbury Hill", "Watersmeet"]
