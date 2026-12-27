# Data for the naturalists' plates and journal pages

Every file is derived from a public source by a `make_*.py` script beside it, and nothing in
them is invented. The scripts fetch nothing: download the sources into one folder, then run
`uv run python examples/pictures/data/nature/make_NAME.py FOLDER`.

## Werner's Nomenclature of Colours

Source: Patrick Syme, *Werner's Nomenclature of Colours*, second edition, Edinburgh, 1821
(public domain), as scanned at
[archive.org/details/wernersnomencla00wern](https://archive.org/details/wernersnomencla00wern).
The thirteen table plates are
`https://archive.org/download/wernersnomencla00wern/page/nPAGE_w1600.jpg` for PAGE 39, 43,
47, 55, 59, 63, 65, 78, 84, 89, 92, 94 and 99, saved as `nPAGE.jpg`. `make_werner.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `werner-transcription.txt` | `no`, `name`, `animal`, `vegetable`, `mineral` for the 110 colours, separated by `\|`, read off the plates with their spelling (Cinnaber, Vermillion, Flour Spar) and with line breaks closed up. An empty example is one the plate leaves blank. | The numbers run 1 to 110 with none missing, group by group as the book's own list of component parts does. |
| `werner.json` | The same, each with `rgb`, the middle colour of its painted swatch in the scan, and `paper`, the bare paper low on the same plate. | A sheet of all 110 sampled colours was looked at: each sits in its family. |

`rgb` is the colour of a two-hundred-year-old swatch as this scanner saw it, on browned paper;
it is not what Syme's painter laid down. Dividing by `paper` takes out part of the browning.
