# Label placement could find better seats, and show why it chose them

GitHub issue: [#113](https://github.com/findlaywebb/pyntpot/issues/113)

**What exists today.** Every placement price is one value a theme sets under
`lettering.placement` (`PlacementStyle`). `placement_report` says why each name went where it
did, term by term, with the runners-up and the card's metrics, and `draw_placement` draws it
over the card. `pyntpot map --placement-report` writes both beside a map, and
`pyntpot placement compare` crops two maps round every name that moved. A repair pass
(`lettering.placement_repair`) is off by default. Pins and leaders take no backing wash. ADRs
0089, 0090 and 0091 hold the decisions, and
[Find out why a name sits where it does](../how-to/move-a-name.md) shows the tools.

**What is left.** The interactive tool, and the quality changes that have not been made.

*An interactive label placement tool* (maintainer, 2026-11-02: "I also want to mock up
label placing tool that lets you drag, click, type. I plan to add more features to this
eventually."):

- It shows a painted card with its names, leaders and pins.
- **Drag** a name to a new seat and its leader follows. **Click** a name to see its cost
  breakdown and its runner-up seats. **Type** to edit a name's text, add a name, or pin
  one where it is.
- What the tool changes is saved as overrides the placer reads, not as edited pixels:
  per-name fixed seats, text overrides and hidden names. A fixed seat could be seated
  first and never moved, as a journal note is (`maps.lettering.notes`), and every other
  name priced round it. The paint stays deterministic, and a card with overrides is
  reproducible and can be pinned in a golden like any other.
- It reads the placement report, so the tool and the tests share one
  model of seats and costs: the report is the tool's data, and a seat the tool shows is a
  seat the placer priced.
- It is the first of several tools the maintainer plans here, so its design leaves room
  for more: a small UI shell that a later tool plugs into, and the placement state (seats,
  costs, overrides) as a plain data model that does not depend on the UI.
- Where it lives is open. The layers `maps -> letters -> ink` hold the library; the tool
  is likely outside them (a separate tool, or a CLI command that serves it), with the
  overrides model in `maps`, and `ink` and `letters` still free of `httpx` and
  `pydantic`. What it runs on is open too: a local web page over a saved card and its
  placement as JSON is likely the simplest, since the painted card is already a PNG and
  the report is already data.

*Placement quality*, still candidates:

- **Price the leader as drawn.** A seat is charged its rail's distance, not the length of the
  leader drawn to it, which is longer at a corner; and the leader is drawn bent, by a random
  fraction of its run (`lettering_furniture.leader`), so a long one can stray from the straight
  line it is priced as.
- **Price the leader's crossings of water.** The metrics report how much of the leaders runs over
  water (`leader_water_px`: 60 px on Ambleside, 40 on Yr Wyddfa). A lake name pinned in its lake
  always crosses some shore, so the price has to allow its own water or move its pin to the
  shore.
- **Price a wrap against the best one-line seat**, not as a flat 26.

Dearer prices alone do not do it. Tried one at a time on the six place cards (Lynmouth and the
five focus places), before and after:

| Price | Names moved | Looks |
|---|---|---|
| `wrap_cost` 60, from 26 | "Rate of Rise" (Y Fenni) | Worse: one line, on a long leader over a road |
| `leader_cost_per_px` 0.6, from 0.4 | "Portree" and "finish" (Skye), "Bridge House" (Ambleside) | Worse on Skye: "finish" lands on the road |
| `leader_cost_per_px` 0.8 | those, "Grasmere", "Magdalen Bridge" and "Castell y Fenni" | Ambleside no better or worse; Skye as above |

The repair pass moves four names on those cards, and none looks better for it: it buys clear
space with a longer leader. A dearer leader and the pass together have not been tried.

**Decided** (maintainer, 2026-11-02): the prices are a theme's; the backing wash comes off the
leaders and the pins; the repair pass is behind a switch; the compare is a command. All four are
built.

**Open question** (for the maintainer). What form does the placement tool take (a local web
page, a desktop app, a notebook widget), and where does it live against the layers? Do its
overrides belong in the YAML theme (a theme that `extends` the card's own), or in a file per card
(beside the caller's annotations)?

An outcome its spec could adopt: a card lettered with a fixed seat, a text override and a hidden
name paints the same pixels on every run, and the other names are priced round the fixed seat.

Not in it: what is named (the picks), the hand's lettering and the nib, where a span's bracket is
drawn (`place_spans`), and the backing wash's own shape (ADR 0066). Related: #50.
