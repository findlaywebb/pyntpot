"""The separate specks of a mask, measured: what a test of foxing or of fibres counts."""

import numpy as np


def speck_extents(mask: np.ndarray) -> list[int]:
    """The longer side of each 4-connected component's bounding box in `mask`."""
    seen = np.zeros_like(mask)
    extents = []
    for y, x in zip(*np.nonzero(mask), strict=True):
        if seen[y, x]:
            continue
        seen[y, x] = True
        stack, ys, xs = [(y, x)], [y], [x]
        while stack:
            cy, cx = stack.pop()
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                inside = 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1]
                if inside and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
                    ys.append(ny)
                    xs.append(nx)
        extents.append(int(max(max(ys) - min(ys), max(xs) - min(xs))) + 1)
    return extents
