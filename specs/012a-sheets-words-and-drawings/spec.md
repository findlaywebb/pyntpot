# 012a — Sheets, words and drawings from the command line

GitHub issue: [#68](https://github.com/findlaywebb/pyntpot/issues/68), closed by this PR.
Follows `specs/012-wider-command-line/`. Decision record: ADR 0101
(`docs/decisions/0101-sheets-words-and-drawings-from-the-command-line.md`).

## Problem

Spec 012 left out every command whose code was in `examples/`. A shell user cannot see the
pigments and brushes a theme names, letter a word or paint an SVG file, and has to put a village
in a landmarks file to have it lettered.

## What this adds

- `pyntpot sheet pigments`, `pyntpot sheet brushes`, `pyntpot letter TEXT` and
  `pyntpot drawing FILE.svg`, each writing one image;
- `--place NAME` and `--road NAME` on `pyntpot map`, given once for each name;
- the library calls they need, moved out of the examples, which then use them.

## Acceptance criteria

1. Each command and option runs through `pyntpot.maps.cli.main` in a test, offline. The file a
   command writes is the bytes of the library call it stands for.
2. A failure the user can put right is one line after `pyntpot <command>: error: ` with ADR
   0080's status: 1 for a file, 2 for a value.
3. A road the map does not draw returns 2 and a note off the card 1, also when both options are
   given. A place that is not lettered is logged.
4. Every registered docs image whose script changed is painted to the same bytes.
5. No function is in both `examples/` and `src/`.
6. `docs/reference/cli.md` holds every command and option; the guides that said the command line
   could not do their task show it doing so; the note is deleted.
7. The import contracts are unchanged.

## Out of scope

ADR 0101, "Left out, and why", lists what the note named and this does not add, each with its
reason. None of it is kept as a feature note.
