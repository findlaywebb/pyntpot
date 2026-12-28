# The gallery's pictures

One script for each finished picture in the [gallery](https://findlaywebb.github.io/pyntpot/pictures/), the helpers they share, and a
file for each family of them. The scripts run on their own:

```bash
uv run python examples/pictures/koi.py out/
```

## Add a picture

1. **Write the script**, `examples/pictures/<script>.py`. It has `main(out_dir, size=...)`, which paints one picture
   `size` pixels wide, writes it as `<script>.png` with hyphens for underscores, and returns its path. Give every length as a
   share of `size`, so that a small one is a quick proof. It uses pyntpot's public names, numpy, Pillow and the helpers here. It reads no
   network and no clock, and every generator it makes has a seed. Do not give it the name of a module of Python's own:
   a `calendar.py` here breaks every script beside it.
2. **Look at it, at its own size**, against a real one:

   ```bash
   uv run python examples/look.py examples/pictures/<script>.py out/ --beside scan.jpg
   ```

   `out/<script>-crops.png` holds seven crops pixel for pixel, with the seven of the reference under them. Change the script and look again until a crop would
   pass for one of a scan. Keep all of this out of the repository: a repainted picture adds its whole weight to every clone for good.
3. **Write its entry** at the end of its family's file, `examples/pictures/<family>.toml`:

   ```toml
   [[picture]]
   script = "full_moon"
   title = "The full Moon"
   alt = "What the picture shows, on one line, for someone who cannot see it"
   how = """
   One paragraph on how it was painted: which functions it leans on, and what is odd about it.
   """
   label = "Pen and one wash, after John Russell, 1805"
   data = "Where its data came from, with a link. The licence."
   reads = ["astronomy/moon.npz"]
   width = 1280
   quality = 82
   beside = { seven_moons = "The same Moon in ink, and how little of it is drawn" }
   ```

   The last six may be left out. `label` is what stands under the picture on the wall: what it is made with and whose way it follows,
   on one line. `beside` names up to three other pictures, by script, with what to look for in each. `data` and `reads` are for a picture that shows data: `reads` lists the files under
   `data/`, and `data` is the only place their source and licence are written. `width` is the width of the file the gallery shows, up to 1,400: about 1,400 suits a
   wide picture, 1,280 a square one and 1,100 a tall one.
4. **Add it to the gallery**:

   ```bash
   PYTHONPATH=tests uv run python tests/golden/make_pictures.py <script>
   ```

   This paints it at full size, writes the picture, its thumbnail and the block means it is pinned by, and writes the gallery's pages and nav again. Over
   350 kB it says so: lower `quality`, then `width`. After a change to an entry's words alone, run it with no script.
5. **Check it**: that the gallery is whole, and that the script paints the picture, small and at full size. `<name>` is the script's, with hyphens:

   ```bash
   uv run pytest tests/docs tests/architecture -n 2
   uv run pytest tests/examples/test_pictures.py tests/golden/test_pictures.py -k <name>
   ```

Commit the script, the entry, any data, and everything the command wrote.

**A merge conflict** in `docs/pictures/*.md` or in the nav's generated lines is never settled by hand: take either side, settle the family files, and run
the command of step 4 with no script.

## Hang it

On the site the gallery is hung: a family's file lists its walls, and a picture that no wall names is hung at the end of its room by its shape. So a
new picture needs nothing more. To give it a place, name it in `hang`:

```toml
hang = [
    ["full_moon", "full_moon@.62,.40"],
    ["seven_moons"],
]
front = 1
```

A wall holds one, two or three pictures. `full_moon@.62,.40` is a detail: a piece of the sheet pixel for pixel, about the point 62 hundredths across
and 40 down. A picture hangs whole once and has one detail at most. `front` is how many of the walls are on the gallery's first page.

A detail is a file, cut by `make_pictures.py` as it paints. For a picture that is already in the gallery:

```bash
PYTHONPATH=tests uv run python tests/golden/make_pictures.py --details <script>
```

Then look at the room: `uv run --group docs mkdocs serve`, and `/pictures/<family>/`. The close view and the stages are painted after a publish, by CI. To have
them here, for the pictures you name:

```bash
PYTHONPATH=tests uv run python tests/golden/make_full_size.py <script> --into .gallery-painted
```

## Add a family

Write `examples/pictures/<family>.toml` with a `title`, a `place` (a number: the gallery runs from the lowest) and an `intro`. That is all: its page
and its line in the nav come with its first picture.

## Share code

`painting_kit.py` holds what every family uses: a page to paint on, and the scripts' command line. The arrays a mark is
given are made by `pyntpot.ink`'s `filled`, `blurred`, `ramp`, `resized` and `edge_distance`. What one
family shares goes in a kit of its own beside it, such as `engraving_kit.py`, so that two families do not edit one file. A helper has no `main`; a
script with one must be in a family's file. A script may import any helper here, and no other picture.

`data/` holds the data files, a directory for each family, each with the script that made it.

## What a family may weigh

350,000 bytes a picture, 250,000 a detail, 4,500,000 a family with its thumbnails and details, 25,000,000 in all. ADR 0115 says why, and what it costs a clone.
