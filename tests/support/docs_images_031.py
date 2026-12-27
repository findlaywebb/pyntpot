"""The docs images of the body colours, the toned papers and pastel, and their budget share.

Key types: `IMAGES_031`, the entries, which `support.docs_images.IMAGES` appends; `SHARES_031`,
their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES` includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the images may weigh together.
SHARES_031: dict[str, int] = {"031-ink-gaps": 500_000}

IMAGES_031: tuple[DocsImage, ...] = (
    DocsImage(
        "reference/pigment-gallery-body.webp",
        "pigment_gallery",
        (("figure", "body"),),
        None,
        720,
        "page",
        "webp-lossy",
        "031-ink-gaps",
    ),
    *(
        DocsImage(
            f"how-to/dark-paper-{figure}.webp",
            "how_to_dark_paper",
            (("figure", figure),),
            None,
            720,
            "page",
            "webp-lossy",
            "031-ink-gaps",
        )
        for figure in ("papers", "moon")
    ),
)
