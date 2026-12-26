# 019 plan

## Step 1, #82

Touch:

- `tests/support/paths.py`: `FIXTURE_DIR`, `KEY` and `GOLDEN_DIR` name Ambleside. Every map test reads
  those three, so most of the move is this file and the literals pinned from it.
- The tests whose behaviour Ambleside does not show, one by one, as the spec's table says.
- The synthetic coordinates in the tests: moved by one offset into Ambleside's box, then by hand where
  the smaller box does not hold them.
- `tests/architecture/test_coordinates.py`: Lynmouth's box goes, and the preview's opens only to its
  own files.
- `tests/golden/ambleside/`, `docs/images/how-to/command-line.webp` and its master: painted, looked at,
  then pinned.
- `tests/golden/repaint.py`: `--no-lynmouth` becomes `--no-goldens`. The workflow's artifact filter
  follows the paint directories' new name.
- `CONTRIBUTING.md`, `GLOSSARY.md` (test place), the preview README, the how-to pages, the gallery.

Leave alone: `src/`, the tolerances, the smoke and paper pins, the preview's payloads and images, the
ADRs, and every earlier spec but the one task line that names #82.

## Step 2, #90

Touch: one session-scoped fixture of the default-style paint, the modules that read it, their
`xdist_group`, `golden_shards.COSTS`, `CLAUDE.md`'s fixture rule, and an architecture test that keeps
the exception to one.

Leave alone: tests that paint because painting is what they prove (the command line, the example
scripts, the parity goldens' own use of `make_golden.py`).

## Self-review against `.claude/agents/plan-reviewer.md`

- *Does a behaviour lose its test?* Two layers would have (`mapped_sea`, `park`), found by reading
  each pinned set against Ambleside's; both get a payload of their own.
- *Does the coast lose its golden?* At full size, yes. A 3 % change to the sea is caught by the docs
  images, and Lynmouth's own wash and map did not catch it (ADR 0103).
- *Can the shared paint hide an order dependence?* Only through a write, so a write must fail the run,
  not rely on a docstring.
- *Does one group become the bottleneck under xdist?* Measured before and after.
