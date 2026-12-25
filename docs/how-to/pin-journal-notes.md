# Pin journal notes to the map

Write a sentence of your own on the map, joined to the place it is about: where you ate,
where it rained, where the view opened. Pass `letter` an `Annotations` value whose `notes`
hold each sentence and its point.

**Before you start:** you need a script that calls `fetch`, `paint`, `letter` and
`compose`, such as `examples/route_map.py` from the [First map](../tutorials/first-map.md)
tutorial. From the command line, put the notes in the file
`pyntpot map --landmarks` reads.

## Steps

1. Write each note as a `JournalNote`: the text, and the latitude and longitude of the
   point it is about. This script pins two to the Ambleside loop:

   <!-- from examples/how_to_journal_notes.py -->
   ```python
   NOTES: tuple[JournalNote, ...] = (
       JournalNote(text="Lunch on the terrace, Grasmere below", lat=54.442324, lng=-3.015681),
       JournalNote(text="Pelter Bridge: boots off, feet in", lat=54.445164, lng=-2.978826),
   )
   ```

   Keep each note to 60 characters and the map to 6 notes. Those limits are
   `MAX_NOTE_CHARS` and `MAX_NOTES`, from `pyntpot.maps`. A note is lettered on one or two
   lines.

2. Pass them to `letter` in an `Annotations` value, where the script passed `None`:

   <!-- from examples/how_to_journal_notes.py -->
   ```python
       annotations = Annotations(notes=NOTES)
       lettering = letter(plates, basemap, annotations, style)
   ```

   The notes are seated before any other name. They are never moved or dropped
   afterwards, and they do not count against the theme's `label_max`.

3. Run the script. The plates are current in the cache, so nothing is repainted. Only the
   lettering and the composition run.

## Result

![A hand-painted map of the Isle of Skye: pale washes of land and sea, a dark route looping across the island, four journal notes lettered in the hand, one for each day of the trip, and the names Portree and The Cuillin](../images/places/skye.webp)

*Painted by `examples/place_card.py` with `examples/themes/skye.yaml`. The four notes, one
for each day, are read from `examples/places.toml`.*

Run `examples/how_to_journal_notes.py` with your track, a cache directory, an output
directory and a contact:

```bash
uv run python examples/how_to_journal_notes.py route.gpx cache/ out/ you@example.org
```

It logs each note the map letters and writes `out/notes.png`:

```text
INFO:__main__:2 of 6 notes, each up to 60 characters
INFO:__main__:pinned 'Lunch on the terrace, Grasmere below'
INFO:__main__:pinned 'Pelter Bridge: boots off, feet in'
INFO:__main__:wrote out/notes.png
```

To keep your notes in a file beside your landmarks, read them from a TOML table as
`examples/place_card.py` does. [Letter your own landmarks](letter-your-own-landmarks.md)
shows the file.

## When it goes wrong

- `ValidationError: ... String should have at most 60 characters`: a note is too long.
  Shorten the sentence.
- `ValidationError: ... Tuple should have at most 6 items after validation, not 7`: the
  map has too many notes. Keep the six you most want.
- A note points at the wrong place: the point is where its leader line ends. Check the
  latitude and longitude, and that you have not swapped them.
- Other names moved or went missing when you added notes: the notes are seated first, and
  the other names take what room is left. Use fewer or shorter notes, or lower
  `label_max` in your theme so that fewer landmarks compete ([Write a theme](write-a-theme.md)).
