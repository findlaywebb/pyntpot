"""The docs images of the slices P7.4 to P7.13: the gallery, the pages' figures and the README's.

Key types: `IMAGES_P7`, the entries in slice order, which `support.docs_images.IMAGES`
starts with; `place_card`, the builder of one place card entry, which the later slices'
module uses too. Each slice's block sits under a comment naming it.

It holds no image path rule and no budget of its own: `support.docs_image` describes an
entry, and `support.docs_budgets` holds every budget, these slices' shares included.
"""

from support.docs_image import DocsImage, Encoding


def _gallery(
    name: str, stem: str, width: int, encoding: Encoding, fixture: str | None = None
) -> DocsImage:
    """Return one gallery thumbnail entry."""
    return DocsImage(
        f"gallery/{name}.webp", stem, (), fixture, width, "thumbnail", encoding, "P7.4"
    )


def _stages(
    stem: str, prefix: str, figures: tuple[str, ...], width: int, encoding: Encoding, slice_: str
) -> tuple[DocsImage, ...]:
    """Return one page entry per figure of a script that paints its figures a stage at a time, `width` pixels wide."""
    return tuple(
        DocsImage(
            f"explanation/{prefix}-{figure}.webp",
            stem,
            (("figure", figure), ("size", width)),
            None,
            width,
            "page",
            encoding,
            slice_,
        )
        for figure in figures
    )


IMAGES_P7: tuple[DocsImage, ...] = (
    # P7.4: the gallery, one thumbnail per tutorial rung.
    _gallery("paper", "paper", 360, "webp-lossy"),
    _gallery("wash", "wash", 360, "webp-lossy"),
    _gallery("brush-stroke", "brush_stroke", 360, "webp-lossy"),
    _gallery("pigments", "pigments", 480, "webp-lossy"),
    _gallery("nib-line", "nib_line", 320, "webp-lossless"),
    _gallery("lettering", "lettering", 360, "webp-lossless"),
    _gallery("composition", "composition", 480, "webp-lossy"),
    DocsImage(
        "gallery/route-map.webp",
        "place_card",
        (("size", 720), ("place", "ambleside"), ("theme", "examples/themes/ambleside.yaml")),
        "ambleside",
        720,
        "page",
        "webp-lossy",
        "P7.4",
    ),
    # P7.6a: curves and symmetry.
    DocsImage(
        "curves/rose.webp",
        "curves",
        (("figure", "rose"),),
        None,
        640,
        "page",
        "webp-lossy",
        "P7.6a",
    ),
    DocsImage(
        "curves/lissajous.webp",
        "curves",
        (("figure", "lissajous"),),
        None,
        640,
        "page",
        "webp-lossy",
        "P7.6a",
    ),
    DocsImage(
        "curves/spirograph.webp",
        "curves",
        (("figure", "spirograph"),),
        None,
        640,
        "page",
        "webp-lossy",
        "P7.6a",
    ),
    DocsImage(
        "curves/kaleidoscope.webp", "kaleidoscope", (), None, 640, "page", "webp-lossy", "P7.6a"
    ),
)


def _rung(
    name: str, stem: str, width: int, encoding: Encoding, fixture: str | None = None
) -> DocsImage:
    """Return one tutorial page image entry, painted by a rung's script."""
    return DocsImage(f"tutorials/{name}.webp", stem, (), fixture, width, "page", encoding, "P7.5")


IMAGES_P7 += (
    # P7.5: the tutorials' page images, one per rung, each at its own width.
    _rung("paper", "paper", 360, "webp-lossy"),
    _rung("wash", "wash", 360, "webp-lossy"),
    _rung("brush-stroke", "brush_stroke", 360, "webp-lossy"),
    _rung("pigments", "pigments", 720, "webp-lossy"),
    _rung("nib-line", "nib_line", 360, "webp-lossless"),
    _rung("lettering", "lettering", 360, "webp-lossless"),
    _rung("composition", "composition", 480, "webp-lossy"),
    _rung("route-map", "route_map", 900, "webp-lossy", "ambleside"),
    # P7.6b: painting with Python, the fern.
    DocsImage(
        "painting-with-python/fern.webp", "fern", (), None, 600, "page", "webp-lossy", "P7.6b"
    ),
    # P7.6c: Painting with Python, pictures.
    DocsImage(
        "painting-with-python/derwentwater.webp",
        "derwentwater",
        (),
        None,
        720,
        "page",
        "webp-lossy",
        "P7.6c",
    ),
    DocsImage(
        "painting-with-python/svg-drawing.webp",
        "svg_drawing",
        (),
        None,
        720,
        "page",
        "webp-lossy",
        "P7.6c",
    ),
    # P7.9: the reference's brush sheet (its pigment card is retired in 009a; the share stays).
    DocsImage(
        "reference/brush-sheet.webp",
        "brush_sheet",
        (("figure", "grid"),),
        None,
        960,
        "page",
        "webp-lossy",
        "P7.9",
    ),
    # P7.8: the how-to guides' result images.
    DocsImage(
        "how-to/route-ink.webp",
        "how_to_route_ink",
        (("figure", "pair"),),
        "ambleside",
        720,
        "page",
        "webp-lossy",
        "P7.8",
    ),
    DocsImage(
        "how-to/own-shapes.webp",
        "how_to_own_shapes",
        (),
        None,
        480,
        "page",
        "webp-lossy",
        "P7.8",
    ),
    # P7.7: the Ambleside card in each example theme.
    *(
        DocsImage(
            f"map-styles/{name}.webp",
            "map_styles",
            (("figure", name),),
            "ambleside",
            720,
            "page",
            "webp-lossy",
            "P7.7",
        )
        for name in ("pen-and-ink", "sepia", "bold", "winter")
    ),
    # P7.10: the explanation essays' figures, a wash and a name each built a stage at a time.
    *_stages(
        "wash_stages",
        "wash",
        ("mask", "body", "rim", "grain", "overlap"),
        480,
        "webp-lossy",
        "P7.10",
    ),
    DocsImage(
        "explanation/wash-glaze.webp",
        "wash_stages",
        (("figure", "glaze"), ("size", 800)),
        None,
        800,
        "page",
        "webp-lossy",
        "P7.10",
    ),
    *_stages(
        "nib_stages",
        "nib",
        ("centreline", "ground", "backing", "set-down", "runs-dry"),
        360,
        "webp-lossless",
        "P7.10",
    ),
)


#: The five focus places the README's gallery shows: fixture, theme, then the fetch margin the
#: fixture was recorded with in metres (`None` for the library's default).
_PLACES: tuple[tuple[str, str | None, float | None], ...] = (
    ("skye", "examples/themes/skye.yaml", 18000.0),
    ("yr-wyddfa", "examples/themes/yr-wyddfa.yaml", 3000.0),
    ("oxford", "examples/themes/oxford.yaml", None),
    ("y-fenni", "examples/themes/y-fenni.yaml", None),
)


def place_card(fixture: str, theme: str | None, margin: float | None, slice_: str) -> DocsImage:
    """Return one place card entry: the card at 720 px, in its theme, with its curated landmarks."""
    return DocsImage(
        f"places/{fixture}.webp",
        "place_card",
        (
            ("size", 720),
            ("place", fixture),
            *((("theme", theme),) if theme is not None else ()),
            *((("margin_m", margin), ("landcover_margin_m", margin)) if margin is not None else ()),
        ),
        fixture,
        720,
        "page",
        "webp-lossy",
        slice_,
    )


IMAGES_P7 += (
    # P7.13: the README's wordmark and hero, the place cards, and the social preview.
    DocsImage("word.webp", "word", (), None, 480, "page", "webp-lossless", "P7.13"),
    DocsImage(
        "hero.webp",
        "place_card",
        (("size", 1200), ("place", "ambleside"), ("theme", "examples/themes/ambleside-hero.yaml")),
        "ambleside",
        1200,
        "hero",
        "webp-lossy",
        "P7.13",
    ),
    *(place_card(fixture, theme, margin, "P7.13") for fixture, theme, margin in _PLACES),
    DocsImage(
        "social-preview.jpg",
        "social_preview",
        (("place", "ambleside"), ("theme", "examples/themes/ambleside-hero.yaml")),
        "ambleside",
        1280,
        "preview",
        "jpeg",
        "P7.13",
    ),
)
