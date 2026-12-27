"""The docs images spec 026 adds: the ten showpieces, and their budget share.

Key types: `IMAGES_026`, the entries, which `support.docs_images.IMAGES` appends; `SHARES_026`,
their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES` includes.

Each is painted at its script's own size and brought down, because the engine's edges and grain
are in pixels: one painted at the width it is shown would be another picture.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the showpieces may weigh together.
SHARES_026: dict[str, int] = {"026": 1_000_000}


def _showpiece(name: str, width: int, quality: int) -> DocsImage:
    """Return one showpiece at the width and quality it is shown at."""
    return DocsImage(
        f"showpieces/{name}.webp",
        name.replace("-", "_"),
        (),
        None,
        width,
        "page",
        "webp-lossy",
        "026",
        quality,
    )


IMAGES_026: tuple[DocsImage, ...] = (
    _showpiece("koi", 800, 82),
    _showpiece("agate", 800, 84),
    _showpiece("murmuration", 960, 84),
    _showpiece("dahlia", 800, 84),
    _showpiece("alphabet", 800, 84),
    _showpiece("skye-poster", 760, 84),
    _showpiece("star-chart", 960, 82),
    _showpiece("prelude", 960, 84),
    _showpiece("dark-hours", 960, 84),
    _showpiece("hachures", 960, 74),
)
