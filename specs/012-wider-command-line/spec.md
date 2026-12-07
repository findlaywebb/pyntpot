# 012 — A wider command line

GitHub issue: [#68](https://github.com/findlaywebb/pyntpot/issues/68) (the command line
could reach more of the library). This PR does the part of it that is a thin call into the
public API today. The note `docs/features/cli-wider-commands.md` is rewritten to hold what
remains, so the issue stays open.

Decision record: ADR 0080 (`docs/decisions/0080-command-and-option-names.md`).

## Problem

`pyntpot` has one command, `pyntpot map`, with six options. Three how-to guides say the
command line cannot do their task (route ink, landmarks, offline), `--help` shows no
default, and a missing GPX file ends in a Python traceback. Nothing about themes is
reachable but `--style`.

## What this adds

Options on `pyntpot map`, each a call into the existing public API:

- `--route-colour '#rrggbb'` and `--route-width PX`, through `Style.with_route_ink`;
- `--landmarks FILE`, a TOML file holding one place's table as `examples/places.toml`
  writes it (`landmarks` and `notes`), read into `Annotations`;
- `--size PX`, the card's display width, as `examples/place_card.py --size` sets it;
- `--offline`, both providers built with `budget=0`;
- the default of `--margin-m` and `--size` and the land cover floor in `--help`;
- a failure the user can fix (a missing or unreadable file, a file that is not GPX, a
  track that is not a track, a bad landmarks file, a refused option value, a `FetchError`)
  logs one line `pyntpot map: error: <message>` and returns a status, with no traceback.

Theme commands:

- `pyntpot theme list` writes the packaged themes' names (`Style.themes()`), one a line;
- `pyntpot theme check THEME` loads a name or a `.yaml` file with `Style.from_theme`,
  logs each problem and returns 2, or returns 0, and paints nothing;
- `pyntpot theme new FILE [--extends THEME]` writes a theme file that extends a theme and
  overrides nothing, and refuses to overwrite a file.

## Acceptance criteria

1. Each new option and command runs through `pyntpot.maps.cli.main` in a test, offline,
   over the committed Lynmouth fixture or a temporary directory. No mocking, no network.
2. `--size 120` writes a 240-pixel-wide PNG. `--route-colour` changes the route's pixels,
   `--route-width` their count. `--landmarks` changes the lettering.
3. `--offline` over an empty cache returns 1, logs the budget refusal after
   `pyntpot map: error: ` and writes no payload; over a full cache it paints.
4. A missing GPX file, a file that is not XML, a one-point track, a missing or invalid
   landmarks file and a failed fetch return 1 with one `pyntpot map: error: ` line; a
   refused `--route-colour`, `--route-width` or `--size` returns or exits 2. No test of
   these sees an exception leave `main`.
5. `pyntpot map --help` holds `default: 1500`, `900` and `2600`.
6. `theme list` writes exactly the five names to standard output; `theme check sepia`
   returns 0; `theme check` of a file with a misspelt key returns 2 with the problem after
   `pyntpot theme check: `; `theme new` writes a file that `theme check` passes and that
   loads equal to the theme it extends; a second `theme new` of the same file returns 1
   and leaves it unchanged; `--extends nope` returns 2 and writes nothing.
7. The existing command is unchanged for existing arguments: the existing tests in
   `tests/unit/maps/test_cli.py` pass unedited, the golden map included.
8. `docs/reference/cli.md` lists every command, option and help text and its synopsis is
   the parsers' usage (the existing docs gates); the three how-tos that said the command
   line could not do their task show the option; `map-from-the-command-line.md` lists the
   new messages. No file under `docs/images/` or `tests/golden/` changes.
9. No change under `src/pyntpot/ink` or `src/pyntpot/letters`, and no new name in
   `pyntpot.maps.__all__`.

## Out of scope (stays in the note)

- Reference sheets (pigments, brushes, nibs), lettering a word or a place card, and
  painting an SVG drawing: each needs a library function that does not exist (the sheets
  and the wordmark are example scripts; there is no SVG reader).
- `--contact` stays required with `--offline`.
- A theme written out in full (every field of the theme it extends): there is no
  serialiser.
