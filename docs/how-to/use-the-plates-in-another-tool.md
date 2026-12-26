# Use the plates on disk in another tool

Take a map's painted layers into an image editor, a game engine or a print workflow, and
stack them there. Every map `pyntpot` paints leaves its plates in the cache, as WebP files
and a small JSON record, and you can read them with no help from pyntpot.

**Before you start:** map the track once with [`pyntpot map`](map-from-the-command-line.md),
or a script that calls `fetch`, `paint` and `letter`. The plates are written in the cache
directory you named, in `plates/<key>/`, where the key is the 16 characters in the file names
of the cache's payloads (`overpass-f0a137ce97afcb43.json` has the key `f0a137ce97afcb43`).

## What is on disk

![The four plates of one map alone: cream paper; the washes, rivers and roads on white; the route as one dark line on a plain tint; and the names with their leaders on a plain tint.](../images/explanation/map-plates.webp)

*Painted by `examples/map_stages.py` (figure plates). The pen plate is white on nothing; it is shown here as dark ink. The names' plate is transparent too, and both are laid on a tint so that you can see them.*

```text
cache/plates/f0a137ce97afcb43/
├── paper.webp
├── wash.webp
├── pen.webp
├── labels-centreline.webp
├── labels-centreline.json
└── plates.json
```

| File | What it is |
| --- | --- |
| `paper.webp` | The paper, opaque RGB. |
| `wash.webp` | Every pigment laid over the paper, opaque RGB. It is a transmission to multiply with the paper, not a picture to look at alone. |
| `pen.webp` | The route as the nib drew it: white, with its shape in the alpha channel. Written when `route.route_pen` is on, which is the default. The default map does not use it: it draws the route as a solid line when it composes, and that line is in no plate. A map composed with `route_ink.drawn_as` set to `pen` tints this plate instead. |
| `labels-centreline.webp` | The lettering, RGBA, with the ink's own colour and its shape in the alpha channel. A map lettered with `label_trace: outline` has `labels-outline.webp`. Written only when the map has names. |
| `plates.json` | The manifest: the card's size in pixels, the metres a pixel covers and the files written. [The manifest](../reference/manifest.md) lists every key. |

The plates are the size the card was painted at, and `plates.json` says so: `display` is the
width and height of the map, and `render` is the grid the plates were painted on, which is
larger when the card is supersampled. The default card shows 900 by 640 pixels and its plates
are 1800 by 1281. [Cache layout](../reference/cache-layout.md)
describes every file.

## Steps

1. Copy the plates out and make them PNG, which every tool opens. This function does it
    with Pillow and `json` alone, and also writes the stack of the first two plates:

    <!-- from examples/how_to_plates_elsewhere.py -->
    ```python
    def export_layers(plates_dir: Path, out_dir: Path) -> list[Path]:
        """Write each plate of `plates_dir` as a PNG in `out_dir`, with the card they make, and return the paths.

        Args:
            plates_dir: A plates directory, `plates.json` and the plates it names.
            out_dir: Where the PNGs are written; created when missing.

        Returns:
            The paths written: `paper.png`, `wash.png`, `pen.png` when the map has a route pen,
            `labels.png` when it has names, and `card.png`.
        """
        manifest = json.loads((plates_dir / "plates.json").read_text())
        log.info("%d by %d pixels, %.1f m a pixel", *manifest["display"], manifest["mpp_display"])
        out_dir.mkdir(parents=True, exist_ok=True)
        plates = {name: plates_dir / file for name, file in manifest["files"].items()}
        nib = sorted(plates_dir.glob("labels-*.webp"))
        if nib:
            plates["labels"] = nib[0]
        written = []
        for name, source in plates.items():
            path = out_dir / f"{name}.png"
            with Image.open(source) as plate:
                plate.save(path)
            written.append(path)
        with Image.open(plates["paper"]) as paper, Image.open(plates["wash"]) as wash:
            card = out_dir / "card.png"
            wash_rgb = wash.convert("RGB")
            if wash_rgb.size != paper.size:
                wash_rgb = wash_rgb.resize(paper.size, Image.Resampling.LANCZOS)
            ImageChops.multiply(paper.convert("RGB"), wash_rgb).save(card)
        written.append(card)
        return written
    ```

2. Stack them in your tool in this order, bottom first:

    1. `paper.png`, normally.
    2. `wash.png`, with the blend mode Multiply. That gives the map as it was before the route
       and the names, the same as `card.png`.
    3. `pen.png`, tinted to your route's colour and drawn Normal. Fill a layer with the colour
       and use the plate as its mask, because the plate's own colour is white. This is the
       route as the pen drew it, a little rougher than the solid line the default map draws.
    4. `labels.png`, Normal. It already carries its colour.

    The plates hold the paper's grain and the washes' texture, so keep each at its own pixels
    and do not resample one without the others.

3. Where you need the geography, read it from `plates.json`: `mpp_display` is the metres one
    display pixel covers and `card` is the card's box in card metres, as west, south, east,
    north. The route's points are not in the manifest.

## Result

Run `examples/how_to_plates_elsewhere.py` with a plates directory and an output directory:

```bash
uv run python examples/how_to_plates_elsewhere.py cache/plates/f0a137ce97afcb43 out/
```

It logs the card's size and writes `paper.png`, `wash.png`, `pen.png`, `labels.png` and
`card.png` into `out/`:

```text
INFO:__main__:900 by 640 pixels, 6.8 m a pixel
```

`card.png` agrees with the composed map everywhere except under the route and the names,
apart from a handful of pixels beside the route that differ by a level or two. That holds for
a map composed with `route_ink.drawn_as` set to `pen`, whose route is `pen.png`. A map with the
default solid route has a line that no plate holds, so the same stack lacks it. The names are
in `labels.png`.

## When it goes wrong

- `FileNotFoundError: ... plates.json`: the directory is not a plates directory. It is
  `cache/plates/<key>`, one level below `plates`, and the plates exist only once a map has
  been painted.
- The map looks too dark when you stack it: `wash.png` is on Normal. It must multiply.
- The route is white: the pen plate carries no colour of its own. Tint it, as step 2 says.
- `pen.png` is not there: `route.route_pen` is off, so there is no route plate.
- The lettering is missing: the map had no names, or it was painted but never lettered.
  `letter` writes the nib plate, and `pyntpot map` calls it for you.
- A plate is lost when you paint again: painting a track with a new style overwrites its
  plates directory. Copy the plates out first.
