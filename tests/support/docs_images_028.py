"""The docs images 028 adds to the guides: a plate, a page and a poster in period letters, and their budget share.

Key types: `IMAGES_028`, the entries in page order, which `support.docs_images.IMAGES` appends;
`SHARES_028`, their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES`
includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the slice's images may weigh together.
SHARES_028: dict[str, int] = {"028": 160_000}

IMAGES_028: tuple[DocsImage, ...] = tuple(
    DocsImage(
        image=f"how-to/period-{figure}.webp",
        stem="period_lettering",
        options=(("figure", figure),),
        fixture=None,
        width=720,
        kind="page",
        encoding="webp-lossy",
        slice="028",
    )
    for figure in ("plate", "notebook", "poster")
)
