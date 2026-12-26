# Paint a watercolour

You paint seven small pictures, one after another, each with a short script. You
stretch paper, lay a wash on it, pull a brush and a pen across it, mix two pigments,
write a name by hand and put it all together in one painting. The engine makes every
mark, and you can read how in the script.

Each page uses only what the pages before it taught you, so take them in order:

| [Stretch the paper](stretch-the-paper.md) | [Lay a wash](lay-a-wash.md) | [Pull a brush](pull-a-brush.md) |
| --- | --- | --- |
| [![A piece of cream paper with a narrow brown edge](../../images/gallery/paper.webp)](stretch-the-paper.md) | [![A soft blue disc on cream paper](../../images/gallery/wash.webp)](lay-a-wash.md) | [![A wet blue stroke above a drier olive one that breaks into flecks](../../images/gallery/brush-stroke.webp)](pull-a-brush.md) |
| **[Mix two pigments](mix-two-pigments.md)** | **[Take up the pen](take-up-the-pen.md)** | **[Letter a name](letter-a-name.md)** |
| [![Two panels, each with a blue disc overlapping a yellow-ochre one](../../images/gallery/pigments.webp)](mix-two-pigments.md) | [![A dark ink spiral of three turns](../../images/gallery/nib-line.webp)](take-up-the-pen.md) | [![The name Ambleside written by hand along a gentle wave](../../images/gallery/lettering.webp)](letter-a-name.md) |
| **[Compose the painting](compose-the-painting.md)** | **[Then the first map](../first-map.md)** |  |
| [![A blue disc with the name Keswick across it and a sienna stroke curving under it](../../images/gallery/composition.webp)](compose-the-painting.md) | [![A hand-painted map of Ambleside and Rydal Water with a maroon route](../../images/gallery/route-map.webp)](../first-map.md) |  |

Every page follows the same pattern. First the picture. Then the command that paints
it, the code, and what to notice in the result. Last, a grid: the same picture painted
many times by a `for` loop that changes one thing at a time, so you can see what each
number does.

## Before you begin

You need Python 3.13 or later and [uv](https://docs.astral.sh/uv/). Fetch the repository
and let uv make its one virtual environment:

```console
$ git clone https://github.com/findlaywebb/pyntpot
$ cd pyntpot
$ uv sync
```

Run every command in this tutorial from the repository's top directory. Each script
takes the directory to write into, makes it if it is missing, and writes its picture
there. Everything is seeded, so you get the same pixels as the pictures on these pages.

One script, `examples/tutorial_grids.py`, paints all the grids. It takes a `--figure`
for the page (`paper`, `wash`, `brush`, `pigments`, `nib`, `lettering` or `composition`)
and writes `grid-<figure>.png`. Each page quotes the loop of its grid and leaves out the
helpers. `_layout` finds the cells. `_labels` letters the names round them. `_letter`
paints a name's nib plate twice as large and brings it down, so that the letters stay
crisp.

Next: [Stretch the paper](stretch-the-paper.md), the paper every later page paints on.
