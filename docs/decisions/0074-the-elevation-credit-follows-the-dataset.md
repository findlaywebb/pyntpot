# 0074 — The elevation credit follows the dataset

Status: accepted

Issue: #160. Amends ADR 0016 (the credit each provider carries) and ADR 0068 (the public
surface: `OpenTopoData` gains one method). Both stay as written otherwise.

## Context

`OpenTopoData` samples whatever dataset it is given, and its `id` names that dataset, but
its `credit` was a class attribute fixed to NASA SRTM. A map built from the public server's
`eudem25m`, or from a private server holding other data, was credited to NASA SRTM on the
card and in `basemap.credits`. The basemap's source line had the same fault: the layers
wrote the literal `SRTM 30 m via OpenTopoData` whenever an elevation payload was cached,
whichever provider wrote it. The only remedy was to turn the credit off and write one by
hand.

## Decision

1. **The credit follows the dataset.** `OpenTopoData(...).credit` is an instance value.
   `srtm30m` and `srtm90m` are credited to NASA SRTM, with the text, link and short line
   unchanged from before, so the default provider's card is the same byte for byte. Any
   other dataset is credited under its own name: `Elevation: <dataset> via OpenTopoData`,
   short line `elevation: <dataset>`.
2. **`with_credit` replaces it.** `OpenTopoData.with_credit(credit)` returns a copy of the
   provider owed the given `Credit`, whatever the dataset; the provider it is called on is
   unchanged. This is how a dataset's own attribution wording, or a private server's data,
   reaches the card. The copy has the same server, dataset, `id`, client and pause; its
   call count starts at the original's and is counted apart afterwards.
3. **The class attribute stays.** `OpenTopoData.credit`, read on the class, is still the
   NASA SRTM credit, the default dataset's, so code that reads it there keeps working.
4. **The source line comes from the provider.** `fetch` writes the elevation provider's
   `credit.text` as the basemap's elevation source line. A reader that has only the cache
   (`vector_layers`, `layers.basemap`) holds no provider, and the cached grid does not say
   who wrote it, so there the line is `elevation grid read from the fetch cache`: it names
   no dataset rather than a wrong one.
5. **Nothing else moves.** The `Elevation` protocol, the provider's `id`, the cache key,
   the cached payload's bytes and the base hash are unchanged: `sources` and `credits`
   were never in the hash input (`Basemap.canonical`).

## Alternatives rejected

- A table of every public dataset's attribution wording. The wording is each licence's,
  some of it exact (EU-DEM asks for a named funding statement), and a private server may
  hold anything under any name. Two names that are certainly SRTM are derived; everything
  else is named plainly and left to `with_credit`.
- A `credit=` keyword on the constructor, as the issue first proposed. The constructor
  already takes six arguments, the lint budget's limit (`max-args = 6`), and every one of
  them is public, so a seventh would mean loosening the budget or breaking a signature.
  A method adds the capability with neither.
- A `source` member on the `Elevation` protocol. It would break every provider a caller
  has written, for a line the credit's text already gives.
- Recording the provider in the cached elevation payload. `ElevationGrid.to_json` is the
  cache format and the fixtures pin its bytes.

## Consequences

- A caller on a dataset other than the two SRTM ones sees `elevation: <dataset>` on the
  card where it said `elevation: NASA SRTM`. That is the fix.
- `VectorLayers.sources` no longer names SRTM for a cached grid.
- `docs/how-to/credit-the-map-data.md` and `docs/how-to/self-host-providers.md` describe
  `with_credit` in place of turning the credit off.
