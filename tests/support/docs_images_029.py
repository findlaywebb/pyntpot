"""The docs image of the chart drawn by hand, and its budget share.

Key types: `IMAGES_029`, the entry, which `support.docs_images.IMAGES` appends; `SHARES_029`,
its share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES` includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the images may weigh together.
SHARES_029: dict[str, int] = {"029-draughtsmans-lines": 250_000}

IMAGES_029: tuple[DocsImage, ...] = (
    DocsImage(
        "how-to/hand-drawn-chart.webp",
        "how_to_hand_drawn_chart",
        (),
        None,
        # Its own width: a line of 0.7 pixels does not survive a smaller one.
        960,
        "page",
        "webp-lossy",
        "029-draughtsmans-lines",
    ),
)
