# The how-to guides could cover the common map tasks

GitHub issue: [#173](https://github.com/findlaywebb/pyntpot/issues/173)

**What exists today.** `docs/how-to/` holds seventeen guides and an index. Six of them came
from the review's list of tasks with no guide
(`specs/005-feature-scoping/review/03-how-to.md`, "Missing how-tos"): changing the card's
size or resolution, marking a stretch of the route, pinning journal notes, mapping a
planned route, choosing names from the candidate export, and handling a failed fetch in a
script. Each of the five that needs Python has a script in `examples/` that
`tests/examples/test_how_to_map_tasks.py` runs offline on the Ambleside fixture.

**What the feature would add.** A guide for each task still without one:

1. **Add relief or turn it off**: `basemap.hillshade_mode` and `contour_interval`, and how
   they sit beside `cover.relief_strength`, which `docs/how-to/write-a-theme.md` already
   shows.
2. **Use another font for the lettering**: `face.label_face` takes a `.ttf` path.
3. **Letter a settlement or pick roads**: `Annotations.places`, and `Annotations.roads`,
   which letters the roads it names, by name or number (as opposed to `basemap.pick_roads`
   in a theme).
4. **Draw your own map from `vector_layers`.**
5. **Fetch a wider area** (`--margin-m`).
6. **Get another variation through the seeds.**
7. **Letter a title on your own picture.**
8. **Map many tracks sharing one cache.**
9. **Change a wash colour in your own painting.**
10. **Use the plates on disk in another tool.**

**Possible shape.** One page a task, in `docs/how-to/` and the nav, each with a
command-line path first where `pyntpot map` can do it and Python second. Code a guide
quotes lives in a new `examples/how_to_*.py` held by an offline test, as the six above do.
The size guide becomes one line once `pyntpot map` takes `--size` (`cli-wider-commands.md`,
#68).

**Related.** `cli-wider-commands.md` (#68).
