# 021: the rest of the docs show what they say

No issue: asked for directly by the maintainer on 2026-12-26, after spec 020.

## What

Four audits read every how-to, tutorial, explanation and reference page against what spec 020 taught:
a page that describes a look shows it, beside the sentence or snippet that makes it, cropped to where
the effect is. About half the pages fall short, and over twenty how-tos have no picture at all. This
adds the pictures that earn their place, reuses the ones that exist, repairs the ones that do not show
what is said of them, and corrects the errors of fact the audits met.

## Acceptance criteria

- [x] Every picture named in `plan.md` is on its page, beside what it shows, registered, pinned and in
      the gallery; or `plan.md` says why it was dropped.
- [x] Each new picture has been looked at at page width, and what its caption claims can be seen in it.
- [x] A comparison changes only what it is about, and its control is the snippet's own base.
- [x] Each picture is painted from the page's own snippet or values, or its caption says how it differs.
- [x] The errors of fact in `plan.md` are corrected, each checked against the code first.
- [x] No picture shows Lynmouth. No existing image's pixels move, but for those `plan.md` repairs.
- [x] Image budgets hold with the 7 MB total unchanged.

## Out of scope

- Any change to `src/`.
- Pages with nothing to see: networks, caching, licences, providers, the manifest, timings.
- A wider area on a coast (needs a real fetch to be honest), a planned route's angles, the vector
  layers' SVG (the registry has no SVG or rasteriser), and the shadow, glow and dryness sweeps.
