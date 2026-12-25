# 0080 — Command and option names of the wider command line

Status: accepted

Issue: #68. Spec: `specs/012-wider-command-line/`. Amends ADR 0069, whose "Named themes
and the command line" said that nothing about themes reaches the command line but
`--style`.

## Context

`pyntpot` had one command, `pyntpot map`, with six options. Three how-to guides said the
command line could not do their task: change the route ink, letter the caller's landmarks,
and refuse the network. `--help` gave no default. `main` caught only `ThemeError`, so a
missing GPX file ended in a Python traceback, and the command-line guide listed exception
classes for its reader to match.

The command line is a second public surface: a script that calls `pyntpot map --offline`
breaks on a rename as a Python caller does. Its names are decided here, once.

## Decision

The command line stays a thin layer. Each command and option is a call into a public name
of `pyntpot.maps` that already exists, and adds no painting, lettering or theme behaviour.
A command that would need a library function that does not exist is not added.

### Commands

| Command | Calls | Why this name |
|---|---|---|
| `pyntpot map` | `fetch`, `paint`, `letter`, `compose` | unchanged |
| `pyntpot theme list` | `Style.themes()` | the names `--style` takes |
| `pyntpot theme check THEME` | `Style.from_theme` | loads, and prints the problems, without painting |
| `pyntpot theme new FILE [--extends THEME]` | `Style.from_theme`, then writes two lines | see below |

The theme commands sit under one `theme` command, a noun then a verb, so that further
nouns (a sheet, a word) can take the same verbs without a flat list of hyphenated names.
`map` stays a single word: it is the command's main use and its name is in every guide.

**`theme new`, not `theme clone`.** The issue's note proposed `theme clone`. The file the
command writes holds the schema directive and `extends: <theme>`, and no value of the
theme it extends. "Clone" promises a copy of every value, which would need a serialiser
from a `Style` back to YAML that the library does not have, and which would also be the
wrong file to start from: a theme is the fields it changes (ADR 0069). `new` says what the
command does. `--extends` is the theme key it writes.

`theme new` never overwrites: it opens the file for exclusive creation. It loads the theme
to extend before it writes, so it cannot write a file that does not load. A `.yaml` path
given to `--extends` is written relative to the new file's directory, because a theme's
`extends` is read from the extending file's directory (ADR 0069), not from where the
command ran.

### Options of `pyntpot map`

| Option | Calls | Notes |
|---|---|---|
| `--size PX` | `Style.model_copy` with `card.display_px` | the name `examples/place_card.py` uses; default is the theme's width, so it is absent from a theme-only run |
| `--route-colour COLOUR` | `Style.with_route_ink(colour=)` | British spelling, as the theme key `route_ink.colour`; no `--route-color` alias |
| `--route-width PX` | `Style.with_route_ink(width_px=)` | display pixels |
| `--landmarks FILE` | `Annotations.model_validate` | TOML, see below |
| `--offline` | `OverpassFeatures(budget=0)`, `OpenTopoData(budget=0)` | a switch; the budget is not exposed as a number |

Unchanged: `-o`/`--output`, `--cache`, `--contact`, `--style`, `--margin-m`,
`--no-attribution`. `--style` keeps its name although its value is a theme: renaming it
would break every guide and script for no gain, and its metavar already says `THEME`.

**The landmarks file.** `--landmarks FILE` reads a TOML file whose top level is one
place's table of `examples/places.toml`: `landmarks`, and optionally `notes`. The option is
named for the commoner of the two. The file is TOML, not YAML, because the examples' file
already is, and the standard library reads it. Any other key is refused, `places`, `roads`
and `spans` of `Annotations` included: each has failure modes the command line would have
to translate (a road the map does not draw), and nothing asked for them. A file with a
place's heading, such as `[oxford]`, is refused with a message that says to remove it; the
command does not take a table name, so one file is one map's landmarks.

**`--contact` stays required with `--offline`.** It is never sent then. Making one
required option depend on another is parser logic with no library call behind it, and a
user who works offline today will fetch tomorrow with the same command.

### Help

Each default is in the help text. The margin's help gives 1500 and the land cover floor of
2600; `--size` and the route options say their default is the theme's. The numbers are
read from the library's constants when the parser is built.

### Exit status and messages

| Status | Meaning |
|---|---|
| 0 | done |
| 1 | the run failed on something outside the command line: a file that is missing, unreadable or not what it should be (the GPX file, the landmarks file, a journal note the card cannot seat), a fetch that failed or that `--offline` refused, or the file `theme new` would overwrite |
| 2 | the command line or the theme is wrong: `argparse`'s own exits, a theme with a problem, an option value the library refuses |

A failure of status 1, or a refused option value, is one line:
`pyntpot <command>: error: <message>`, the form `argparse` uses for its own errors. A
theme's problems keep the form ADR 0069 gave them, one line each after
`pyntpot <command>: ` with no `error:`, because each already names its file, line and key.

Only named errors are caught, each at the call that raises it: `OSError`, the XML parse
error, `KeyError` and `ValueError` from `Track.from_gpx`; `OSError`, the TOML decode error
and the validation error from reading a landmarks file; `ValueError` from
`Style.with_route_ink`, `FetchMargins` and the providers' constructors; `FetchError` from
`fetch`; and `ValueError` from `letter` only when a landmarks file was given, which is the
error `letter` documents for a journal note off the card or without a seat. An error
raised while painting or composing is a defect and keeps its traceback.

### Standard output and standard error

A command's result that is text goes to standard output: the names `theme list` writes.
Progress and problems go to standard error, as before. The package logs and never prints
(enforced by an architecture test), so the result is written through a logger of its own,
`pyntpot.maps.cli.output`, which does not propagate and which `main` gives a handler on
standard output for the length of one call.

### Modules

The entry point stays `pyntpot.maps.cli:main`, and `build_parser` stays beside it. The
commands live in `pyntpot.maps.cli_map` and `pyntpot.maps.cli_theme`, split by command to
stay inside the file budget. None is exported from `pyntpot.maps`.

## Consequences

- The three guides that said the command line could not do their task now show the option.
  The command-line guide lists messages, not exception classes.
- A caller that parsed a traceback from `pyntpot map` for a missing file sees one line
  instead. The exit status for those failures is still 1.
- A missing landmark option value, a bad colour and a bad theme all exit 2, so a script can
  tell "fix the command" (2) from "fix the input or try again" (1).

## Not decided here

Commands for the reference sheets (pigments, brushes, nibs), for lettering a word or a
place card, and for painting an SVG drawing are not added: each needs a library function
that does not exist. `docs/features/cli-wider-commands.md` keeps them, with the verbs they
would take under this scheme.
