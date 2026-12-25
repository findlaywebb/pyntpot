# A lake's blooms can be cut by its shore

GitHub issue: [#247](https://github.com/findlaywebb/pyntpot/issues/247)

Area: maps (painter).

A bloom seated at the edge of a wash is cut by it, and its pale centre then reads as the
land reaching into the water. The sea did this until #223 (ADR 0084): `sea_layer` in
`src/pyntpot/maps/painter/water.py` now sets `Blooms.edge_clear`, which keeps each bloom's
centre away from the shore.

The lake wash in the same file takes its blooms straight from `job.bloom(lake_cov, "lake")`
and leaves `edge_clear` at 0, so a lake's blooms can still be cut the same way. This was
found by reading the code. No card has been picked out that shows it.

Possible fix: set `edge_clear` on the lake's blooms too. A lake narrower than about twice
the clearance would then carry no bloom at all, so try it on the cards with large and small
lakes before choosing the value. It moves every card with a lake, so it needs a golden
regeneration window.
