# Use another font for the lettering

Letter the names on your map in a typeface of your own. The hand reads one `.ttf` file, and
the style's `face.label_face` says which. Left empty, it opens Patrick Hand. The package carries
five more, which you name without a path: `label_face: engraver-italic`.
[Period lettering](../reference/letters.md#period-lettering) lists them.

**Before you start:** you need a `.ttf` file you may use, and a track you can already map
with [`pyntpot map`](map-from-the-command-line.md) or a script that calls `fetch`, `paint`,
`letter` and `compose`. Check the font's licence yourself. pyntpot does not.

## Steps

1. Write a theme file that names the font. Give the full path, because a relative one is
    read from the directory you run the command in, and not from the theme's directory.
    Save this as `serif.yaml`:

    ```yaml
    face:
      label_face: /usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf
    ```

    The face is the only thing the theme changes. [Write a theme](write-a-theme.md) explains
    how a theme overrides the default look.

2. Pass the file to `--style`:

    ```bash
    pyntpot map route.gpx -o out/route.png --cache cache/ --contact you@example.org --style serif.yaml
    ```

    Only the lettering is written again. A new face is not part of what the washes are
    painted from, so the plates already in the cache stay as they are and the nib plate is
    replaced.

3. In a script, copy the style with a new `face` group:

    <!-- from examples/how_to_own_font.py -->
    ```python
    def with_face(style: Style, face: Path) -> Style:
        """Return the style with its lettering written from the font file at `face`."""
        return style.model_copy(update={"face": replace(style.face, label_face=str(face))})
    ```

4. Choose how the face is traced, if the default does not suit it. `face.label_trace` is
    `centreline` by default, which thins each letter to a written line for the nib to follow,
    and `outline`, which draws round each letter's contour. A theme sets it beside the face:

    ```yaml
    face:
      label_face: /usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf
      label_trace: outline
    ```

    ![The name Rydal Water traced two ways, large and then small. By centreline each letter is one written line. By outline each large letter is a hollow shape with a line round it, and the small ones close up into heavy black letters.](../images/how-to/font-traces.webp)

    *Painted by `examples/lettering_comparisons.py` (figure traces). Both are Patrick Hand, the hand's own face. Your font is traced the same two ways.*

## Result

Run `examples/how_to_own_font.py` with your track, a cache directory, an output directory,
a contact and the font:

```bash
uv run python examples/how_to_own_font.py route.gpx cache/ out/ you@example.org face.ttf
```

It logs how many names were lettered and writes `out/own_face.png`:

```text
INFO:__main__:lettered 9 names in face.ttf
INFO:__main__:wrote out/own_face.png
```

The data credit at the foot of the map is set in the same face. The nib plate's sidecar,
`labels-centreline.json` in the plates directory, records the file's name without its
extension as `face`.

## When it goes wrong

- The map has no names, and the log says `no face to letter with: [Errno 2] No such file
  or directory: 'serif.ttf'`: the path does not name a file. The map is still written.
  A relative path is read from where you ran the command.
- `fontTools.ttLib.TTLibError: Not a TrueType or OpenType font`: the file is not a font. The
  run stops.
- A letter is missing from a name, and the log says `the face ... has no 'ŷ' (U+0177), so there
  is a gap for it in 'Tŷ Melin'`: the font has no glyph for it. Choose a font that covers the
  accents your names use, such as the circumflex of Tŷ Melin in Y Fenni. A prime or a minus the
  font lacks is no gap: it is set as a straight quote or a dash.
- The names look cramped or loose: the face's own widths are used, and a face that is half
  as wide again sets every name half as wide again.
