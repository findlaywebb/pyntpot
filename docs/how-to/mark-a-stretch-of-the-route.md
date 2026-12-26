# Mark a stretch of the route

Mark a climb, a stop or a bad section on your map: a line drawn beside that stretch of the
route, with a name lettered along it. Pass `letter` an `Annotations` value whose `spans`
say where each stretch starts and ends.

**Before you start:** you need a script that calls `fetch`, `paint`, `letter` and
`compose`, such as `examples/route_map.py` from the [First map](../tutorials/first-map.md)
tutorial. The command line has no option for spans.

## Steps

1. Write each stretch as a `SpanRequest`: a name, and one start and one end. This script
    marks two stretches of the Ambleside loop, by kilometres along the route:

    <!-- from examples/how_to_mark_a_stretch.py -->
    ```python
    STRETCHES: tuple[SpanRequest, ...] = (
        SpanRequest(name="Up Loughrigg Fell", kind="climb", from_km=2.2, to_km=4.2),
        SpanRequest(name="Rydal Water", kind="shore", intent="good", from_km=5.4, to_km=6.9),
    )
    ```

    State each end in whichever way you have to hand:

    | Start | End | What it counts |
    | --- | --- | --- |
    | `from_km` | `to_km` | kilometres along the route |
    | `from_i` | `to_i` | the index of a track point, from 0 |
    | `from_s` | `to_s` | seconds from the first point |

    You can mix them, such as `from_km` with `to_i`. Seconds work only when every point of
    your GPX track has a `time`.

2. Choose the ink with `intent`. `note`, the default, is purple. `good` is green,
    `warning` is red and `celebration` is gold. `kind` is a word of your own for what the
    stretch is, kept with the placed span.

    ![The same stretch of the route beside Rydal Water four times, with a thin line beside it and the name Rydal Water along the line. The line and the name are purple for note, green for good, red for warning and gold for celebration.](../images/how-to/names-intents.webp)

    *Painted by `examples/how_to_names_on_the_map.py` (figure intents). Only `intent` changes from map to map.*

3. Put the stretches in order, the one you most want first. A map carries at most three
    spans, and the later ones are dropped.

4. Pass them to `letter` in an `Annotations` value, where the script passed `None`:

    <!-- from examples/how_to_mark_a_stretch.py -->
    ```python
        annotations = Annotations(spans=STRETCHES)
        lettering = letter(plates, basemap, annotations, style)
    ```

5. Run the script. The plates are current in the cache, so nothing is repainted. Only the
    lettering and the composition run.

## Result

![Most of the Ambleside map. A thin purple line follows the crimson route up the fell, lettered Up Loughrigg Fell, and a thin green line follows it below the lake, lettered Rydal Water.](../images/how-to/names-stretch.webp)

*Painted by `examples/how_to_names_on_the_map.py` (figure stretch), with the two stretches above. Loughrigg Fell in dark ink is one of the map's own landmarks.*

Run `examples/how_to_mark_a_stretch.py` with your track, a cache directory, an output
directory and a contact:

```bash
uv run python examples/how_to_mark_a_stretch.py route.gpx cache/ out/ you@example.org
```

It logs each span the map carries, with the track points it resolved to, and writes
`out/stretch.png`:

```text
INFO:pyntpot.maps.lettering.spans:span 'Rydal Water' is drawn on the other side: 156 px of mark there against 77 px here
INFO:__main__:marked Up Loughrigg Fell, points 112 to 216
INFO:__main__:marked Rydal Water, points 277 to 353
INFO:__main__:wrote out/stretch.png
```

A purple line follows the route up Loughrigg Fell with the name beside it, and a green one
follows the shore of Rydal Water. The first line of the log says that the green line had more
room on the other side of the route from the one first tried. `lettering.spans` holds the
placed spans, which is where the script reads the names and points it logs.

## When it goes wrong

- `ValidationError: ... a span needs exactly one to_* value, got 0`: a `SpanRequest` has no
  end, or two. Give exactly one of `from_i`, `from_km` and `from_s`, and exactly one of
  `to_i`, `to_km` and `to_s`.
- The log says `span 'Rydal Water' does not land on the route` and the span is missing: its
  end is not after its start once both are resolved. Check the kilometres against the
  route's length.
- The log says `a span given in seconds needs a clock this caller has not got`: you used
  `from_s` or `to_s` and the track has no times. Use kilometres or point indices.
- The log says `card carries 3 spans; 4 were asked for`: you asked for more than three. The
  first three in your order are kept.
- A span is drawn on the other side of the route from where you expected: the lettering
  chose the side with more room. The log names the span and says so.
