"""The docs images of washes worked while they are wet, and their budget share.

Key types: `IMAGES_027`, the entries, which `support.docs_images.IMAGES` appends; `SHARES_027`,
their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES` includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the images may weigh together.
SHARES_027: dict[str, int] = {"027-wet-simulation": 90_000}

IMAGES_027: tuple[DocsImage, ...] = tuple(
    DocsImage(
        f"how-to/wet-wash-{figure}.webp",
        "how_to_wet_wash",
        (("figure", figure),),
        None,
        720,
        "page",
        "webp-lossy",
        "027-wet-simulation",
    )
    for figure in ("handled", "ink")
)
