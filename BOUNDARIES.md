# Boundaries

One page: who owns what, who may import whom. The machine-readable version is
`[tool.importlinter]` in `pyproject.toml` plus `tests/architecture/`. **Those checks are
the contract**; this page is the orientation read. Changing a boundary is an ADR
(`docs/decisions/`).

The layering is `maps | atlas -> charts -> letters -> ink`: dependencies point towards `ink`, `maps` and `atlas`, side by
side, do not import each other, and `maps` does not import `charts`. import-linter
enforces it as a layers contract and a contract for that last rule, and another keeps `httpx`, `pydantic` and
`ruamel.yaml` out of `ink`, `letters`, `charts` and `atlas` (ADRs 0010, 0069, 0117, 0118).

| Layer | Owns | May import |
|---|---|---|
| `pyntpot.ink` | The painting engine: sheet, noise, brush, stamp, wash, pigment, raster I/O, reading and painting an SVG drawing (ADRs 0087, 0101) | nothing outside `ink` |
| `pyntpot.letters` | Hand lettering: the font, tracing glyphs to strokes, the hand, the named reference sheets (ADR 0101) | `ink` |
| `pyntpot.charts` | Charts by hand: measures, panels and dials, the parts of a chart, manners, painting one (ADR 0117) | `letters`, `ink` |
| `pyntpot.atlas` | Countries, continents and the Earth by hand: the carried outlines, globe projections, map panels, the parts of a map (ADR 0118) | `charts`, `letters`, `ink` |
| `pyntpot.maps` | Route maps: providers, cache, projection, layers, plates, placement, compose, style, and the whole `pyntpot` command line (ADR 0101) | `letters`, `ink` |

Hard rules the checks enforce:

- `pyntpot` imports no `matplotlib`, `pandas`, `jinja2` or `yaml` (PyYAML).
- `ink`, `letters`, `charts` and `atlas` import neither `httpx`, `pydantic` nor `ruamel.yaml`; `maps` reads
  theme files with `ruamel.yaml` (ADR 0069).
- No `maps/theme_*` module but `theme_schema` imports `pyntpot.maps.style` or the
  `pyntpot.maps` package: `style.py` imports the loader, so the loader must not import
  `style.py` (enforced by `tests/architecture/test_theme_imports.py`).
- The package never touches `os.environ` / `os.getenv`: config is injected.
- No clock reads, no module-level randomness, no `uuid` imports.
- No `print()` anywhere in `src/`; logging only.
- Soft file budget of 400 lines, in `src/` and in `tests/`. A spike signals a god module;
  split it.
- Public data only (D16). Every coordinate pair in `src/`, `tests/`, `docs/`, `examples/`
  and the root docs lies inside a fixture's box (`tests/architecture/test_coordinates.py`).

Public surface discipline: each package `__init__.py` exports only what is public, and
its module docstring states purpose, non-goals and invariants. Keep both current; they are
the first thing an agent reads. Every name a public signature reaches is public (ADR 0068,
`tests/architecture/test_public_signatures.py`), and every public signature is pinned in
`tests/architecture/public_surface.txt`, regenerated with
`PYTHONPATH=tests uv run python -m architecture.public_snapshot`.
