# 0099 — A style copied with some fields changed

Status: accepted

Issue: #63. It amends ADR 0068: `Style` gains `with_fields`. Nothing is removed or renamed,
and no pixel moves.

## Context

Changing one field of a style in Python was a copy inside a copy:
`style.model_copy(update={"card": replace(style.card, display_px=720)})`. Six example scripts
and the command line wrote it, and it needs two libraries' idioms, pydantic's and
`dataclasses`'. Only the route ink had a call of its own, `with_route_ink`. `model_copy` also
takes any key: a misspelt group is accepted and changes nothing.

## Decision

1. `style.with_fields(card={"display_px": 720}, ribbon={...})` returns a copy with those
   fields of those groups changed. A theme file is nested the same way.
2. A name that is not a group, or not a field of its group, raises `ValueError` with the
   nearest name. Values are not checked against a theme's types and ranges: a caller in Python
   who builds a group gets no such check either, and the two should not differ.
3. `with_route_ink` stays. It also inks the route's markers, which changing the field does not.

## Rejected

- **`with_display_px(size)`**: one call for each field somebody needs.
- **One group a call, `with_fields("card", display_px=720)`**: two groups then take two copies.
- **Checking values as a theme's are**: it would refuse here what a group accepts when built.

## Consequences

- A type checker cannot see the field names, as it could in `replace`; a wrong one is refused
  when the call runs.
