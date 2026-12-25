# 0092 — A theme sets the order land cover paints in

Status: accepted

Issue: #147. It amends ADR 0005: `cover_order` leaves `CONSUMER_ONLY` and joins
`CoverStyle`. No pixel moves.

## Context

One cover class shows at each pixel, the later of those that overlap there in
`maps.cover.COVER_ORDER`. ADR 0053 put `campus` (school, college and university land) below
the greens so that Oxford's quads stay green, the maintainer's choice of "quads on top". The
order was a constant, so no theme could choose otherwise.

## Decision

1. `CoverStyle.cover_order` (theme key `cover.cover_order`) is the painting order, bottom
   first. Its default is `COVER_ORDER`, unchanged, so quads stay on top and the town still
   paints over greens.
2. A theme states the whole order, as a list field replaces wholesale (ADR 0069). It names
   each of the twelve classes once. An entry that is no class, a repeat, and the classes
   left out are each a problem at the key's file and line. `CoverStyle` built in Python
   raises `ValueError` for the same faults.
3. `build_basemap` writes the order into `Layers.cover_order`, and the painter reads it
   there as before. A basemap fetched in one style and painted in another keeps the first's
   order, as it keeps the first's card.
4. The field is in `DIGEST_OMITS_AT_DEFAULT`, so no style's digest moves for its being
   added. A changed order moves `base_digest`, and the plates are painted again.

## Rejected

- **A switch for campus alone** (`campus_under_greens`): it settles Oxford and nothing else,
  and would be a second way to say what the order says.
- **Letting a theme leave a class out to drop it**: a missing class is far more often a slip,
  and the land would turn to bare paper with nothing said.
- **Pairwise rules** ("greens over campus"): they can contradict each other, and still have
  to be resolved to one order.
- **Which classes share a wash** (`PAINTED_AS`) stays a constant. `campus` has no pigment of
  its own, so a theme that split it off would need one; and a child theme could turn its
  parent's merge into a chain, which needs a check of the merged chain as casing unions have.
  A theme can already give two classes one pigment and one `cover_cfg`.

## Consequences

- The label placer reads how dark the painted ground is, so a changed order may move a name.
- A cover class added later makes every theme that states an order fail to load until it
  names the class.
- The Oxford card was painted in two other orders to check the field. With `campus` over
  `built` the quads round Radcliffe Camera and the college gardens turn to solid honey,
  while Christ Church Meadow, which is not mapped as college land, stays green. With
  `built` and `works` under every green, small parks and gardens show through the town as
  well.
