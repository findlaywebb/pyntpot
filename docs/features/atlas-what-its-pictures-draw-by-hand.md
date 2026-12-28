# Say in an atlas what its pictures still draw by hand

GitHub issue: [#294](https://github.com/findlaywebb/pyntpot/issues/294)

**What exists today.** `pyntpot.atlas` paints a map of countries from a list of parts. The gallery's maps made the rest in
their own scripts. This is what is left of that list; the names along rivers and the inset have notes of their own.

- *Letters and the paint under them.* A tint, hachures, water-lines and a river that all stop round a word, from one mask, as
  a lithographer scrapes the stone (`round_words` in `examples/pictures/statistical_map_kit.py`, and again in
  `engraved_land_kit.py`). `gives_way` does it for fine lines alone.
- *Names in a disc* where they fit, and beside it where they do not (`circle_words.py`). `Discs` puts them all beside.
- *Bands that share a trunk and fork*, as Minard's do (`BandTree` in `branching_bands_kit.py`). `Flows` draws each pair by itself.
- *`Isolines`' figures off other parts' words.* `figures_at` puts one where the caller says; nothing moves it off a town's
  name.
- *`Hachures` judged beside the country round them.* One threshold for all of Africa loses the Ahaggar or fills Ethiopia.
- *A map of plain squares*, true along one latitude. `GlobeProjection` takes ten lines of the caller's own.
- *A place as a dab of paint, sized by an amount*, for a crowd of them. `Dots` spreads dots for an amount and marks no place.
- *Strokes led by a surface*, down its fall or along its level, in any pen or brush (`_ways` in `antarctica_ice.py`).
- *Ice shelves* in the carried set. It has the land's edge and not the ice's.

Two are for the paint and not for the map: a dry brush with a direction inside a `WetWash` (`_dry_end` in `iceland_wet.py`),
and a `lift` out of damp paper that stays.

**Possible shape.** The first group is worth the most: every map with letters on it wants it. The rule of three holds for the
rest: add one when a third picture writes it.
