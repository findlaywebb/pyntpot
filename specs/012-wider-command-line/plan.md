# 012 — plan

Revision 2 (after `review-plan.md`).

## Approach

`argparse` only, as now. `pyntpot.maps.cli:main` stays the entry point and `build_parser`
stays where the docs gates import it. One file would pass the 400-line budget, so the
command line is split by command from the start:

| File | Holds |
| --- | --- |
| `src/pyntpot/maps/cli.py` | `build_parser`, `main` (parse, configure logging, dispatch on `args.run`) |
| `src/pyntpot/maps/cli_map.py` | `add_map_parser(commands)`, `run_map(args) -> int`, `CommandError` |
| `src/pyntpot/maps/cli_theme.py` | `add_theme_parser(commands)`, `run_theme_list`, `run_theme_check`, `run_theme_new` |

Each `add_*_parser` sets `set_defaults(run=<function>)`; `main` calls `args.run(args)`.

### Prescribed decisions

- **Exit status.** 0 done. 1 the run failed on something outside the command line: a
  file that is missing, unreadable or malformed (GPX, landmarks), a fetch, or
  `theme new` over an existing file. 2 the command line or the theme is wrong:
  `argparse`'s own exits, a theme with problems, a refused `--route-colour` or
  `--route-width`, an empty `--contact`.
- **Messages.** Logged with `log.error("pyntpot %s: error: %s", command, message)`, one
  line. Theme problems keep today's form, `pyntpot map: <problem>` (no `error:`), and
  `theme check` and `theme new` write `pyntpot theme check: <problem>` and
  `pyntpot theme new: <problem>`.
- **What is caught, and where.** Never a blanket `except Exception` and never a
  `ValueError` caught round the painting stages, so a bug still shows its traceback.
  `run_map` is a sequence of small steps, each catching only its own errors and raising
  `CommandError(status, message)` from them; `run_map` catches `CommandError` once
  (through `_failure`, so the line is logged outside the `except`).
  - `_track(path)`: `OSError` -> 1 `"<path>: <strerror>"`; `ET.ParseError` -> 1
    `"<path> is not a GPX file: <exc>"`; `ValueError` -> 1 `"<path>: <exc>"`; `KeyError`
    (a `trkpt` with no `lat` or `lon`) -> 1 `"<path>: a trkpt has no <key>"`.
  - `_styled(style, args)`: `ValueError` from `with_route_ink` -> 2.
  - `_annotations(path)`: `OSError` -> 1; `tomllib.TOMLDecodeError` -> 1
    `"<path> is not TOML: <exc>"`; a top-level key other than `landmarks` and `notes` -> 1
    `"<path>: unknown key <key>; a landmarks file holds landmarks and notes"`;
    `pydantic.ValidationError` -> 1, one line: `"<path>: <key>: <msg>"` for each refused
    field, joined with `; `. A landmark is a table or a bare name, so pydantic reports a
    refused table a second time as "not a string" under a `Landmark`/`str` branch; that
    second report is dropped and the branch name is left out of the key.
  - `FetchMargins` and the providers: `ValueError` (a margin out of range, an empty
    contact) -> 2.
  - `pipeline.fetch`: `FetchError` -> 1 `str(exc)`.
  - `letter`, only when a landmarks file was given: `ValueError` -> 1 `"<path>: <exc>"`.
    Found while implementing: `letter` documents a `ValueError` for a journal note off the
    card or without a seat, which only a landmarks file can cause from the command line.
    Without a landmarks file `letter` is called bare and nothing is caught.
- **`--size`.** `type=_display_px`, an `argparse` type that refuses a value below 1 with
  `ArgumentTypeError`, so `argparse` exits 2 in its own words. Default `None`: the theme's
  own width, which is 900 unless the theme says otherwise, and the help says so. Applied
  as `style.model_copy(update={"card": dataclasses.replace(style.card, display_px=size)})`,
  the call `examples/place_card.py` makes.
- **`--route-width`.** `type=float`; the range is `with_route_ink`'s to refuse.
- **`--landmarks FILE`.** The file's top level is one place's table from
  `examples/places.toml`: `landmarks` and, optionally, `notes`. Built with
  `Annotations.model_validate({"landmarks": ..., "notes": ...})`, as `place_card.py` does.
- **`--offline`.** `OverpassFeatures(contact, budget=0)` and `OpenTopoData(contact, budget=0)`.
- **Help defaults.** Written into the help string with an f-string at build time
  (`f"... (default: {MARGIN_M:g})"`), not `%(default)s`, because the reference gate
  compares `action.help` with the page's text.
- **Standard output.** `theme list` is the one command whose result is text. The package
  bans `print`, so the names go through a logger, `pyntpot.maps.cli.output`, that does not
  propagate and to which `main` attaches a `StreamHandler(sys.stdout)` for the length of
  the call (added before dispatch, removed in a `finally`). Everything else stays on
  standard error through the root logger, as now.
- **`theme new`.** `FILE` must end `.yaml` (else 2: a theme file is `.yaml`). `--extends`
  defaults to `default`. Order: load `--extends` with `Style.from_theme` (problems -> 2,
  nothing written); refuse an existing `FILE` (1); write, creating parent directories,
  opened with mode `"x"`. The text is the schema directive line the how-to gives, then
  `extends: <target>`, where target is the name as given, or for a `.yaml` path the path
  relative to `FILE`'s directory (`Path.resolve().relative_to(..., walk_up=True)`),
  because `extends` is read from the extending file's directory. `extends: default` is
  written out too, so the file says what it stands on.
- **Names.** `theme new`, not the note's `theme clone`: the file holds no copy of the
  theme's values. ADR 0080 records every name.

## Files to touch

- `src/pyntpot/maps/cli.py`, new `cli_map.py`, `cli_theme.py`.
- `tests/unit/maps/test_cli_map_options.py`, `test_cli_errors.py`, `test_cli_theme.py` (new);
  `tests/unit/maps/test_import_order.py` (two module names added to `MODULES`);
  `tests/unit/maps/test_cache_margins.py` (its one test that pinned a `ValueError` leaving
  `main` for a negative margin now pins status 2 and the message).
- `tests/docs/test_reference_values.py` and `tests/docs/test_docs_commands.py` only where
  a helper cannot walk a nested subcommand (`_parsers` there lists one level; the usage
  pattern allows one word after `pyntpot`). A change there is to the walk, never to what
  is compared.
- `docs/reference/cli.md`, `docs/how-to/map-from-the-command-line.md`,
  `change-the-route-ink.md`, `letter-your-own-landmarks.md`,
  `work-offline-and-reuse-the-cache.md`, `write-a-theme.md` (the theme commands).
- `docs/decisions/0080-command-and-option-names.md`, `docs/decisions/README.md`.
- `docs/features/cli-wider-commands.md` (rewritten to what remains), and
  `docs/features/docs-missing-how-tos.md` where it says `pyntpot map` has no `--size`.

## Files to leave alone

- `src/pyntpot/ink`, `src/pyntpot/letters`, every other `maps` module, `pyproject.toml`
  (the entry point does not move), `tests/golden/`, `docs/images/`, `examples/`,
  `tests/unit/maps/test_cli.py` (it is the proof the old command did not move),
  `CHANGELOG.md` (generated).

## Test plan

Every test calls `pyntpot.maps.cli.main(argv)` and reads the status, `caplog`, `capsys`
and the files written. Painting tests copy `tests/fixtures/lynmouth` into `tmp_path` and
pass `--size 120 --no-attribution`, about ten seconds each, so they are few:

- size: width 240 (also proves the default theme path with `--size`).
- route ink: one cache, three runs (`#0000ff` width 3, `#0000ff` width 12, default);
  pixels near pure blue are absent by default, present with the colour, more with the width.
- landmarks: a file naming Watersmeet (51.22, -3.81); the PNG differs from the run without.
- offline: a full cache paints and leaves the payloads untouched; an empty cache returns 1.
- errors: each row of the "what is caught" list, parametrised with `ids=`, none painting.
- help: `--help` exits 0 and `capsys` holds the three numbers.
- theme: the criteria of spec item 6.

Gates: the brief's stack. No `ink` or `letters` function changes, so no mutation run.
