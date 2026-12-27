# 0115 — The picture gallery: its scripts, its registry, its budgets and its pins

Status: accepted

Spec: `specs/032-picture-gallery/`. Amends 0033 (the docs images' registry, budgets and masters) for finished
pictures alone, 0034 (the site's nav) and 0026 (where an example may live).

## Context

ADR 0033 made a rule for the docs' figures: each is one entry in a Python module, has a share of a 7 MB total,
and keeps a lossless master beside it, because CI cannot compare a lossy file pixel by pixel. The ten finished
pictures of spec 026 were put through the same rule. Each cost six edits, and the ten cost 0.81 MB of images and 0.95 MB
of masters: a master weighs more than its picture. Sixty more are planned and there is no limit after that. 0.22 MB of
the total is left. Each takes 7 to 60 seconds to paint, so sixty would add about 25 minutes of processor time to a
golden suite whose macOS job is already the slowest check a pull request waits for.

A finished picture is also not a figure. A figure shows a point, small. A picture is looked at, and at the width a page
shows it (688 CSS pixels in this theme) a sharp screen needs about 1,376.

## Decision

- **A gallery picture is a script and an entry.** The script is in `examples/pictures/`. The entry is a
  `[[picture]]` in its family's file beside it, `examples/pictures/<family>.toml`: script, title, alt text, how it was painted, the
  source and licence of its data, and, where the defaults do not suit, its width and quality. `tests/support/pictures.py` reads the files.
  The registry of ADR 0033 holds no gallery picture.
- **The pages are generated**: the contact sheet, a page a family, and the nav's lines. A stale page fails a test.
- **The files are in `docs/pictures/`**, outside `docs/images/`, whose rules and budgets are unchanged. Taking the ten
  out frees 0.81 MB there; the total stays 7 MB.
- **The budgets.** 350,000 bytes a picture, 25,000 a thumbnail, 4,500,000 a family, 20,000,000 for `docs/pictures/`. A picture
  is up to 1,400 pixels wide, 1,280 unless its entry says otherwise. The densest of the ten, pen hachures over a
  wash, takes 0.19 bytes a pixel at quality 82, and most take 0.06 to 0.09; 0.22 fits the cap at 1.6 megapixels. Fifteen at an average of
  285 kB fill a family. Over the cap, lower the quality, then the width. More than the total is a new decision.
- **The pin needs no master.** On the machine that painted it a picture equals a fresh paint, encoded the same way, exactly, as in
  ADR 0033. Elsewhere the two files' means over 16-pixel blocks are compared: at most 5 levels in any block and 0.8 on
  average. A lossy encoder moves single pixels when the float noise under them flips a coefficient, but it
  keeps a block's mean.
- **The pictures are painted in a CI job of their own**, on Linux, when a change can move one. They carry the marks `golden` and
  `picture`; the two older golden jobs select `golden and not picture`. The arm64 differences are watched by the
  engine's goldens and the docs images, as before.
- **A family's scripts are held to more than an example's**: beside public names, no network module, no clock, no unseeded
  generator, and a data line for any script that reads `data/`.

## Measured

Five of the ten at 1,280 pixels, quality 82, against the same picture changed before it was encoded. Block figures
are 16-pixel means.

| Change | Largest block | Mean of the blocks | Pixels past 2 levels |
| --- | --- | --- | --- |
| Float noise, three times what ADR 0033 found | 2.1 to 3.0 | 0.37 to 0.47 | 18% to 31% |
| Every density 2% stronger | 5.8 to 7.5 | 1.8 to 4.2 | 41% to 87% |
| The picture shifted by one pixel | 7.5 to 12.5 | 0.9 to 1.3 | 34% to 63% |
| A patch about 35 pixels wide moved | 53 to 160 | 0.1 to 0.3 | 4% to 9% |

The last column is why ADR 0033's own bound (0.5% of pixels past 2 levels) cannot judge a lossy file.

## What it costs

- **The clone.** The branch's whole history packs to 77 MB, 38 MB of it docs images and masters; a checkout is 65 MB. A full gallery adds
  up to 20 MB to each, once. A lossy file does not pack, so each repaint of a picture adds its whole weight again for good: a picture
  is worked on outside the repository and committed when it is finished.
- **The package.** Nothing: neither the wheel nor the sdist holds `docs/` or `examples/`.
- **The site.** The same 20 MB, of the 1 GB GitHub Pages allows. A full family page loads about 4 MB, the contact sheet about 1 MB.
- **CI.** Another Linux job of about the Linux golden job's length, beside it, for the changes that can move a picture. A second shard
  is one more number in its list.
- **`uv run pytest`** with no selection paints the gallery too. `-m "not golden"` and `-m "golden and not picture"` do not.

## Alternatives rejected

- **A small lossless master each, as now.** 240 pixels wide they weigh 50 to 137 kB, a third to a half of the picture, and they
  prove less: what is under seven pixels wide is averaged away in them too.
- **A hash of the full-size paint.** Exact on one machine and useless on any other.
- **Comparing the raw paint with the committed file.** The encoder's own error is then in every comparison, and the mean
  block difference doubles, which leaves less room between noise and a real change.
- **Raising the 7 MB total.** Sixty pictures would hide what the figures cost, and the other way about.
- **Git LFS, or a second repository.** Another tool for everyone who clones, and pictures that a fork or a release does not carry.
- **A directory for each family of scripts.** Python looks for a script's imports beside it, so each would need its own copy of the painting kit, or
  each script a line that edits `sys.path`.
- **An entry module in Python, as the docs images have.** An entry here is mostly prose, and several people add to it at once.
- **Painting each picture twice at a small size**, as spec 026's test did. The pin proves the second paint; the small one proves only that the script
  runs, so once is enough.

## Consequences

- A sixth family needs a file and its name in `pictures.FAMILIES`. It does not raise the total.
- CI no longer compares a showpiece's lossless master, so a change that moves single pixels and no block's mean passes there. It fails on
  the machine that pins.
- The ten showpieces are at `examples/pictures/`. They had not been released, so no published link moves.
