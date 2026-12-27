"""The docs images of the drawings painted by a recipe, and their budget share.

Key types: `IMAGES_030`, the entries in page order, which `support.docs_images.IMAGES` appends;
`SHARES_030`, their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES`
includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the images may weigh together.
SHARES_030: dict[str, int] = {"030-svg-control-and-perturbation": 350_000}

IMAGES_030: tuple[DocsImage, ...] = tuple(
    DocsImage(
        image=f"how-to/drawing-recipe-{figure}.webp",
        stem="how_to_drawing_recipe",
        options=(("figure", figure),),
        fixture=None,
        # Its own width: a pen line of 0.8 pixels does not survive a smaller one.
        width=width,
        kind="page",
        encoding="webp-lossy",
        slice="030-svg-control-and-perturbation",
    )
    for figure, width in (("tortoiseshell", 960), ("dog-rose", 768))
)
