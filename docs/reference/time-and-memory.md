# Time and memory

How long `pyntpot map` took and how much memory it used, for six tracks and a range of card sizes. These are measurements from one machine on one day, not promises: use them to judge the order of size, and measure your own machine before you rely on a figure.

## How the figures were taken

| | |
| --- | --- |
| Machine | A virtual machine with 4 cores of an Intel Xeon at 2.30 GHz (x86-64, AVX-512) and 15 GB of memory, Linux 6.18. A small cloud server, slower a core than a recent laptop. |
| Load | The machine was shared with other work throughout, with a load average of 6 to 14 on its 4 cores. |
| Versions | pyntpot 0.2.0 at commit `8fc409a`, Python 3.13.18, numpy 2.5.4, Pillow 13.0.0. |
| Date | 2026-12-07. |
| Command | `pyntpot map track.gpx -o out.png --cache cache/ --contact ...`, one new process a run. |
| Data | A copy of a fixture directory under [`tests/fixtures`](https://github.com/findlaywebb/pyntpot/tree/main/tests/fixtures), which holds a track and the three payloads cached for it. No run sent a request. |
| Wall time | Seconds from starting the process to its exit, interpreter start and imports included. |
| CPU time | The process's user and system seconds, from the parent's `getrusage`. |
| Peak memory | The process's peak resident set size (`ru_maxrss`), in MB of 1024 by 1024 bytes. |

Every row is three runs. The wall and CPU times are those of the run with the shortest wall time, and the peak memory is the largest of the three. Because the machine was busy, wall time ran to nearly twice the CPU time in the worst run. A map is painted on one core, so on an idle machine the wall time is close to the CPU time, and the CPU column is the steadier guide. Between the runs of one row the CPU time varied by about 3 seconds at the default size and by 6 at the largest, and the peak memory by up to 16 MB.

## By track, at the default size

The default style, payloads cached, nothing painted yet. Each card is 1800 pixels wide.

| Track | Length | Extent | Card (pixels) | Wall (s) | CPU (s) | Peak (MB) |
| --- | --- | --- | --- | --- | --- | --- |
| Y Fenni | 2.2 km, 120 points | 0.3 by 0.5 km | 1800 by 1607 | 18.1 | 17.3 | 1052 |
| Oxford | 4.0 km, 209 points | 0.9 by 1.1 km | 1800 by 1607 | 18.9 | 18.2 | 1094 |
| Lynmouth | 8.0 km, 400 points | 3.1 by 2.0 km | 1800 by 1457 | 21.1 | 17.6 | 925 |
| Ambleside | 9.0 km, 460 points | 3.4 by 1.6 km | 1800 by 1281 | 16.9 | 15.9 | 894 |
| Yr Wyddfa | 11.1 km, 566 points | 6.7 by 4.5 km | 1800 by 1425 | 25.8 | 17.0 | 1004 |
| Skye | 283.3 km, 2853 points | 62.6 by 69.1 km | 1800 by 1607 | 55.2 | 46.7 | 1130 |

Yr Wyddfa ran with `--margin-m 3000` and Skye with `--margin-m 18000`, the margins their fixtures were recorded with.

The Lynmouth rows and tables were measured on a track that was the test place then. Its fixture has since left the repository, so they cannot be run again from it; the Ambleside track, the test place now, takes about the same time.

The card is the same width whatever the track, so the time and memory follow the card's pixels far more than the track's length. The Skye track is over 100 times the length of the Y Fenni one and took under three times the CPU time. The extra went on building the basemap from a much larger payload, not on painting.

## By card size

The Lynmouth track, payloads cached, nothing painted yet. `card.display_px` is the card's display width and `card.supersample` the multiple of it that is painted, so the painted width is their product. The defaults are 900 and 2.

| `display_px` | `supersample` | Card (pixels) | Wall (s) | CPU (s) | Peak (MB) |
| --- | --- | --- | --- | --- | --- |
| 450 | 2 | 900 by 728 | 6.2 | 6.1 | 323 |
| 900 | 1 | 900 by 728 | 6.2 | 6.2 | 332 |
| 900 | 2 | 1800 by 1457 | 21.1 | 17.6 | 925 |
| 900 | 3 | 2700 by 2185 | 41.4 | 39.5 | 1944 |
| 1350 | 2 | 2700 wide | 46.2 | 39.7 | 1944 |
| 1800 | 2 | 3600 wide | 74.4 | 74.0 | 3370 |

Time and memory rise a little slower than the number of painted pixels: four times the pixels of the default took 4.2 times the CPU time and 3.6 times the memory. Two settings with the same painted width cost the same.

## Cold and warm

The Lynmouth track at the default size.

| State of the cache | What runs | Wall (s) | CPU (s) | Peak (MB) |
| --- | --- | --- | --- | --- |
| Payloads cached, plates not | Everything but the requests | 21.1 | 17.6 | 925 |
| Payloads and plates cached | Nothing is painted again | 2.5 | 2.6 | 155 |
| Payloads and plates cached, `route_ink.colour` changed | The same, with the route in the new ink | 2.5 | 2.5 | 155 |

A run with no payloads cached was not measured, because these measurements never use the network. It adds the providers' time to the first row: two Overpass queries and 64 OpenTopoData calls, with a pause of 1.1 seconds after each call that the public server asks for, so at least 70 seconds of pauses.

## Where the time goes

One default Lynmouth map, each stage timed inside one process, three runs.

| Stage | Seconds |
| --- | --- |
| Importing pyntpot | 0.3 to 0.5 |
| `fetch`, payloads cached | 0.2 |
| `paint` | 11.3 to 12.4 |
| `letter` | 3.2 to 4.1 |
| `compose` | 0.7 to 0.8 |
| Saving the PNG | 0.8 to 0.9 |

For the Skye track `fetch` took 24.7 seconds in one run, `paint` took 14.9, and the other stages took about what they did for Lynmouth.

## Style fields

The Lynmouth track at the default card size, one field changed from the default style.

| Change | Wall (s) | CPU (s) | Peak (MB) |
| --- | --- | --- | --- |
| None | 21.1 | 17.6 | 925 |
| `wash.fluid_pass: false` | 17.9 | 17.6 | 925 |
| `wash.wet_bleed: false` | 17.7 | 17.3 | 945 |
| `cover.land_cover: false` | 15.9 | 13.9 | 796 |
| `basemap.hillshade_mode: bands` | 20.3 | 19.2 | 923 |

Only `card.display_px`, `card.supersample` and `cover.land_cover` moved the figures by more than the spread between runs. Turning land cover off saved about 4 seconds and 130 MB. The other three changes fall inside the 3 seconds by which runs of the default differed.

## Not measured

- Any run that reaches the network.
- Other machines, operating systems or Python versions.
- `compose` with annotations, and scripts that paint with `pyntpot.ink` or `pyntpot.letters` alone.
- Disk use. [Cache layout](cache-layout.md) lists the files a run writes.
