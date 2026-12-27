"""The docs images of a chart made from a table, step by step, and their budget share.

Key types: `IMAGES_038`, the entries, which `support.docs_images.IMAGES` appends; `SHARES_038`,
their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES` includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the images may weigh together.
SHARES_038: dict[str, int] = {"038-charts": 200_000}

#: Each picture's end of name, the options it is painted with and its width. The finished one keeps its own.
_STEPS = (
    ("ruled", (("step", 1),), 640),
    ("curves", (("step", 2),), 640),
    ("coloured", (("step", 3),), 640),
    ("finished", (), 960),
    ("gouache", (("manner", "gouache"),), 640),
)

IMAGES_038: tuple[DocsImage, ...] = tuple(
    DocsImage(
        f"how-to/chart-from-a-table-{name}.webp",
        "how_to_chart_from_a_table",
        options,
        None,
        width,
        "page",
        "webp-lossy",
        "038-charts",
        quality=82,
    )
    for name, options, width in _STEPS
)
