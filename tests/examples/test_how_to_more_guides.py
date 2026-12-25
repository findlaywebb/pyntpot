"""Every how-to guide for the ten map and painting tasks quotes its script's own text.

The ten scripts are `examples/how_to_*.py` for relief, a font, places and roads, vector layers, a
wider fetch, seeds, a title on a picture, many tracks, a wash colour and the plates on disk. Each
guide's Python blocks are marked as from its script and are lines of it.
"""

import pytest

from support import REPO_ROOT
from support.site_pages import fenced_blocks

#: Each script's stem with the guide that teaches it.
GUIDES: dict[str, str] = {
    "how_to_relief": "add-or-remove-relief.md",
    "how_to_own_font": "use-another-font.md",
    "how_to_places_and_roads": "letter-places-and-roads.md",
    "how_to_vector_layers": "draw-your-own-map-from-vector-layers.md",
    "how_to_wider_area": "fetch-a-wider-area.md",
    "how_to_seeds": "get-another-variation.md",
    "how_to_title_on_picture": "letter-a-title-on-your-picture.md",
    "how_to_many_tracks": "map-many-tracks-with-one-cache.md",
    "how_to_wash_colour": "change-a-wash-colour.md",
    "how_to_plates_elsewhere": "use-the-plates-in-another-tool.md",
}


@pytest.mark.parametrize("stem", list(GUIDES), ids=list(GUIDES))
def test_the_guide_quotes_its_script(stem: str) -> None:
    """Every Python block of the guide is marked as from its script and is the script's own text."""
    page = REPO_ROOT / "docs" / "how-to" / GUIDES[stem]
    source = (REPO_ROOT / "examples" / f"{stem}.py").read_text()
    blocks = [block for block in fenced_blocks(page.read_text()) if block.lang == "python"]
    assert blocks, f"{page.name} quotes nothing"
    for block in blocks:
        assert block.marker == f"<!-- from examples/{stem}.py -->", f"{page.name}:{block.line}"
        assert block.code in source, f"{page.name}:{block.line} is not the script's text"
