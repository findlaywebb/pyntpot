# Change a wash colour in your own painting

Lay a wash in another colour: one of the painter's pigments, a `#rrggbb` of your own, or the
shipped pigment nearest to a colour you have in mind. The wash itself, its density, does not
change. Only the colour `composite` lays it in does.

**Before you start:** work through [Paint a watercolour](../tutorials/paint-a-watercolour/index.md),
and in particular [Lay a wash](../tutorials/paint-a-watercolour/lay-a-wash.md). This guide
changes one line of that script. For the colours of a map, which a theme sets, see
[Write a theme](write-a-theme.md#name-a-colour).

## Steps

1. Find the layer in your script. `composite` takes a list of layers, and a layer is a
    density, a colour as three floats and, when you know it, a transparency. The Lay a wash
    tutorial's layer is `(density, rgb(PIGMENTS["water"]))`, and its second member is the colour.
    Replace it.

2. Name the pigment with `pigment`, the one lookup. It takes a key, a `#rrggbb` or a
    `Pigment`, and returns a `Pigment` with a `colour` and a `transparency`:

    <!-- from examples/how_to_wash_colour.py -->
    ```python
    def layer(density: np.ndarray, ref: str | Pigment) -> PigmentLayer:
        """Return a density laid in the pigment `ref` names: a key, a `#rrggbb` or a `Pigment`."""
        chosen = pigment(ref)
        if chosen.transparency is None:
            return density, chosen.colour.rgb
        return density, chosen.colour.rgb, chosen.transparency
    ```

    A key such as `"sap_green"` or `"water"` finds one of the 31 shipped pigments in
    [Pigments](../reference/pigments.md), and brings its own transparency. A `#rrggbb` is an
    anonymous pigment with none.

3. To keep close to the palette but start from your own colour, ask the registry which
    shipped wash is nearest, and pass what it returns. It never chooses a body colour:

    <!-- from examples/how_to_wash_colour.py -->
    ```python
    REFS = ("sap_green", "#b8215e", PIGMENT_REGISTRY.nearest("#c4572a"))
    ```

    For `#c4572a`, a brick orange, that is `raw_sienna`.

4. Pass the new layer to `composite` where the old one was. If a pigment lies over another,
    its transparency decides how the one below shows through, when the paper's glazing is on,
    which it is by default. A bare `#rrggbb` has no transparency and takes the paper's
    `km_transparency`.

## Result

Run `examples/how_to_wash_colour.py` with an output directory:

```bash
uv run python examples/how_to_wash_colour.py out/
```

It lays three discs of one wash in three pigments and writes `out/wash_colours.png`: a green
one from the key `sap_green`, a crimson one from `#b8215e` and an ochre orange one from the
pigment nearest `#c4572a`. The discs have the same shape and the same mottle, because the
density is the same, and differ only in colour.

![Three round washes on paper with their names lettered under them: a green one, sap_green; a deep pink one, #b8215e; and an ochre orange one, raw_sienna, with a small flat square of redder brick orange beside it.](../images/how-to/wash-colours.webp)

*Painted by `examples/how_to_wash_colour.py` (figure named). The square is `#c4572a` itself. The nearest pigment is yellower: nearest is not the same.*

## When it goes wrong

- `ValueError: no pigment 'sap_gren'; did you mean sap_green?`: the key is misspelt. The
  message names the nearest key.
- `ValueError: '#b8215' is not a # and six hexadecimal digits`: a colour needs six digits.
  The short `#abc` form is refused.
- The wash is paler than the colour you gave: the colour is the pigment at full strength, and
  the wash lays a density of at most 1 over the paper. In the script the centre of the
  sap green disc averages `#5b803c` where the pigment's own colour is `#3f6b2a`.
