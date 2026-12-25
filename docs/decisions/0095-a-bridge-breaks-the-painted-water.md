# 0095 — A bridge breaks the painted water under its road

Status: accepted

Issue: #209. Amends 0068: `pyntpot.maps` gains `Bridge`, `Layers` gains `bridges`, and
`BasemapStyle` gains `bridge_gap_px`, a theme's `basemap` key.

## Context

The road ink is glazed over the water ink, so where they cross the two make a dark tangle.
A hand-drawn map stops the river short of the road and marks the bridge's edges.

Every cached payload already carries the `bridge` tag, on `FeatureWay.tags` (ADR 0078); the
basemap dropped it. Of the committed fixtures Oxford tags 86 road ways as bridges, Y Fenni 24,
Ambleside 33, Lynmouth 14 and Skye 136. None carries `layer`.

A real bridge is much shorter than the painted river is wide: at Ambleside's scale ten metres
is a pixel and a half, and the Rothay is painted at eight.

## Decision

1. `basemap.bridge_gap_px` is the bare paper left each side of a bridged road, in display
   pixels, 0 (no bridge) by default.
2. A road way whose `bridge` tag is set and not `no` marks its piece. `Layers.bridges` holds
   those pieces with their road's band. `layer` alone marks nothing, and nor does a tunnel.
3. `bridges` is filled only when the style the basemap is built with draws bridges, and is
   left out of `Basemap.canonical` while empty. The query, the payload and the cache are
   unchanged, and no base hash moves.
4. The painter takes the piece as saying which road is a bridge and about where. The **deck** is
   the run of that drawn road over painted water: every run the piece spans, or the nearest
   within 10 display pixels. The cap keeps a road that shares a narrow valley with its river
   from becoming one long bridge.
5. Under the deck and the gap the water, whether ink, lake or sea, is lifted to the paper. The land's
   washes are not. A nib in the lanes' ink draws a parapet along each edge, turned out at its
   ends. The road is then laid in its own class's colour.
6. All this goes between the water's ink and the road's, so it lies under every road and under
   the roads' casings.
7. A piece shorter than one display pixel is not drawn. Without this Skye's coast roads, which
   cross a burn every kilometre, became one unbroken bridge; with it the map keeps the Skye
   Bridge and the crossing at Dornie.

## Alternatives not taken

- **A line effect on a `bridge` class.** The casing and reserve ring a whole class's ink; a
  bridge is a stretch of a line, and the ring would follow it over land.
- **Always filling `bridges`.** Every base hash and manifest would move, for an option that is off.
- **Bridges over roads and railways, and an order by `layer`.** The map draws no railway, and
  two roads that cross are not a tangle of two inks. `layer` is read nowhere.
- **Dashed tunnels.** Another feature; a tunnel is drawn as it was.

## Consequences

- A basemap fetched with bridges off has none to paint: turning them on takes another `fetch`,
  which reads the same payloads and requests nothing.
- Where bridges stand a few pixels apart, as at Lynmouth harbour, their parapets crowd.
- One gap serves every road class.
