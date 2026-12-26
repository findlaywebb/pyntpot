# 026 — Ten showpieces

Uses specs 022 to 025, which were cut from what these pictures needed and v0.3.1 lacked.

## Problem

The gallery shows single motifs on a lot of bare paper. It does not show how far the engine
goes: full tonal range, dark grounds, pen shading, letters as paint, or a picture that carries
data. Pushing it that far is also how the next gaps are found.

## The ten

| | Script | Picture | Kind | What it leans on |
|---|---|---|---|---|
| 1 | `agate.py` | A sliced agate with a crystal hollow | art | `wash_cells` |
| 2 | `murmuration.py` | Starlings over a marsh at dusk | art | graded `wash`, `charge`, `ink_lines` |
| 3 | `koi.py` | Koi under lily pads | art | `charge`, `resist`, `salt` |
| 4 | `dahlia.py` | A dahlia set out by the golden angle | illustration | `wash_cells`, lettering |
| 5 | `alphabet.py` | The alphabet, each letter a technique | design | every new function, `Hand.cover` |
| 6 | `skye_poster.py` | A travel poster: the Cuillin from Elgol | design | `Hand.cover`, graded `wash`, SRTM |
| 7 | `star_chart.py` | The northern sky | data | dark ground, `resist`, centred names |
| 8 | `prelude.py` | Bach's Prelude in C as five voices | data | graded `wash`, `ink_lines` |
| 9 | `dark_hours.py` | A year of night at Ambleside | data | `wash` with a data field |
| 10 | `hachures.py` | Yr Wyddfa drawn in hachures | data | `hatch`, `ink_lines`, SRTM |

## Acceptance criteria

- [ ] Ten scripts in `examples/`, each with `main(out_dir, size=...)`, public names only, offline,
      deterministic, with an offline test at a small size.
- [ ] Every number in a data picture comes from a named public source or a published formula, and
      the data file in `examples/data/` says which, with its licence. Nothing is invented.
- [ ] The dark hours agree with published sunset and sunrise times within 5 minutes and with
      published full moons within 12 hours, tested against pinned literals.
- [ ] Each picture is registered, pinned and shown on a new docs page, inside today's image budgets.
- [ ] Gaps found on the way and not built are filed as notes with GitHub issues.

## Out of scope

- A charting layer. New themes. Changing any existing picture.
