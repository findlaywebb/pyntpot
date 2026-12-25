# Paint a watercolour

You paint seven small pictures, one after another, each with a short script. You
stretch paper, lay a wash on it, pull a brush and a pen across it, mix two pigments,
write a name by hand and put it all together in one painting. The engine makes every
mark, and you can read how in the script.

Each page uses only what the pages before it taught you, so take them in order:

- [Stretch the paper](stretch-the-paper.md)
- [Lay a wash](lay-a-wash.md)
- [Pull a brush](pull-a-brush.md)
- [Mix two pigments](mix-two-pigments.md)
- [Take up the pen](take-up-the-pen.md)
- [Letter a name](letter-a-name.md)
- [Compose the painting](compose-the-painting.md)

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
