"""The registry of every image the README and `docs/` show, and the contract its scripts keep.

Key types: `IMAGES`, the registry, in slice order: every `DocsImage` of the entry modules
(`support.docs_images_p7`, `support.docs_images_p7v`, `support.docs_images_009a`,
`support.docs_images_release`, `support.docs_images_020`, the four `support.docs_images_021*`,
`support.docs_images_028`, `support.docs_images_029`, `support.docs_images_030` and
`support.docs_images_031`), put together here.
`support.docs_image` describes one entry and `support.docs_budgets` holds the byte budgets the files keep to.

The script contract. An image script lives in `examples/`, imports only public names
(plus the third-party packages `tests/architecture/test_examples.py` allows), and has
`main(out_dir: Path, **options) -> Path`, writing exactly one image per call and
returning its path. A script that paints several figures takes a keyword that selects
one (`figure=`), and the registry holds one entry per figure. The registry and the pin
read the returned path only; a script may write other files beside it, which are ignored. A script that reads a
fixture takes the keywords `track` (the GPX `Path`, which the script reads itself),
`cache_dir`, `features` and `elevation`, and may take `theme: str | Path | None`, a theme
name or a `.yaml` file read from the working directory with `Style.from_theme`, `Style()`
when absent.
`make_docs_images.py` and the pin test copy `tests/fixtures/<fixture>/` to a temporary
cache directory and pass `track=<copy> / "track.gpx"`, that `cache_dir`, and
`OverpassFeatures` and `OpenTopoData` with a budget of 0 at `http://127.0.0.1:9`, exactly
as `tests/examples/test_route_map_example.py` does; `theme` comes from the entry's
`options`, where a `.yaml` path is relative to the repo root and is joined to it by
`make_docs_images.script_options`. A non-golden test of a script passes a small `size=` option.

Sizes are decimal: a kilobyte is 1000 bytes. Encodings: lossless WebP for pen, nib and
lettering figures; lossy WebP for washes, swatch sheets, mixed figures and maps; JPEG for
the social preview only. Over its kind's budget, an entry goes lossy if it is a wash,
else to a smaller width.

Adding entries. A slice appends one block of entries to an entry module under a comment
naming the slice; a landing conflict is resolved by keeping both blocks. The slice's share
must be in `support.docs_budgets.SLICE_SHARE_BYTES`.

Pins across platforms. Each entry also has a lossless reference master, a PNG at
`tests/golden/docs/<image path with .png>`, `MASTER_WIDTH` pixels wide at most (the
entry's width if narrower). Lossy re-encoding amplifies sub-LSB float noise, so on CI the
master, not the lossy file, is compared (ADR 0033).

The gallery's finished pictures are not here: they have a registry and budgets of their own (`support.pictures`, ADR 0115).
It holds no entry and no budget of its own, and does not paint, encode or read any image: `tests/golden/make_docs_images.py` paints
and encodes, `tests/golden/test_docs_images.py` pins, and
`tests/docs/test_docs_images.py` checks the registry against the files and the
Markdown that shows them.
"""

from support.docs_image import DocsImage
from support.docs_images_009a import IMAGES_009A
from support.docs_images_020 import IMAGES_020
from support.docs_images_021a import IMAGES_021A
from support.docs_images_021b import IMAGES_021B
from support.docs_images_021c import IMAGES_021C
from support.docs_images_021d import IMAGES_021D
from support.docs_images_027 import IMAGES_027
from support.docs_images_028 import IMAGES_028
from support.docs_images_029 import IMAGES_029
from support.docs_images_030 import IMAGES_030
from support.docs_images_031 import IMAGES_031
from support.docs_images_038 import IMAGES_038
from support.docs_images_041 import IMAGES_041
from support.docs_images_p7 import IMAGES_P7
from support.docs_images_p7v import IMAGES_P7V
from support.docs_images_release import IMAGES_RELEASE

#: Every docs image, in slice order.
IMAGES: tuple[DocsImage, ...] = (
    *IMAGES_P7,
    *IMAGES_P7V,
    *IMAGES_009A,
    *IMAGES_RELEASE,
    *IMAGES_020,
    *IMAGES_021A,
    *IMAGES_021B,
    *IMAGES_021C,
    *IMAGES_021D,
    *IMAGES_027,
    *IMAGES_029,
    *IMAGES_030,
    *IMAGES_031,
    *IMAGES_028,
    *IMAGES_038,
    *IMAGES_041,
)
