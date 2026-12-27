# Data for the naturalists' plates and journal pages

Every file but the drawings is derived from a public source by a `make_*.py` script beside it, and
nothing in them is invented. The scripts fetch nothing: download the sources into one folder, then run
`uv run python examples/pictures/data/nature/make_NAME.py FOLDER`. The drawings are our own, and the
scripts that draw them take no folder.

## Drawings

SVG files, each written by a script beside it, with a class on every kind of part so that a
recipe can paint it. They are under the package's own licence. Each is of the kind and of no one specimen: it was drawn from
what is generally known of the species, and not measured or traced.

| File | What it holds | Written by |
| --- | --- | --- |
| `butterflies.svg` | The right wings of nine British butterflies, a group with an id for each: ground, markings, veins and fringe. A forewing is 100 units long. | `make_butterflies.py` |
| `dog-rose.svg` | *Rosa canina* in tenths of a millimetre, in seven groups: the shoot, the fruit, a flower cut down the middle, a petal, the sepals, a cut hip and a seed. The last two are enlarged. | `make_rose.py` |
| `notebook.svg` | Three studies of the wild daffodil and four of the swift, a group with an id for each. | `make_notebook.py`, which takes its pencil from `make_rose.py` |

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

## Sizes of British birds' eggs

Source: Howard Saunders, *An Illustrated Manual of British Birds* (public domain), the text
of two scans: the 1899 edition,
[`cu31924000047815_djvu.txt`](https://archive.org/download/cu31924000047815/cu31924000047815_djvu.txt)
saved as `saunders.txt`, and the 1889,
[`illustratedmanua01saun_djvu.txt`](https://archive.org/download/illustratedmanua01saun/illustratedmanua01saun_djvu.txt)
saved as `s1889.txt`. `make_eggs.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `eggs.json` | 65 British birds, longest egg first: `bird`, `length_in`, `breadth_in` (inches, from 1899), `said` (the Manual's sentence on the eggs, as scanned, empty for a few), `in_1889` (the earlier edition's figures, null where its scan gave none) and `agrees`. | Of the 39 birds read from both scans, 34 give the same two figures. |

The sizes give an egg's length and breadth, not its outline: how pointed it is must come from
`said` ("pear-shaped") or from the painter. `said` keeps the scan's misreadings. The colours
of the eggs are in those words, and nowhere as numbers.

## Tree rings

Source: the International Tree-Ring Data Bank at NOAA,
[`brit008.rwl`](https://www.ncei.noaa.gov/pub/data/paleo/treering/measurements/europe/brit008.rwl),
European oak at Lockwood, measured by Michael Baillie. A NOAA public data set; cite the Data
Bank and the measurer. `make_rings.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `rings.json` | `site`, `species`, `cores` (15, longest first): `core`, `first_year`, `width_mm`, one a year from the pith outwards, 1652 to 1975 at the widest. | Year-to-year changes of the five longest cores correlate at 0.30 in the same year and about nothing a year out, so the years are aligned. |

## Passages for journal pages

Sources, all in the public domain, as plain text: Project Gutenberg
[42856](https://www.gutenberg.org/ebooks/42856) (*Journals of Dorothy Wordsworth*, ed. William
Knight, Macmillan, 1897, vol. 1), [1408](https://www.gutenberg.org/ebooks/1408) (White,
*Selborne*; the file names no edition), [2010](https://www.gutenberg.org/ebooks/2010) (Darwin,
*Autobiography*, ed. Francis Darwin) and [914](https://www.gutenberg.org/ebooks/914) (Dickens,
*The Uncommercial Traveller*), each saved as `NUMBER.txt`; and Howard, *On the Modifications of
Clouds*, third edition, London, 1865, the text of the scan
[`bub_gb_7BbPAAAAMAAJ_djvu.txt`](https://archive.org/download/bub_gb_7BbPAAAAMAAJ/bub_gb_7BbPAAAAMAAJ_djvu.txt),
saved as `howard.txt`. `make_texts.py` builds it.

| File | What it holds | Check |
| --- | --- | --- |
| `texts.json` | Eight passages by key, each `from` and `text`: the Grasmere daffodils, White on swifts and on his tortoise, Darwin's beetles, Dickens on the Royal Charter, and Howard's definitions of cirrus, cumulus and stratus. | Each passage is cut from its file by its first and last words, so it is the file's text; each was read through. |
