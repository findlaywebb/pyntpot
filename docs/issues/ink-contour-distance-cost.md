# Wide casings are slow: contour_distance costs the square of its radius
GitHub issue: [#214](https://github.com/findlaywebb/pyntpot/issues/214)

Area: ink (performance). Label: `performance`, `area: ink`.

`contour_distance` (`src/pyntpot/ink/effect_distance.py`) is one direct search over a disc of
pixel offsets, so its cost grows with the square of the radius its caller passes.

What is done: where the pixels beside the contour (the seeds) are at most a tenth of the
array, the search runs from those pixels alone and no longer moves the whole array once per
offset. The result is the same to the bit (`tests/property/test_contour_distance_reference.py`
holds it to the plain search kept in `tests/support/contour_reference.py`). Measured on a
1800 x 1281 array, plain search against the present one:

| Mask | Seeds | Radius 3 | Radius 8 | Radius 16 | Radius 33 |
| --- | --- | --- | --- | --- | --- |
| One line across the plate | 0.3 % | 0.28 s, 0.13 s | 0.85 s, 0.16 s | 1.85 s, 0.09 s | 8.85 s, 0.17 s |
| Twelve lines | 2.4 % | 0.24 s, 0.15 s | 0.62 s, 0.19 s | 1.89 s, 0.43 s | 7.94 s, 1.89 s |
| Sixty lines | 11 % | 0.23 s, 0.24 s | 0.49 s, 0.50 s | 1.51 s, 1.52 s | 7.16 s, 7.39 s |

What is left: the cost is still the square of the radius, times the seeds on a plate of lines
and times every pixel on a mask with more than a tenth of its pixels beside a contour (a
dense network, a texture), which is as slow as before. No figure or theme asks for a radius
past 12 (a casing or reserve of 11 px), so nothing is slow today; a 30 px casing over a dense
network on a full-size plate is.

A form that grows with the radius and not its square would have to keep every bit, or change
the distance and with it the pinned plates. The distance is the least of `offset + step` over
the seeds, an additively weighted nearest seed, so the separable lower-envelope transform of
an exact Euclidean distance does not apply as it stands, and a chamfer or separable bound
does not keep the 0.4 px accuracy the property in `tests/property/test_contour_distance.py`
claims for wide rings. Two routes not yet tried: an exact nearest-seed transform to bound
each pixel's candidates to the seeds within two pixels of its nearest, and a per-row lower
envelope (two seeds' curves along a row cross at most once).
