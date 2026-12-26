# Write a theme

A theme is a YAML file that names a base theme and gives only the style fields it changes.
Every field it leaves out keeps the base theme's value. This guide writes a theme over
`sepia`, loads it, sets up editor completion and reads a load error. You need a first map
from the [tutorial](../tutorials/index.md). Every field a theme can set is on the
[style fields](../reference/style-fields.md) page.

## Steps

1. Write `my-theme.yaml` beside your track. This one starts from the packaged `sepia`
    theme, makes the route maroon and gives the wood a greener wash:

    ```yaml
    # yaml-language-server: $schema=https://findlaywebb.github.io/pyntpot/reference/theme.schema.json
    extends: sepia
    route_ink:
      colour: "#7b2335"
    cover:
      pigments:
        wood: "#8f9f6a"
    ```

    The first line points your editor at the theme schema (see
    [Editor completion](#editor-completion)); pyntpot reads it as a comment. Quote every
    colour: in YAML an unquoted `#` starts a comment.

    The command line writes the first two lines for you. It never overwrites a file:

    ```bash
    pyntpot theme new my-theme.yaml --extends sepia
    ```

2. Load it, and paint with it instead of `Style.default()`:

    ```python
    from pathlib import Path

    from pyntpot.maps import Style

    style = Style.from_yaml(Path("my-theme.yaml"))
    ```

    Pass `style` to `fetch`, `paint`, `letter` and `compose`, as
    [`examples/route_map.py`](https://github.com/findlaywebb/pyntpot/blob/main/examples/route_map.py)
    does with the default. Plates painted in another style are painted again, so your
    change always shows.

    From the command line, pass the file to `--style`:

    ```bash
    pyntpot map route.gpx -o out/route.png --cache cache/ --contact https://example.org/your-project --style my-theme.yaml
    ```

3. Check that the theme took. The wood is yours and every other pigment is still sepia's:

    ```python
    style.cover.pigments["wood"]  # CoverPigment(colour='#8f9f6a', transparency=0.05)
    style.cover.pigments["water"] == Style.named("sepia").cover.pigments["water"]  # True
    ```

## Choose a theme by name

The package ships five themes. `Style.themes()` lists their names:

```python
Style.themes()  # ('bold', 'default', 'pen-and-ink', 'sepia', 'winter')
```

`Style.named("sepia")` loads one by name. `default` is the default look, the same style as
`Style()` and `Style.default()`. When a value may be either a name or a file, as an
argument to your own script might be, use `Style.from_theme`: a value ending in `.yaml`
is a file, read from the current directory or from `relative_to=`, and any other value is
a name.

```python
style = Style.from_theme("sepia")
style = Style.from_theme("my-theme.yaml")
```

The command line takes a name the same way:

```bash
pyntpot map route.gpx -o out/route.png --cache cache/ --contact https://example.org/your-project --style sepia
```

## What a theme can say

- **`extends`** names the base theme: a packaged theme's name, or a `.yaml` path read from
  the directory of the file that names it. Without `extends`, the base is `default`. The
  base may extend another theme in turn, and so on down to `default`; a chain that comes
  back to a file it has already read is an error that names the cycle.
- **Groups merge.** A group you name, such as `route_ink`, keeps every field you leave
  out from the base.
- **Table fields merge per entry.** Naming `cover.pigments.wood` changes the wood and keeps
  every other pigment. An entry that is itself a table, such as `brush.brush_overrides.lane`,
  merges the same way. The exception is a `cover.pigments` entry, which is replaced whole: a
  colour and its transparency go together.
- **A cover pigment carries its transparency.** Each `cover.pigments` entry is a reference (a
  `#rrggbb`, a pigment name or an alias) or a table `{pigment: <reference>, transparency: <0
  to 1>}`. Its transparency is the entry's own, else the named pigment's own, else the cover
  class's built-in one. So a theme that only rebinds a class by hex keeps that class's
  look, and `wood: {pigment: "#556b2f", transparency: 0.03}` is the way to change it. A
  child theme that rebinds a class by bare hex takes the built-in transparency, not its
  parent's, because the child's entry replaces the parent's whole.
  `paper.pigment_transparency` no longer exists: a theme that sets it is told to use
  `cover.pigments.<class>.transparency`.
- **Everything else replaces.** A number, a string, a colour or a list is taken whole:
  setting `brush.blotch_m` to `[200.0, 26.0]` sets both of its numbers.
- **Booleans are `true` and `false` only.** `no`, `yes`, `on` and `off` are strings, so
  `grid: no` is an error, not false.
- **One way to reuse a theme.** Anchors (`&`), aliases (`*`), merge keys (`<<`), tags
  (`!!str`), `%` directives, duplicate keys and a second document (`---`) are refused.
  Use `extends`.

Every key and value is checked when the theme loads, before anything is fetched: unknown
keys at every level, each value's type, the choices of a field such as `drawn_as`, brush
ids, colours (a `#rrggbb`, a pigment name or an alias) and the range of a number that has
one, such as an opacity from 0 to 1. [Style fields](../reference/style-fields.md#ranges)
lists the ranges.

## Name a colour

Every colour field takes one of three things: a `#rrggbb`, the name of a pigment, or an
alias that your theme or its palette defines. The names of the built-in pigments are on the
[pigments](../reference/pigments.md) page; `ultramarine` and `cerulean` are two. Names are
lower case, and hex is stored lower case whatever you write.

<!-- theme: names.yaml -->
```yaml
extends: sepia
colours:
  loch: cerulean
  slate: "#4a5560"
route_ink:
  colour: slate
cover:
  pigments:
    water: loch
```

`colours:` is a table of alias to a pigment name or a hex. An alias stands for a pigment: an
alias to a name is that pigment, and an alias to a hex is the anonymous pigment of that hex.
A colour field takes the pigment's colour when the theme loads, so the two fields above are
`#4a5560` and cerulean's `#2a7ab0`. An alias cannot name another alias, and it cannot reuse a
built-in pigment name. When an alias needs to replace one that a base theme or a palette
already defines, write it as a table with `override`:

<!-- theme: override.yaml -->
```yaml
extends: names.yaml
colours:
  loch: {colour: indigo, override: true}
```

An alias is lower case words joined by single underscores, such as `loch` or `moss_green`.

## Share colours with a palette

A palette is a named set of aliases. `palette: plain` gives a theme ten everyday colour
words, such as `sky` and `navy`, each one a built-in pigment:

<!-- theme: plain.yaml -->
```yaml
extends: sepia
palette: plain
route_ink:
  colour: navy
```

`Palette.names()` lists the packaged palettes. A palette of your own is a YAML file that holds
only `colours:`, named by path like a theme (`palette: my-palette.yaml`, read from the
directory of the file that names it):

<!-- palette: my-palette.yaml -->
```yaml
colours:
  moss: "#6b7a3a"
  sea: cerulean
```

A GIMP `.gpl` palette file works the same way: `palette: my-palette.gpl`. Each row's name
becomes an alias, in lower case with each run of other characters turned into one
underscore, and each takes the anonymous pigment of the row's colour. A row with no name,
a name that starts with a digit, two rows that give one alias, and a name that is a built-in
pigment are each an error, never dropped. To make a `.gpl` from a palette, or from the
pigments, in Python:

```python
from pathlib import Path

from pyntpot.maps import Palette

Path("plain.gpl").write_text(Palette.named("plain").to_gpl())
Path("pigments.gpl").write_text(Palette.registry_gpl())
```

A `.gpl` file holds a colour and a name only, so a pigment's transparency does not travel in
it. The pigments file is for other tools: it uses the built-in names, so a theme cannot
read it back as a palette. A theme alias of the same name as one in its palette is an error
unless the theme marks it `override`.

## Add a pigment

`pigments:` adds pigments of your own to a theme. Give a colour, and optionally a
`transparency` from 0 to 1 and a `colour_index` code, or derive one from a built-in with
`base`, changing only the fields you give:

<!-- theme: pigments.yaml -->
```yaml
extends: sepia
pigments:
  slate: {colour: "#4a5560", transparency: 0.3}
  loch_blue: {base: cerulean, colour: "#2a6f9e"}
route_ink:
  colour: loch_blue
```

A pigment may not take a built-in name; `ultramarine: {colour: "#000000"}` is refused, and
the message gives the derived form, `my_ultramarine: {base: ultramarine}`. To change what a
map role looks like, set the role (`cover.pigments.built`) instead.

## How names bind down `extends`

Aliases, pigments and effect presets accumulate from the base-most theme of an `extends`
chain upwards, and replacing an inherited one needs `override: true`. A name binds in the
file that writes it. So a child that rebinds an alias does not recolour a field its parent
set with that alias:

<!-- theme: parent.yaml -->
```yaml
extends: sepia
colours:
  sky: cerulean
route_ink:
  colour: sky
```

<!-- theme: child.yaml -->
```yaml
extends: parent.yaml
colours:
  sky: {colour: indigo, override: true}
```

The child's route is still cerulean, because `sky` meant cerulean where the parent wrote
it. To recolour the route, the child sets `route_ink.colour: sky` itself. A theme has one
palette in effect, the nearest `palette:` in its chain, so a child's `palette:` replaces its
parent's.

## Line effects

A line effect is something laid round a line: a casing (a ring of another colour), a glow (a
soft lift toward the paper) or a shadow. A stack holds at most one of each. `line_effects:`
gives a stack to a line class, and the route:

<!-- theme: effects.yaml -->
```yaml
extends: sepia
effect_presets:
  soft: {glow: {spread_px: 1, blur_px: 3, strength: 0.5}}
line_effects:
  route: halo
  lane: soft
```

The keys are `major`, `medium`, `minor`, `coast`, `road_major`, `lane`, `track` and
`route`. A value is one of the three built-in presets, `cased`, `halo` and `lifted`; the
name of an `effect_presets:` entry of your own; or a stack written out. A casing takes
`width_px`, `colour` and `strength`, a glow `spread_px`, `blur_px` and `strength`, and a
shadow `offset_px`, `blur_px`, `strength` and `colour`. A `_px` is from 0 to 16 and a
`strength` from 0 to 1; a value outside is an error. Every default is off, so a theme that
writes none of this paints as before. A preset of your own may not take a built-in
preset's name, and replacing an inherited one needs `override: true` in the preset. The
[schema](../reference/theme.schema.json) lists every field.

A reserve lays the paper itself back round a line, where a casing lays a colour. It takes
`width_px` from 0 to 16 and `pool` from 0 to 1, and a class takes a casing or a reserve, not both:

<!-- theme: reserve.yaml -->
```yaml
extends: sepia
line_effects:
  road_major:
    reserve: {width_px: 2, pool: 0.3}
```

`casing_unions:` is a top-level list of lists of classes whose rings are laid as one, so a junction
is one band. The members are of one group, share one colour and strength, and never include the
route; `casing_unions: []` turns an inherited set off:

<!-- theme: unions.yaml -->
```yaml
extends: sepia
line_effects:
  road_major:
    casing: {width_px: 2, strength: 0.9}
  lane:
    casing: {width_px: 2, strength: 0.9}
casing_unions: [[road_major, lane]]
```

[Line effects](../reference/line-effects.md) lists every rule and the error each breaks.

## Strengthen or soften the relief

The shaded relief under the washes is `cover.relief_strength`, which multiplies its density and
the ceiling the density is held to. `1.0` is the default, `0` is no relief and a larger number
paints the slopes darker:

<!-- theme: relief.yaml -->
```yaml
extends: sepia
cover:
  relief_strength: 2.0
```

![Four close windows of the Ambleside card on the slope of Loughrigg Fell, the hillside shaded more heavily from left to right as the strength rises.](../images/how-to/relief-strength.webp)

*Painted by `examples/relief_grid.py` (the Ambleside fixture, the default style). The labels read 0, 2, 4 and 8 across. The value is `relief_strength`.*

At 0 the washes are flat. At 2 the fell carries a shade under the colour, at 4 the slopes
take on the form of the ground, and at 8 they are dark enough to dull the colour of the land
under them, which suits a map of mountains. Past about 8 the relief stops growing darker. `1.0`
is the default's own, a quieter shade than any of these cells. `cover.relief` set to `false`
turns the relief off whatever its strength.

## Choose which land cover shows on top

Where two kinds of land overlap on the map, one of them shows. `cover.cover_order` lists the
cover classes from the bottom up, and a later class paints over an earlier one. The default
paints school, college and university land (`campus`) first, so a college's quads and gardens
stay green on top of it, and paints the town (`built`) over the greens.

This theme puts `campus` above `built` instead, so college land reads as solid town:

<!-- theme: cover-order.yaml -->
```yaml
extends: sepia
cover:
  cover_order:
    - farmland
    - meadow
    - orchard
    - scrub
    - heath
    - sand
    - rock
    - wetland
    - built
    - campus
    - works
    - wood
```

The list is taken whole, so name every class once. A theme that leaves one out does not load,
and the message names the missing class. The order moves no outline and no colour: `campus` is
washed with `built`'s pigment wherever it sits. The order is read when the basemap is fetched,
so pass the same style to `fetch` and to `paint`.

## Change the pin at the end of a leader

A leader is the thin line from a landmark's or a note's name to its place, and it ends in a
pin: by default a ring that opens towards the leader. `lettering.pin_icon` chooses another:

| `pin_icon` | What is drawn | Where the leader ends |
| --- | --- | --- |
| `open_ring` | a ring with a gap | at the centre, through the gap |
| `closed_ring` | a whole ring | at the ring |
| `dot` | a small solid dot | in the dot |
| `cross` | two crossed strokes | at the edge of the cross |
| `flag` | an upright flag | at the foot of the staff |
| `none` | nothing | at the place itself |

This theme draws a flag half as large again:

<!-- theme: pins.yaml -->
```yaml
extends: sepia
lettering:
  pin_icon: flag
  pin_size_mult: 1.5
```

An icon turns to face its leader. To make every pin on the map face one way, turn that off and
give an angle in degrees: 0 is right, 90 is down and -90 is up. This theme opens every ring
upwards, with a gap wide enough to make it a cup:

<!-- theme: pins-fixed.yaml -->
```yaml
extends: sepia
lettering:
  pin_turns: false
  pin_angle_deg: -90
  pin_gap_mult: 1.3
```

A leader that does not come through the gap of such a ring stops at the ring. A flag faces its
leader with its staff and flies its cloth to the other side, so `pin_angle_deg: 180` flies
every flag to the right.

One pin serves every name on the map. The label placer does not move names away from a larger
pin, so look at the map after raising `pin_size_mult`.

## Editor completion

The directive line at the top of a theme names the JSON Schema for theme files:

```yaml
# yaml-language-server: $schema=https://findlaywebb.github.io/pyntpot/reference/theme.schema.json
```

1. Install an editor plugin built on the YAML language server, such as Red Hat's YAML
    extension for VS Code.
2. Open your theme. The plugin reads the directive line and fetches the schema.
3. Start a key under a group. The plugin offers the group's fields, each with its default
    and its description, and the choices of a field that has a fixed set. It underlines a
    key the group does not have.

The schema is also in the package, at `src/pyntpot/maps/themes/theme.schema.json`, if your
editor works offline: point the directive line at that file's path instead.

## When a theme does not load

`Style.from_yaml`, `Style.named` and `Style.from_theme` raise `ThemeError` with every
problem in the theme, not only the first. Take this broken copy of `my-theme.yaml`:

<!-- theme: my-theme.yaml broken -->
```yaml
# yaml-language-server: $schema=https://findlaywebb.github.io/pyntpot/reference/theme.schema.json
extends: sepia
wash:
  blom: false
paper:
  grid: no
route_ink:
  drawn_as: pne
  opacity: 2.0
```

Loading it ends with:

```
pyntpot.maps.theme_errors.ThemeError: /home/you/maps/my-theme.yaml:4: wash.blom: unknown key; did you mean blooms?
/home/you/maps/my-theme.yaml:6: paper.grid: 'no' is not a boolean (true or false)
/home/you/maps/my-theme.yaml:8: route_ink.drawn_as: 'pne' is not one of 'pen', 'solid'
/home/you/maps/my-theme.yaml:9: route_ink.opacity: 2.0 is not from 0 to 1
```

Each line is one problem: the file's full path and line, the dotted key, and what is
wrong. The fixes are `blooms: false`, `grid: false`, `drawn_as: pen` and an `opacity`
from 0 to 1. A problem in a
theme that yours extends names that theme's file. In Python, the error's `problems` holds
each as a `ThemeProblem` with its `path`, `key`, `line` and `message`.

Colour names and effect presets are checked the same way. This theme misspells a
pigment, uses an alias nothing defines and names a preset that does not exist:

<!-- theme: my-theme.yaml broken -->
```yaml
extends: sepia
colours:
  sky: ultramarin
route_ink:
  colour: sky
line_effects:
  route: halo
  lane: gloww
```

```
pyntpot.maps.theme_errors.ThemeError: /home/you/maps/my-theme.yaml:3: colours.sky: 'ultramarin' is not a pigment or a hex; did you mean ultramarine?
/home/you/maps/my-theme.yaml:5: route_ink.colour: 'sky' is not a pigment or a colour alias
/home/you/maps/my-theme.yaml:8: line_effects.lane: 'gloww' is not an effect preset
```

`pyntpot map --style my-theme.yaml` prints the same lines, each after `pyntpot map: `,
and exits with status 2 before it fetches anything. To read them without painting a map,
check the theme. It prints each line after `pyntpot theme check: ` and exits with status
2, or with status 0 when the theme loads:

```bash
pyntpot theme check my-theme.yaml
```

Other messages you may meet:

- **`has no value`.** The key has nothing after its colon. An unquoted colour does this,
  because `#` starts a comment: write `colour: "#7b2335"`.
- **`renamed to drawn_as`.** The key has a new name. Write the new one.
- **`anchors are not allowed; use extends`**, and the same for aliases, merge keys, tags
  and directives. Move the shared values into a theme of their own and `extends` it.
- **`no theme named 'nope'; available: bold, default, pen-and-ink, sepia, winter`.** The
  name is not a packaged theme. A file must end in `.yaml` to be read as a file.
- **`theme files end in .yaml; did you mean 'my-theme.yaml'?`** The file ends in `.yml`.
  Rename it.

## Convert a TOML theme

A `.toml` theme fails to load with `themes are YAML since ADR 0069: see 'Convert a TOML
theme' in the theme how-to`. A TOML theme holds every field, so converting it keeps only
the values that differ from the default look.

1. Save this script as `convert.py` beside `my-theme.toml`. It loads the old file's
    values, keeps the ones that differ from `Style()`, and writes them as YAML:

    ```python
    import dataclasses
    import tomllib
    from pathlib import Path

    from ruamel.yaml import YAML

    from pyntpot.maps import Style


    def changed(old, base):
        """Return the parts of `old` that differ from `base`, or None when nothing does."""
        if isinstance(old, dict):
            base = base if isinstance(base, dict) else {}
            diff = {key: changed(value, base.get(key)) for key, value in old.items()}
            return {key: value for key, value in diff.items() if value is not None} or None
        return None if old == base or (isinstance(old, list) and tuple(old) == base) else old


    old = tomllib.loads(Path("my-theme.toml").read_text())
    base = {name: dataclasses.asdict(getattr(Style(), name)) for name in Style.model_fields}
    YAML().dump(changed(old, base) or {}, Path("my-theme.yaml"))
    ```

2. Run it with `python convert.py`, or `uv run python convert.py` from a checkout.
3. Add the directive line from [Editor completion](#editor-completion) at the top of
    `my-theme.yaml`.
4. Load the new file with `Style.from_yaml`. If it reports `route_ink.style: renamed to
    drawn_as`, rename that key to `drawn_as`, or delete the line when its value is `solid`,
    the default.

The new file extends `default`. If the old theme was a copy of one of the packaged themes
with a few changes, add `extends: sepia` (or that theme's name) and delete the lines that
match it.

## Four packaged themes

`pen-and-ink`, `sepia`, `bold` and `winter` are override files in
[`src/pyntpot/maps/themes/`](https://github.com/findlaywebb/pyntpot/tree/main/src/pyntpot/maps/themes/),
each over the default.
[`examples/map_styles.py`](https://github.com/findlaywebb/pyntpot/blob/main/examples/map_styles.py)
paints the Ambleside route in one of them. Read the files beside the pictures to see what
each changes, or pass the name to `--style`.
[`examples/theme_preview.py`](https://github.com/findlaywebb/pyntpot/blob/main/examples/theme_preview.py)
paints any theme on the preview fixture, a made-up route on the Exmoor coast at Lynmouth that holds every
feature a theme can get wrong.

The preview card is the quick way to see a theme whole. To preview your own theme, run:

```bash
uv run python examples/theme_preview.py --theme path/to/my-theme.yaml out/
```

A theme path is relative to the repository's top directory. The card is saved as
`out/preview.png`. It paints the synthetic route in the
preview fixture, `tests/fixtures/preview/`, offline, and gathers the coast, the river that splits,
the lake, roads over water and the small patches of every cover class on one card, so you can see
how they meet in your colours. The card below is in the default theme.

![The synthetic Lynmouth preview card in the default theme: a pale wash of green and tan land, a coast with an island, a river splitting round a bar, a lake with an island, roads over the water and a magenta route lettered with a landmark and a journal note.](../images/preview/default.webp)

*Painted by `examples/theme_preview.py` with `theme="default"`.*

### Pen and ink

![A route map of Ambleside in near-black ink on pale paper, with grey roads and rivers, a pale grey tint for the land and a black route.](../images/map-styles/pen-and-ink.webp)

*Painted by `examples/map_styles.py` with `figure="pen-and-ink"`.*

![The synthetic Lynmouth preview card in the pen-and-ink theme: near-black ink on pale paper, with grey land tints, a coast with an island, a split river, a lake and a black route.](../images/preview/pen-and-ink.webp)

*Painted by `examples/theme_preview.py` with `theme="pen-and-ink"`.*

The colour washes are off. `land_cover` is false in `cover`, so the land takes pale grey
tints. `brush.brushes` picks other brushes for the roads and rivers, `brush.river_mult`
thins the rivers, and `route_ink` makes the route black. Its file is
`src/pyntpot/maps/themes/pen-and-ink.yaml`; paint with it by `--style pen-and-ink`.

### Sepia

![A route map of Ambleside in faded browns on yellowed, foxed paper with a dark vignette and a rust-brown route.](../images/map-styles/sepia.webp)

*Painted by `examples/map_styles.py` with `figure="sepia"`.*

![The synthetic Lynmouth preview card in the sepia theme: faded browns on yellowed paper with a dark vignette, the coast, island, split river and lake in brown, and a rust-brown route.](../images/preview/sepia.webp)

*Painted by `examples/theme_preview.py` with `theme="sepia"`.*

The `paper` group yellows the paper and raises the wear, the foxing and the vignette.
Every pigment in `cover.pigments` is a faded brown or ochre. The brush ids in
`brush.brushes` differ from the default's, and the rivers and roads come out brown. Its
file is `src/pyntpot/maps/themes/sepia.yaml`; paint with it by `--style sepia`.

### Bold

![A route map of Ambleside in saturated greens, oranges and blues, with a thick magenta route.](../images/map-styles/bold.webp)

*Painted by `examples/map_styles.py` with `figure="bold"`.*

![The synthetic Lynmouth preview card in the bold theme: saturated greens, oranges and blues, the coast, island, split river and lake, and a thick magenta route.](../images/preview/bold.webp)

*Painted by `examples/theme_preview.py` with `theme="bold"`.*

The pigments in `cover.pigments` are saturated, and each carries a lower transparency, so
they lay down denser. `brush.river_mult` widens the rivers. `nib` letters larger
and heavier. `route_ink` makes the route magenta and 8 pixels wide, and `line_effects` cases it with
`bold_cased`, a preset of its own in `effect_presets`: a cream ring 3.4 pixels wide at full
strength, wider than the built-in `cased` so that it still reads as a paper margin when the card is
shown at page width, and keeps the route apart from the rivers and roads it crosses. Its file is
`src/pyntpot/maps/themes/bold.yaml`; paint with it by `--style bold`.

### Winter

![A route map of Ambleside in cool greys and blues on pale blue-white paper, with a scarlet route.](../images/map-styles/winter.webp)

*Painted by `examples/map_styles.py` with `figure="winter"`.*

![The synthetic Lynmouth preview card in the winter theme: cool greys and blues on pale blue-white paper, the coast, island, split river and lake, and a scarlet route.](../images/preview/winter.webp)

*Painted by `examples/theme_preview.py` with `theme="winter"`.*

The paper is a pale blue-white without foxing, and the pigments are greys and blues. The
roads are grey-brown. The route is the one warm colour on the map. Its file is
`src/pyntpot/maps/themes/winter.yaml`; paint with it by `--style winter`.
