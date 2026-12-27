# Data for maps of the world

`outlines.npz` is carried by the package itself, as `src/pyntpot/atlas/natural-earth.npz`, and is not kept here twice.
The scripts beside this page make it from public sources, and nothing in it is invented. They fetch nothing: download the
sources into one folder, then run `make_outlines.py` on it as its first lines say. The sources were downloaded on
27 December 2026.

## Countries, lakes, rivers, cities and names

Source: [Natural Earth](https://www.naturalearthdata.com/downloads/), versions 5.1.1 and 5.1.2, at
1:10,000,000. `outlines-small.npz` is the same from its 1:50,000,000 maps.

Licence: public domain. No credit is required; "Made with Natural Earth" is a courtesy.
`make_outlines.py` builds both, with `arcs.py`, `outline_words.py` and `disputed_places.py`.

| File | What it holds | Check |
| --- | --- | --- |
| `outlines.npz` | 258 countries and territories in 376 parts; 365 lakes, 1,062 lengths of river, 1,140 cities and 640 names of ranges, seas and islands. Each border is kept once, as an arc, and a country is a list of arcs, so neighbours always meet and a pen can draw each line once. `read_outlines.py` reads it, and says what the arrays are. | The area of a country differs from the source by 0.08 per cent at the median. Overlaps between neighbours come to 6 square kilometres in the world. |

Lines are moved by at most 1/950 of the length of the country they bound, and by 80 metres to 3.5
kilometres. The smallest islands are left out, so a group of them loses area: the Nicobars 13 per
cent, the Andamans 7. The upper Þjórsá in Iceland is called by another name in the source, and is
mended here.

### Whose borders

Natural Earth draws who holds the ground. The files keep that as `part_held`, and beside it
`part_country`, the country a part is counted in by default. The two differ for six parts, for one of
two reasons.

- The United Nations declared the change null or invalid: Crimea is counted in Ukraine ("having no
  validity", of the referendum, [General Assembly resolution 68/262](https://en.wikisource.org/wiki/United_Nations_General_Assembly_Resolution_68/262)); the Golan Heights in Syria ("null and void and
  without international legal effect", [Security Council resolution 497](https://avalon.law.yale.edu/20th_century/un497.asp)); East Jerusalem in Palestine ("null
  and void", of every measure altering the status of the city, [resolution 478](https://en.wikisource.org/wiki/United_Nations_Security_Council_Resolution_478), which counts
  Jerusalem among the territories occupied since June 1967); and Northern Cyprus, with the buffer zone, in Cyprus
  ("legally invalid", [resolution 541](https://en.wikisource.org/wiki/United_Nations_Security_Council_Resolution_541)).
- Western Sahara is whole and a country of its own, because it is among the 17 territories that the
  United Nations [lists as not governing themselves](https://documents.un.org/doc/undoc/gen/n25/186/95/pdf/n2518695.pdf) (A/80/23, paragraph 45 and chapter VIII). The part that Morocco
  holds is counted in Morocco only in `part_held`.

The resolutions say what is void, and not where a map should colour a place: that step is ours. The
lines of these parts are marked as disputed, but for Western Sahara's with Algeria and Mauritania, which Natural Earth calls
international boundaries. Neither array is a judgement on any claim, and a picture says which it used, in words such as "Borders
after Natural Earth, with Crimea counted in Ukraine". `disputed_places.py` lists every such place and is where to
change one. `outlines-small.npz` has no part for East Jerusalem or the buffer zone: its source
draws the Old City in the West Bank, so that it is counted in Palestine by both arrays.
