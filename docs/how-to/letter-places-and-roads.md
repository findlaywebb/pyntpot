# Letter a settlement or choose the roads

Name a village the map left out, or name the road you walked, in place of the one the map
would pick. `Annotations.places` asks for settlements and `Annotations.roads` asks for
roads, and `letter` takes both.

**Before you start:** you need a track that `pyntpot map` already paints
([Map from the command line](map-from-the-command-line.md)), or a script that calls `fetch`,
`paint`, `letter` and `compose`, such as `examples/route_map.py` from the
[First map](../tutorials/first-map.md) tutorial.

## From the command line

Give `--place` once for each settlement and `--road` once for each road:

```bash
pyntpot map route.gpx -o out/places.png --cache cache/ --contact you@example.org --place Clappersgate --place Waterhead --road A593
```

The plates are current in the cache, so nothing is repainted. Only the lettering and the
composition run. Which names the map can letter is step 1 of the script's steps, and holds
here too. A name it left out is a line in the log:

```text
place 'Elterwater' is not lettered: no settlement of that name near the route
road Greenbank Road is too short on this card to letter
```

## From a script

1. Find out what the map knows. A settlement can be lettered only if it is among the map's
    candidates as a place of kind city, town, village, suburb or hamlet, and lies within
    1.5 km of the route. The Ambleside loop's map holds seven: Ambleside, Rydal,
    Clappersgate, Waterhead, Brathay, Town End and Elterwater. Left to itself it letters two
    of them, Ambleside and Rydal.

2. Name the ones you want. A place is lettered whatever its rank, and does not use up one of
    the map's name slots. A road is named by its number or by the name OpenStreetMap gives
    it, in either case. A road that has a number is lettered by the number, so naming
    `Rothay Road` letters `A593`; one with no number, such as `Under Loughrigg Road`, is
    lettered by its name. This script asks for two places and the A593:

    <!-- from examples/how_to_places_and_roads.py -->
    ```python
    ANNOTATIONS = Annotations(places=("Clappersgate", "Waterhead"), roads=("A593",))
    ```

3. Pass them to `letter` in place of the `None` the first map's script passes:

    <!-- from examples/how_to_places_and_roads.py -->
    ```python
        lettering = letter(plates, basemap, ANNOTATIONS, style)
    ```

4. Run the script. The plates are current in the cache, so nothing is repainted. Only the
    lettering and the composition run.

A name in a landmarks file is another thing: it is lettered as a landmark, with a leader line,
and it replaces the landmarks the map would have chosen
([Letter your own landmarks](letter-your-own-landmarks.md)). A theme's `basemap.pick_roads` is
another again, and setting it does not change which roads are lettered.

## Result

Run `examples/how_to_places_and_roads.py` with your track, a cache directory, an output
directory and a contact:

```bash
uv run python examples/how_to_places_and_roads.py route.gpx cache/ out/ you@example.org
```

It logs the settlements and the roads the map lettered, and writes `out/places.png`:

```text
INFO:__main__:lettered settlement Waterhead
INFO:__main__:lettered settlement Clappersgate
INFO:__main__:lettered settlement Ambleside
INFO:__main__:lettered settlement Rydal
INFO:__main__:lettered road A593
INFO:__main__:wrote out/places.png
```

![The south of the Ambleside map twice. Above, the map's own names: Ambleside, St Mary's, Loughrigg Fell and, at the upper right, the road A591. Below, Clappersgate and Waterhead are lettered as well, the A593 is lettered at the lower left and the A591 is gone.](../images/how-to/names-places.webp)

*Painted by `examples/how_to_names_on_the_map.py` (figure places). The lower map has the annotations above and the upper one has none.*

Without the annotations the same map letters Ambleside and Rydal, and the road A591 where
this one letters the A593. Rydal is north of the part shown.

## When it goes wrong

- `ValueError: no road the map draws is numbered or named 'Mill Lane'`: no road on the card
  carries that number or name. `letter` raises it at once. The Ambleside map draws, for
  example, `A593`, `B5287`, `Rydal Road` and `Lake Road`. The command line prints the same
  words after `pyntpot map: error: ` and exits with status 2.
- The road you named is not lettered, and the map letters its usual road: a road is
  lettered only along a stretch long enough to carry its name, and the log says which was too
  short. When none of the roads you named is long enough, the map falls back to the roads it
  picks. `Greenbank Road` is drawn at Ambleside but too short, so naming it alone gives the
  usual A591. A smaller card needs a longer road: on a card 450 pixels wide `Under Loughrigg
  Road` is too short as well.
- The map letters a number you did not name: the road has that number. `Lake Road` and `Rydal
  Road` are both the A591.
- A place you named is missing, and in a script nothing says why: the name matches no settlement among
  the candidates, or the settlement lies more than 1.5 km from the route. `Elterwater` lies
  1690 m from the Ambleside loop, so it is never lettered, and a name that is no place at
  all, such as `Nowhere`, is left out without a message.
- A place has a different spelling in the data: the match ignores case and nothing else.
  `candidate_export` lists the names the map holds
  ([Choose names from the candidates](choose-names-from-the-candidates.md)).
