# 0115 — The picture gallery: its scripts, its registry, its budgets and its pins

Status: accepted

Spec: `specs/032-picture-gallery/`. Amends 0033 (the docs images' registry, budgets and masters) for finished
pictures alone, 0034 (the site's nav) and 0026 (where an example may live).

## Context

ADR 0033 made a rule for the docs' figures: each is one entry in a Python module, has a share of a 7 MB total,
and keeps a lossless master beside it, because CI cannot compare a lossy file pixel by pixel. The ten finished
pictures of spec 026 were put through the same rule. Each took an edit in six places, and the ten cost 0.81 MB of images and 0.95 MB
of masters: a master weighs more than its picture. Some seventy more are planned, in five new families, and there is no limit after that. 0.22 MB of
the total is left. Each takes 7 to 60 seconds to paint, so eighty would add some 35 minutes of processor time to a
golden suite whose macOS job is already the slowest check a pull request waits for.

A finished picture is also not a figure. A figure shows a point, small. A picture is looked at, and at the width a page
shows it (688 CSS pixels in this theme) a sharp screen needs about 1,376.

## Decision

- **A gallery picture is a script and an entry.** The script is in `examples/pictures/`. The entry is a
  `[[picture]]` in its family's file beside it, `examples/pictures/<family>.toml`: script, title, alt text, how it was painted, the
  source and licence of its data and the files it reads, and, where the defaults do not suit, its width and quality. `tests/support/pictures.py` reads the files.
  A family is a file: its title, its place in the gallery and its opening paragraph are at the top, and a new one needs no other edit.
  The registry of ADR 0033 holds no gallery picture.
- **The pages are generated**: the contact sheet, a page a family, and the nav's lines. A stale page fails a test.
- **The files are in `docs/pictures/`**, outside `docs/images/`, whose rules and budgets are unchanged. Taking the ten
  out frees 0.81 MB there; the total stays 7 MB.
- **The budgets.** 350,000 bytes a picture, 25,000 a thumbnail, 4,500,000 a family, 25,000,000 for `docs/pictures/`, which is about eighty pictures. A picture
  is up to 1,400 pixels wide, 1,280 unless its entry says otherwise. The densest of the ten, pen hachures over a
  wash, takes 0.19 bytes a pixel at quality 82, and most take 0.06 to 0.09; 0.22 fits the cap at 1.6 megapixels. Fifteen at an average of
  285 kB fill a family. Over the cap, lower the quality, then the width. More than the total is a new decision.
- **The pin is the picture's block means, taken before it is encoded.** The command that paints a picture also writes the
  mean of each 16-pixel block of the paint, at the width it is shown, as a PNG in `tests/golden/pictures/`: 3.5 to 17 kB. Elsewhere than on the
  machine that painted it, a fresh paint's means are compared with those, and no block may be more than 1.0 level away in any channel. On that machine the
  file's pixels and the means are compared exactly, as in ADR 0033. A fast test holds the committed file to its means within 10
  levels, so that a file of another picture is found without painting; an encoder alone moves a mean by up to 8.
- **The pictures are painted in a CI job of their own**, on Linux, when a change can move one. They carry the marks `golden` and
  `picture`; the two older golden jobs select `golden and not picture`. Where that job is not set up, `-m golden` selects them all. The arm64 differences are watched by the
  engine's goldens and the docs images, as before.
- **A family's scripts are held to more than an example's**: beside public names, no network module, no clock, no unseeded
  generator, no name that hides a module of Python's own, and the files it reads in its entry. A data file that no
  entry reads fails a test. The entry is the one place a file's source and licence are written.

## Measured

The ten showpieces at 1,280 pixels: the furthest block of a paint from the means kept of it, in levels of 255.

| The paint | Furthest block | Pictures |
| --- | --- | --- |
| Painted by numpy with its AVX code turned off, as another processor would | 0.50 to 0.55 | 4 |
| Every density given to `composite` 2% stronger | 1.93 to 2.25 | 6 |
| The picture shifted by one pixel | 11.4 to 14.9 | 10 |
| The same paint, as a WebP at quality 82 | 2.4 to 5.2 | 10 |
| The same paint, as a WebP at quality 60 | 3.6 to 7.8 | 10 |

Half a level of the first row is the rounding of the kept mean. The last two rows are why the pin is taken before encoding.

## What it costs

- **The clone.** The branch's whole history packs to 77 MB, 38 MB of it docs images and masters; a checkout is 65 MB. A full gallery adds
  up to 25 MB to each, once, and about 1 MB of block means. A lossy file does not pack, so each repaint of a picture adds its whole weight again for good: a picture
  is worked on outside the repository and committed when it is finished.
- **The package.** Nothing: neither the wheel nor the sdist holds `docs/` or `examples/`.
- **The site.** The same 25 MB, of the 1 GB GitHub Pages allows. A full family page loads about 4 MB, the contact sheet about 1 MB.
- **CI.** Another Linux job of about the Linux golden job's length, beside it, for the changes that can move a picture. A second shard
  is one more number in its list.
- **`uv run pytest`** with no selection paints the gallery too. `-m "not golden"` and `-m "golden and not picture"` do not.

## Alternatives rejected

- **A lossless master each, 240 pixels wide, as now.** 50 to 137 kB a picture, which came to more than the ten pictures did. Block means are a tenth
  of that and find the same changes.
- **No second file: comparing the two WebPs' block means.** This was the first plan. A change of 2% in every density moves a block by about 2 levels, and
  the encoder's own noise moves one by as much, so no bound lets a machine's rounding by and stops the change.
- **A hash of the full-size paint.** Exact on one machine and useless on any other.
- **Comparing the raw paint with the committed file.** The encoder's own error, 2 to 8 levels in a block, is then in every comparison.
- **Raising the 7 MB total.** Eighty pictures would hide what the figures cost, and the other way about.
- **Git LFS, or a second repository.** Another tool for everyone who clones, and pictures that a fork or a release does not carry.
- **A directory for each family of scripts.** Python looks for a script's imports beside it, so each would need its own copy of the painting kit, or
  each script a line that edits `sys.path`.
- **An entry module in Python, as the docs images have.** An entry here is mostly prose, and several people add to it at once.
- **Painting each picture twice at a small size**, as spec 026's test did. The pin proves the second paint; the small one proves only that the script
  runs, so once is enough.

## Consequences

- A family more does not raise the total. Six families at their caps would pass it, so the total is a limit of its own.
- CI no longer compares a showpiece's lossless master, so a change that moves single pixels and no block's mean passes there. It fails on
  the machine that pins.
- The pages and the nav's lines are never merged by hand: after a conflict they are written again.
- The gallery's address on the site is `/pictures/`. `/gallery/` stays what it was, the pictures that illustrate the other pages.
- The ten showpieces are at `examples/pictures/`. They had not been released, so no published link moves.
