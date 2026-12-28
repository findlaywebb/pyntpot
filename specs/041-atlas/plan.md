# 041: plan

## The idea, tested first

A part of a chart takes a panel that says where a value falls. On a map a line bends, and may leave by one edge and come back by the other, so a map cannot stand in for a
panel everywhere. What `Panel`, `Dial` and a map all answer is two questions, and that is the seam:

```python
class PanelLike(Protocol):  # charts/places.py
    def at(self, across, up) -> np.ndarray: ...  # (n, 2) full-size pixels
    def read(self, points) -> tuple[np.ndarray, np.ndarray]: ...
```

`Note` and `Tallies` take it, so a note or a pile of bars stands at a longitude and latitude. Everything else in `charts` that draws lines or areas is given the page: `MapPanel.page` is
a plain `Panel` in full-size pixels, and `MapPanel.lines` and `.shapes` turn degrees into pieces of it, bent and cut. So `charts.Lines(world.page, world.lines(route))` needs no change in
`charts`, and a `FlowBand` is made for each piece. `Tallies`' line to a place that it stands away from, and its `Key`, need a small change each.

## The layer

`maps | atlas -> charts -> letters -> ink`, with `maps` and `charts` still strangers. A layers contract of `["maps | atlas", "charts", "letters", "ink"]` alone would let `maps`
import `charts`, so a forbidden contract is added for that: nothing gets looser. `httpx`, `pydantic` and `ruamel` stay out of `atlas`. ADR 0118.

## The interfaces under the parts

```python
class GlobeProjection(Protocol):
    def plane(self, lnglat) -> np.ndarray: ...      # radians on a unit globe, y up; for places inside `edge`
    def globe(self, xy) -> np.ndarray: ...          # the inverse, NaN where the plane has no place
    @property
    def edge(self) -> Seam | Cap: ...               # where the globe is cut: along a meridian, or round a circle

EqualEarth(middle_lng=0)            # equal-area; the world
Azimuthal(centre, reach_deg=120)    # equal-area (Lambert); a continent, a pole, a half of the Earth
Conic(middle_lng, parallels)        # equal-area (Albers); a country or a wide continent
Mercator(middle_lng=0)              # keeps angles; a sea chart
Globe(centre)                       # as seen from far off; nothing but looks

@dataclass(frozen=True)
class MapPanel:                     # box, projection, the plane's place at the box's middle, px for each radian, what `of` left out
    @classmethod  of(box, which, projection=None, whole=False) / between(box, lngs, lats, projection=None)
                  about(box, centre, reach_deg, projection=None) / world(box, middle_lng=0, projection=None) / globe(box, over)
    page -> Panel                           # the box in page pixels, for the parts of `charts`
    at(lngs, lats) / read(points) / shows(places) -> bool array
    lines(places) -> pieces                 # great circles between places, bent and cut
    shapes(ring) -> pieces                  # an area of the caller's own, its sides straight in degrees
    mask(which, sheet) -> array             # for pyntpot.ink's own brushes
    area_scale(places) -> array             # how large an area is drawn there, beside the map's middle

@dataclass(frozen=True)
class Region:   name, code, also, continent, part_of, middle, parts
class Regions:  a sequence; regions["ISL"], "Kenya" in regions, .only(*which), .named({"WLS": "Cymru"}), .moved("Crimea", to="RUS"), .read(path, name=, code=)
```

**Lines are held once, and shapes are made of them.** `SharedLines` keeps every line with the part on its left and on its right. The outline of any set of parts is the lines with
the set on one side only, joined end to end; so the lines inside a set dissolve, Lesotho is filled when Africa is, and nothing is cut out of its neighbour. A side that the data has only because it was cut at 180
degrees or at a pole is left out, and the ends join round the back.

**Rings live on the sphere**, with the inside on the left. A cut is then one algorithm for both edges: find where a ring crosses the edge, keep the runs inside, and join each run's end to the next beginning, going round the edge
with the inside on the left. A piece with no crossing that holds the whole edge (a sea that is the Earth less its land) is found by its winding seen from a point of the edge.
Lines are cut by the same crossings and never joined, so a cut is never inked.

**Colour that is a field.** A relief wash is a tone that varies from pixel to pixel, and `Coloured` had one strength a shape. Its `strength` may now be a `Tone`, an array
over a box, so a tone keeps to its shapes, takes a pot and keeps off solid shapes as any colour does. `Tints` are tones too: the layers meet along a level without a gap. Hachures
swell and taper, so `Inked` has `widths`, a line's own along it.

**Which regions `of` fits.** What is named is dissolved, and pieces are gathered from the largest, each that lies within 200 km of one gathered. So Indonesia, the Philippines and the United Kingdom are whole, and
Alaska, Svalbard, the Azores and the Malay peninsula are not. Of several regions the largest piece of each is gathered too, with what is near it, so that none asked for is missing. `whole=True` fits everything; `panel.left_out` names what was not fitted, and a line is logged when that is a tenth of the area or more.

**`Land` with no colour is lines only**, so that it can lie over a part that shades by a number and take no pot from it.

**What a choropleth is refused for.** The largest `area_scale` over the smallest, taken over the drawn outlines of the regions that have a number, is over 1.1. `accept_unequal_areas=True` takes it all the same. `Dots` has no such
keyword, because a dot is so many people for so much paper.

**Names.** A country is found by its name, its codes and the names in use for it (Eswatini and Swaziland, Türkiye and Turkey, Cape Verde, DR Congo, Ivory Coast, Burma, Czech Republic), whatever the case, the accents and the "the". `named` gives the caller's own language by code.

**Surfaces** are arrays that the caller has. The package reads no raster file and carries none; the how-to says where a relief grid is and loads it in three lines.

## Files

New, `src/pyntpot/atlas/`: `__init__.py`; `sphere.py` (vectors, great circles, winding); `projections.py`; `edges.py` (Seam, Cap); `cutting.py`; `map_panel.py`; `fitting.py` (which projection,
how large); `shared_lines.py`; `regions.py`; `geojson.py`; `carried.py` (the package's own set, `natural-earth.npz` beside it); `country_names.py`; `surface.py`;
parts: `land_part.py`, `sea_part.py`, `river_part.py`, `graticule_part.py`, `degree_frame.py`, `name_parts.py`, `shaded_part.py`, `disc_part.py`, `dot_part.py`, `flow_part.py`, `isoline_part.py`,
`relief_parts.py`; `table_rows.py` (a table's names matched to regions, and refused). Tests: `tests/unit/atlas/`, one file a module, `tests/property/test_atlas_cutting.py`.

Touched in `charts`: `places.py` (`PanelLike`), `tally_part.py`, `word_parts.py` and `key_part.py` (what they stand on), `drawn.py`, `painting.py` and `colour_laying.py` (`Tone`, `Inked.widths`, slice 5), `water_lines.py` (level lines made a function
of their own). Small, and in their own commits.

Also: `pyproject.toml`, `BOUNDARIES.md`, `tests/architecture/` (package lists, the new contract), `tests/unit/test_public_api.py`, `public_surface.txt`, `docs/architecture.md`, `docs/reference/atlas.md`,
`docs/how-to/paint-a-map-of-countries.md`, `mkdocs.yml`, `GLOSSARY.md`, `docs/decisions/0118-an-atlas.md`, `LICENSE-NATURAL-EARTH` and its line in `license-files`, `CLAUDE.md` not at all.

Left alone: `ink`, `letters`, `maps`, the pictures and their kits, every golden and pin.

## Slices, each useful by itself

1. **The Earth laid flat.** Projections, edges, cutting. No picture yet.
2. **Countries.** `Regions`, the carried set, GeoJSON, `MapPanel`, `PanelLike` in `charts`, `Land`, `Sea` in one colour, `Graticule`. *Pictures 1 and 3 may start.*
3. **Amounts.** `Shaded` and `StepsKey`, `Discs`, `Dots`, `Flows`. *Pictures 6 to 9.*
4. **An atlas's look.** Colour in a band inside an outline, water-lines, `Rivers`, `Lakes`, `Cities`, `Names`, `DegreeFrame`. *Picture 5.*
5. **Surfaces.** `Surface`, `Tone`, `ReliefWash`, `Tints` (height and depth), `Isolines`; then `Hachures`, which calls `ink.hatch_rows` when that has landed. *Pictures 2, 4 and 10.*
6. **Docs**, the how-to and its pictures, and what the painters have asked for by then. `Discs(apart=True)` comes here.

Each slice ends in a commit, its parts painted at two sizes and looked at 1:1, and a message with a script that works.

## What each test proves

- `projections`: Snyder's printed examples for Albers, Lambert's azimuthal, orthographic and Mercator, and Equal Earth's published coefficients, to their last figure. Hypothesis: `globe` undoes `plane` inside the edge;
  the area of a small square is kept by those that say so, and an angle by Mercator.
- `cutting`: a square across the seam becomes two that meet the edge at the same latitudes; with the middle moved, one. A ring round a pole goes down to the edge, along it and back. Half a disc is left at
  the limb of a globe, closed along it. A hole across the seam opens. The Earth less a square is everything but a square. Hypothesis: whatever the ring and the middle, the area on an equal-area
  plane is the area on the sphere, and the pieces of a line are as long as the line.
  A great circle over a pole is two pieces and no ink along the pole's edge; opposite places are refused by their row; a corner on the edge, a ring that touches the rim and one wholly behind.
- `regions`: found by name, by either code, without its accent, by continent; refused with the nearest name; two squares that touch have one border and one coast; a file with rings the wrong way round, one
  split at 180 degrees and one not, are the same region.
- `carried`: each country has an area within 2% of its published one, over a list of twenty (the CIA World Factbook's total areas, inland water in them); under 500 KB; the 49th parallel is within a fiftieth of a degree of 49 all along; Lesotho is a hole in South Africa; Russia is whole at 180.
- `map_panel`: `read` undoes `at`; `of` on Indonesia, the United Kingdom, Malaysia and Africa, and what each leaves out; the choice of projection for five places; a hidden place is refused by its row; `area_scale` is 1 on an equal-area map
  and grows as the square of the secant on Mercator.
- `charts` on a map: `Lines`, `Shapes` and a `FlowBand` on `page`, a `Note` and `Tallies` at a place, and their keys. Water-lines and a coast's band of colour follow the coast, and never the limb or the frame.
- Lesotho is filled in `Land("Africa")`, and in `Shaded` when it is in South Africa's class.
- Each part: what is drawn for two or three regions that can be worked out by hand; each refusal with the words of its message; a sum read back from the shapes (a disc's area, a flow's width, the number of dots,
  the class of each country and the sample in its key).
- The painter: a `Tone` of one strength is as dark as a shape of that strength, and a proof is the print brought down.
- Small painted plates, one a projection family, pinned as `tests/unit/charts/test_painting.py` pins its own.

## What could go wrong

- **Conflicts in `charts`** with the two agents there: the changes are a few lines, each in its own commit.
- **Speed.** The set has some 200,000 points. Cutting works on whole arrays and loops only over crossings; a country off the map is dropped by its bounding cap first. Aim: a world map's shapes in
  under a second. `Drawn` for a coast of 1,400 rings may be slow to ink by hand: measure in slice 2.
- **A refused choropleth on a globe** will annoy somebody. The message gives the projection to use, `Azimuthal` about the same point, which looks much the same.
- **`Tallies` with a row that is behind the globe** refuses the whole table. `shows` tells a caller which rows to keep, and the message says so.

## Whose borders

A setting, `disputed`, on `countries` and on every way to make a `MapPanel`, which keeps it so that every part of one map agrees.

- `"restored"`, the default: as Natural Earth draws them, by who holds the ground, but for places named one by one. The United Nations declared the change null or invalid for Crimea, in Ukraine, the
  Golan Heights, in Syria, East Jerusalem, in Palestine, and Northern Cyprus with the buffer zone, in Cyprus. It lists Western Sahara as a territory that does not govern itself, so that is whole.
- `"held"`: as Natural Earth draws them throughout.
- a mapping, for one place or several over the default: `{"Crimea": "Russia", "Somaliland": "Somalia"}`. A name that is not in the set is refused with the nearest.

A disputed line is broken either way, and `Land(broken=False)` draws it as any other. The outline is dissolved after the setting is applied. The reference has every place in one table, and a test holds each to it under
both views. The ADR gives the reason and says that it is a default and not a ruling.

## Coordinates in tests

`tests/architecture/test_coordinates.py` keeps a pair of two-decimal degrees near Britain inside a fixture box. A map of the world needs places all over it, to a whole degree or a tenth, which that test
does not read as a place; ADR 0118 says so.
