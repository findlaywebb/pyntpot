# Architecture

pyntpot is a single distribution, `pyntpot`, with one package under `src/`. It paints
hand-drawn watercolour and pen-and-ink raster images, with route maps as its first
application.

## Layers

The layering is `maps | atlas -> charts -> letters -> ink`: each layer imports only the layers to its right, `maps`
and `atlas`, side by side, do not import each other, and `maps` does not import `charts`.

- `pyntpot.ink` is the painting engine: the sheet of paper and its noise fields, brushes,
  stamps, washes, pigment compositing, raster I/O and reading an SVG drawing (ADR 0087). It imports no other pyntpot layer.
- `pyntpot.letters` is hand lettering: the vendored font, tracing glyphs to strokes by
  centreline or outline, and the hand that writes them. Of the other layers it imports
  `ink` only.
- `pyntpot.charts` is charts engraved, ruled and coloured by hand: where a value goes (measures, panels,
  dials), the parts of a chart, the manner it is made in, and the painting of one (ADR 0117). A part says what
  it wants drawn, as shapes, lines and settings, and only `painting.py` lays paint. It imports `letters` and `ink`.
- `pyntpot.atlas` is countries, continents and the whole Earth: the outlines it carries (Natural Earth's), the globe
  projections, the map panel that a chart's parts stand on, and the parts that only a map has (ADR 0118). It imports
  `charts`, `letters` and `ink`.
- `pyntpot.maps` is the route-map application: data providers, the cache, projection,
  layers, plates, label placement, composition, style and the CLI. It imports `letters`
  and `ink`. The style is `style.py` and `style_groups.py`; the `theme_*` modules read,
  check and merge the YAML themes, with `ruamel.yaml`, and the packaged themes and their
  schema are in `maps/themes/`. `ink`, `letters`, `charts` and `atlas` import none of `httpx`, `pydantic` and `ruamel.yaml`.

The boundary is enforced by import-linter (`[tool.importlinter]` in `pyproject.toml`) and
the AST fitness tests in `tests/architecture/`. See `BOUNDARIES.md`.

The public surface is `pyntpot.__all__` and the `__all__` of each layer package (ADR 0026);
a name in no `__all__` is private. Every name a public signature reaches is itself public,
exported from its layer package (ADR 0068, `tests/architecture/test_public_signatures.py`).
Every public signature is pinned, one line each, in `tests/architecture/public_surface.txt`,
so a changed parameter, default or return type shows in review (`CONTRIBUTING.md`, "The
public surface snapshot").
`examples/` holds the tutorial scripts, one per rung, which import only public names
(`tests/architecture/test_examples.py`) and run offline under `tests/examples/`.
