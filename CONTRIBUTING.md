# Contributing

This page is for work on pyntpot itself. How to use it is on [the documentation site](https://findlaywebb.github.io/pyntpot/).

## The gate

Run this before every commit. It is what CI runs.

```bash
uv sync && uv run prek run --all-files && uv run pytest
```

The pinned plate hashes and the goldens are exact on the machine that made them. A numpy on another CPU or OS can round a last bit the other way, so anywhere else add `--golden-tolerance`, as CI does; it compares those plates within a bound instead (ADRs 0006, 0030 and 0051). A test that still fails with the flag is yours.

Plain `uv run pytest` runs one test at a time, so a failure reads in order and a debugger works. To run on every core, as CI does:

```bash
uv run pytest -n auto --dist loadgroup
```

`--dist loadgroup` keeps tests that share a painted map on one worker, so the map is painted once; such a test's ID prints with a `@<group>` suffix, which you drop to rerun it. A golden test that needs the test place in the default style takes the `default_paint` fixture, which joins it to their group and hands out copies of one paint; the run fails at its end if a test wrote to the paint itself (ADR 0104). To reproduce a parallel failure, rerun it serially (without `-n` and `--dist`) with the `--randomly-seed=N` the run printed; if it passes serially, the failure depends on which tests shared a worker, which is coupled state to fix.

The golden tests can be split into shards of about equal cost, and a new golden test joins one by itself. CI runs them whole, on one macOS runner (`docs/runbooks/performance.md` says why). To run one shard's tests here:

```bash
uv run pytest -m golden --golden-tolerance --golden-shard=1/2 -n auto --dist loadgroup
```

A red gate means fix the code. Never loosen a contract or a budget to get green. Changing
a contract is an ADR in `docs/decisions/`.

`numpy`, `pillow` and `fonttools` carry floors, not pins, and Dependabot updates them. The golden parity test stays exact, so a bump that moves golden pixels is a regeneration decision, not a loosened tolerance.

Property tests live in `tests/property`. To reproduce a failure, use the `@reproduce_failure` blob Hypothesis prints, or pass `--hypothesis-seed=N`. `--randomly-seed` alone does not reproduce one, because pytest-randomly does not seed Hypothesis. CI runs derandomised through Hypothesis's built-in `ci` profile, so a CI failure repeats on every run of that commit.

Coverage is gated in CI only (ADR 0011); plain `uv run pytest` stays coverage-free. To check it locally, run a fresh coverage run, then the two gates:

```bash
CI=true uv run pytest -m "not golden and not benchmark" --cov
uv run coverage report --include="src/pyntpot/ink/*,src/pyntpot/letters/*" --fail-under=95 --precision=2
uv run coverage report --include="src/pyntpot/maps/*" --fail-under=92 --precision=2
```

Mutation testing (ADR 0012) is advisory: no pull-request or scheduled job runs it, and its score has no threshold. Agents run it locally on the changed functions after every implementation that changes `ink` or `letters` functions, once the suite is green; anyone may also run it after writing tests for a module, before a release, or when a test feels weak. On GitHub, open Actions → Mutation → Run workflow, pick the branch, and choose a mode: `changed` (the default) tests the functions the branch changed against `base` (default `main`); `pattern` tests the space-separated mutmut patterns in `pattern`, such as `pyntpot.ink.polyline*`; `all` tests the whole scope in `[tool.pyntpot.mutation] shards` parallel shards, about 12 hours of runner time. The run's summary shows the score and the survivor count, and each shard's artifact holds its stats and surviving mutants. Locally, pass mutmut a pattern; it needs Linux or macOS, because it forks. Results land in `mutants/`, which git ignores, and `uv run mutmut results` lists them.

```bash
uv run mutmut run "pyntpot.ink.polyline*"
```

To test the functions the branch changed, as the workflow's `changed` mode does (Linux: `prlimit` caps each process's memory, so a runaway mutant cannot take the machine down; on macOS drop `prlimit --as=3500000000 --` and use `xargs <"$patterns"`):

```bash
patterns=$(mktemp)
uv run python tests/mutation/scope.py --base origin/main --out "$patterns"
xargs -r -a "$patterns" prlimit --as=3500000000 -- uv run mutmut run
uv run mutmut results | grep -v 'not checked'   # survivors and untested mutants
uv run mutmut show <mutant-name>                # one mutant's diff
```

`no tests` means no test in the mutation selection reaches the function, typically one only `maps` tests call: write a focused `ink` or `letters` test for it. For each survivor, write a focused test that fails against the mutant, or, when the mutant changes no behaviour (an equivalent mutant), list it in the PR description with the reason. An empty pattern list means the branch changed no function in scope, and there is nothing to run.

Benchmarks live in `tests/benchmarks`; a plain `uv run pytest` calls each once, untimed, as a smoke test. `docs/runbooks/performance.md` says what they measure. To time them locally:

```bash
uv run pytest -m benchmark --benchmark-enable
```

## The public surface snapshot

`tests/architecture/public_surface.txt` holds one line for every public signature: each function a layer package exports, with its parameters, defaults and return type; each class, with its bases, decorators, fields, methods and properties; each type alias; and each name the root package exports. A change to the surface shows in review as a diff of that file, and `tests/architecture/test_public_surface_snapshot.py` fails while the file is stale. After a change you mean, regenerate it and commit the result with the change:

```bash
PYTHONPATH=tests uv run python -m architecture.public_snapshot
```

The lines are read from the source with griffe, not from the imported package, so every supported Python gives the same file. A diff of the file is a public-API change, which needs an ADR.

## Golden and docs images

The test place's goldens (`tests/golden/ambleside/`), the docs images (`docs/images/`) and their masters (`tests/golden/docs/`) move only in a golden regeneration, which has its own ADR (ADRs 0006 and 0036 set out the process). `make_golden.py` and `make_docs_images.py` paint them; their `--compare` logs one line per image. Golden runs are slow (the whole `-m golden` suite takes about 27 minutes on four cores), so run the images a change can reach, not the suite.

The gallery's finished pictures (`docs/pictures/`) are golden tests with the mark `picture` as well, since each takes 7 to 60 seconds: `-m "golden and not picture"` is the suite without them, and `-m "golden and picture"` is them alone. They are pinned by the means of their blocks before they were encoded (`tests/golden/pictures/`), not by a master, and `make_pictures.py` paints them (ADR 0115). To see what a change to the engine moves in them:

```bash
PYTHONPATH=tests uv run python tests/golden/make_pictures.py --all --out /tmp/repaint
PYTHONPATH=tests uv run python tests/golden/diff_images.py /tmp/diffs --before . --after /tmp/repaint
```

To see what a change moves before committing anything, repaint into a scratch directory and diff it with the working tree. NAMEs are docs image paths under `docs/images/`; none means all of them, and `--no-goldens` or `--no-docs` skips a half:

```bash
PYTHONPATH=tests uv run python tests/golden/repaint.py /tmp/repaint map-styles/sepia.webp hero.webp
```

It writes the paints to `/tmp/repaint/tree/` at their repository paths and the review images to `/tmp/repaint/diffs/`. To diff a branch's committed images instead, against `main` (add `--after-ref REF` to compare two refs without checking either out), or any two directories of one layout:

```bash
PYTHONPATH=tests uv run python tests/golden/diff_images.py /tmp/diffs --ref origin/main
PYTHONPATH=tests uv run python tests/golden/diff_images.py /tmp/diffs --before OLD --after NEW
```

For each image whose pixels differ it writes `<path>.diff.png` (before, after, a heat map of the difference and a key) and `<path>.crop.png` (the most-changed region, a small one enlarged by a whole factor with nearest-neighbour so each pixel is a crisp block, with a locator), and `summary.json` and `summary.md`: per image, the size, the fraction of pixels past channel delta 2 (flagged past the 0.5% parity bound), the largest delta, the changed box, and whether the change is local or widespread. It never fails on what moved; the parity tests are the gate.

**A PR that moves a golden or docs image shows the review images in its body** (ADR 0052). Publish them to the orphan branch `pr-assets`, under your branch's name, and paste the block it prints (also written to `/tmp/diffs/pr-body.md`) under "Golden and docs images" in the PR description:

```bash
PYTHONPATH=tests uv run python tests/golden/publish_diffs.py /tmp/diffs --push
```

It builds one commit on the fetched tip of `origin`'s `pr-assets` in a temporary worktree and pushes it as a fast-forward, so your branches, index and working tree are untouched and no local `pr-assets` branch is made. Without `--push` it is a dry run: the same block is written, but its links are not live until a publish with `--push`. If someone else publishes at the same moment, it fetches their tip and rebuilds on it, three times at most. Each image is an `<img src="https://github.com/findlaywebb/pyntpot/raw/<12-char sha>/<path>" alt="…" width="720">` tag on its own line between blank lines (`--width` sizes the diff images; crops keep their size), because the GitHub MCP tools mangle Markdown `![…](…)` images and long URLs when they post a PR body, and this short form survives them; paste the block unchanged. The links name the `pr-assets` commit, so republishing after another change leaves an earlier PR comment's images as they were; paste the new block. When the golden workflow fails on CI, its `golden-diffs-ubuntu-latest` artifact, or `golden-diffs-macos-15-<shard>` for a macOS shard, holds the same review images for every paint past the bound, beside the fresh paints.

## Spec flow

One feature is one spec dir under `specs/NNN-name/`, one branch and one pull request.
Write `spec.md`, then `plan.md`, and have the plan reviewed before any code. See
`specs/README.md`.

Three skills under `.claude/skills/` are copied from an MIT-licensed upstream; see
`.claude/skills/THIRD-PARTY-LICENSES.md`.

## Commits and pull request titles

- Commits on a branch: imperative, one line. They are squashed away on merge.
- The pull request title becomes the commit on `main`, so it is a Conventional Commit
  (ADR 0042): `type(scope): description`, for example
  `fix(maps): keep a river name inside the card`. Types: `feat`, `fix`, `perf`, `docs`,
  `refactor`, `test`, `build`, `ci`, `chore`. Scopes: `ink`, `letters`, `maps`, `cli`,
  `docs`, `tests`. Add `!` before the colon for a breaking change. A CI check enforces it.
- Any other change a user would notice goes one per line, in the same form, under
  "Changelog" in the pull request description. The release changelog is drafted from
  these with git-cliff.
- A commit made by an agent session ends with the attribution
  trailers its session gives (`Co-Authored-By:`, `Claude-Session:`); no
  other trailers.

## Place names in tests and examples

Use real UK places, the focus places first, spread across regions so no file clusters
round one area. A few landmark city names are fine. Never invent a name. Use Welsh names
for Welsh places. Where a string is drawn, measured or compared, pick a real name of the
same length.

- **Focus places:** the Lake District, Ambleside, Keswick, the Highlands, Skye, Eryri,
  Oxford, Y Fenni.
- **Towns and villages:** Aberhonddu, Ambleside, Aviemore, Bakewell, Braemar,
  Buxton, Castleton, Crucywel, Glencoe, Grasmere, Hawes, Keswick, Machynlleth, Malham,
  Pitlochry, Settle, St Ives, Trefynwy, Y Fenni, Zennor.
- **Rivers:** Dee, Derwent, Eden, Exe, Kennet, Medway, Severn, Tay, Tweed, Wysg. The Dee
  and the Severn cross into England and keep their English names; the Wysg is wholly
  Welsh and takes its Welsh name.
- **Roads:** A470, A5, A66, A591, A82, A9, B4521.
- **Parks and landmarks:** Regent's Park, Dovedale, Malham Cove, Cat Bells, Yr Wyddfa.

Coordinates always stay inside a fixture box. Ambleside is the test place (ADR 0103): put a
synthetic coordinate in its box unless a test needs another place. The preview fixture has a
box of its own on the Exmoor coast, which only its own files may use, with the names that
belong to it (Lynmouth, Lynton, East Lyn River, Watersmeet).

## Writing docs

These conventions apply to the README and everything under `docs/`. The pictures carry
the style; the words stay plain.

- **Voice:** second person, present tense, British English, sentence-case headings. Follow
  the Google developer documentation style guide, except its spelling. Use glossary terms
  only (`GLOSSARY.md`). Prefer studio verbs ("paints", "lays a wash", "letters") to
  "renders" and "generates". No hype words. No em or en dashes.
- **Traps:** "sheet" is the paper's noise fields, not paper. "Canvas" is the pixel grid.
  "Map" never appears in `ink` or `letters` pages. Never call what the engine does a
  "filter", an "effect" or a "shader".
- **Images by page type:** the README, tutorials and explanation pages show an image on
  every page. How-to guides show a result image where one exists. Reference pages show
  none, except the swatch sheets.
- **Every image** is registered in an entry module (`tests/support/docs_images_*.py`) that `tests/support/docs_images.py` puts in the registry. Its caption reads
  "Painted by `examples/<stem>.py`", with the seed where the script takes one. Its alt
  text says what the picture shows or what changed. Lettered text in an image is
  repeated as real text beside it.
- **A finished picture** is not registered there. It is a script and an entry in
  `examples/pictures/`, whose README says how to add one and how to look at it (ADR 0115). The
  gallery's pages under `docs/pictures/` are generated: edit the family files, never the pages.
- **The gallery on the site** is not those pages but the hang that `tests/gallery_hook.py` puts in their
  place when the site is built (ADR 0120). `tests/support/hung_*.py` writes its pages, and
  `hung-gallery.css` and `hung-gallery.js` under `docs/` are its style and its script. After a change to
  any of these, walk it in a browser as well as running the tests: `specs/040-inspiring-gallery/walk.js` says how.
- **Places:** use the focus places for new figures. The Lynmouth names appear only on the
  theme preview card. Never invent a name.
- **Designed gaps** are stated as capability facts, never as roadmap numbers.

**Glossary:** to add or change a term, edit `GLOSSARY.md`, then run
`PYTHONPATH=tests uv run python -m support.glossary` to regenerate the site's glossary page
and the tooltips; the docs tests fail until you do. A reader term's Tooltip lists the
forms a page underlines, or reads `no` for an everyday word such as "map" or "wash".

Before you commit docs, search the human-facing prose (everything except
`docs/decisions/`) for em and en dashes; the search finds none.

## Security scanning

CodeQL runs through GitHub's default setup, not a workflow file in this repository.
Report vulnerabilities as described in `SECURITY.md`.
