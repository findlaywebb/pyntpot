# 0104 — One shared paint of the default map

Status: accepted

Issue: #90. Spec: `specs/019-tests-off-lynmouth/`. Follows ADR 0103, which moves the test place.

## Context

Six golden modules each painted the test place in the default style, in a module-scoped fixture,
because the house rule on fixtures allows nothing wider than a module. The command line tests painted
the same map twice more and the route map example once. A golden run spent the same paint nine
times to answer questions about one set of plates.

A paint shared by several modules has a danger a module's own does not: a test that writes to it
changes what every later test reads, and with the tests in random order the failure lands far
from its cause.

## Decision

- **One session-scoped fixture, `default_paint`** (`tests/conftest.py`), holds the test place fetched
  and painted in the default style: its basemap, plates, style and track. It is not lettered, because
  lettering writes a nib plate and depends on the test. It is the one exception to the rule on
  fixture scope, for this paint only.
- **A test is given a copy.** `DefaultPaint` (`tests/support/default_paint.py`) hands out the plates
  or the whole cache only as copies in a directory of the caller's. A module may letter or
  repaint there as it did before.
- **A write fails the run.** The painted files are made read-only while they are shared. A test run
  as root can write to them all the same, and a basemap holds mappings that could be changed in
  place, so at the end of the session every file's hash and the values' own text are compared with
  what was painted, and a difference is an error that names the file.
- **The exception cannot spread unseen.** An architecture test lists the fixtures wider than a
  module, by name; another one needs an ADR.
- **One xdist group, given by the fixture.** The collection hook puts every test that reads
  `default_paint` in one group, so one worker paints it and no module has to remember a marker. The
  golden shards take the same group as one unit.
- **Tests that prove painting still paint.** The command line's golden test paints for itself; the
  one that proved that a full cache makes no request ran the same command, so the two are one test
  now. The route map example starts from the shared plates, because the docs image test of
  `tutorials/route-map.webp` runs the same script on the same fixture with nothing painted yet.
  `make_golden.py` paints for itself.

## Measured

Wall times on one Linux machine whose 4 cores were shared with other work, each run in a fixed
order. A cell with several times is several runs, not all taken turn about, so small differences
mean nothing.

| Run | Before #82 | After #82 | After this |
| --- | --- | --- | --- |
| The nine modules #82 touched, one at a time | 3 min 36 s, 4 min 20 s, 3 min 59 s | 3 min 25 s, 3 min 32 s | 2 min 11 s |
| Whole golden suite, one at a time | 17 min 52 s | 17 min 11 s | 17 min 28 s |
| Whole golden suite, `-n 4 --dist loadgroup` | 5 min 27 s | 6 min 12 s, 6 min 11 s, 7 min 1 s | 5 min 21 s, 4 min 18 s |

The whole suite one at a time shows no gain, because the machine slowed between the two runs: the
tests that this change does not touch took 835 s in one and 930 s in the other. The tests that it
does touch fell from 193 s to 115 s, so the saving is about 80 s of 17 minutes. In parallel that is
20 s of work for each of four workers, and the rest of the difference in the last row is noise.
One later pair in random order went the other way, 6 min 13 s before this change and 6 min 44 s after,
while other work held the cores: the tests that this change does not touch ran up to twice as slowly in
the second, which still used less processor time, 16 min 18 s against 21 min 33 s.

The shared group is 76 s of work in one piece. The longest single test, the Skye card, is 71 s,
and a quarter of the suite is 260 s, so the group does not set how long a run with four workers takes.

## Alternatives rejected

- **Merging the modules that read the same plates.** They test different things, and together they are
  well over the 400 line budget.
- **A paint shared between workers through a lock.** It would let the group be split, but the group
  is not what the run waits for, and a lock is one more thing to go wrong.
- **Read-only files alone.** Containers run tests as root, which ignores them.
- **Checking after every test**, which would name the test that wrote. It needs an `autouse` fixture,
  which the house rules do not allow. Rerunning one module at a time finds the writer.

## Consequences

- A golden run of one of these modules alone still paints once, as before.
- `CLAUDE.md` states the fixture rule with one exception, the module-scoped one. This is a second;
  its wording is the maintainer's to change.
