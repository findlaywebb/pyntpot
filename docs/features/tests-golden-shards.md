# The macOS golden job could finish sooner

GitHub issue: [#91](https://github.com/findlaywebb/pyntpot/issues/91)

**What exists today.** The golden job runs on `ubuntu-latest` with four workers and on
`macos-15` with two, because a worker can peak at 2.5 GB and that runner has 7 GB. In December
2026 the median Linux job took 6 min 55 s and the median macOS job 13 min 34 s, so macOS sets
how long a pull request waits. The macOS job runs only when the diff can move arm64 pixels.

**What was tried.** The golden selection split across two macOS runners, on 25 December 2026.
A half took about 7 minutes, but GitHub dropped a half for want of a runner on two of the five
pull requests, one of them twice, so the job went back to one runner.
[The performance runbook](../runbooks/performance.md#the-macos-shards) has the timings. The code
that splits the tests stays, and the shard list in `.github/workflows/golden.yml` turns it on.

**What is left.** Try the split again when macOS runners are easier to get. The one job is
shorter since the default map is painted once for the whole run (ADR 0104), by how much on
macOS has not been measured.

**Why it is not a defect.** The job is correct and green; it is slow.
