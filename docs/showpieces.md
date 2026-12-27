# Showpieces

Ten finished pictures: four works of art, two of design and four that show data. Each is painted by one script in `examples/`, from pyntpot's public names, and you can copy the script and change it.

Paint any of them at full size, about 1,500 to 2,200 pixels wide, with an output directory:

```bash
uv run python examples/koi.py out/
```

Each takes under a minute. `--size` sets another width. A small one is a quick proof and not the same picture, because the grain of the paper and the wobble of an edge are measured in pixels.

The scripts share `painting_kit.py`, which holds the page and a few ways to make an array to paint with. Keep it beside a script you copy. The pictures that show data read the files in [`examples/data/`](https://github.com/findlaywebb/pyntpot/tree/main/examples/data), where each source and its licence is named.

## Koi

![A pond seen from above: five koi in white, orange, black and gold turning among green lily pads, with a pink water lily, rings on dark jade water and a shadow under each fish](images/showpieces/koi.webp)

*Painted by `examples/koi.py`.*

A koi's markings are bleeds, not edges. Each patch is a few touches of the brush on a wet fish, and `charge` lets them run until the paint is too thin to go further. The white is bare paper, and the pond is washed round it. The rings on the water are candle wax: `resist` with a `grip` of about a half keeps only the high places of the paper dry, so the rings come out broken. `salt` makes the pale stars in the water.

## Agate

![A slice of agate: a brown and orange rind, then some fifty thin bands of cream, blue and white following its outline inward to a grey hollow of angular crystals](images/showpieces/agate.webp)

*Painted by `examples/agate.py`.*

The stone is one raster of labels, a whole number for each band and each face of a crystal. `wash_cells` paints them all in one call, each with a pooled edge of its own.

## Murmuration

![Thousands of small dark birds in a twisting ribbon over a marsh at dusk, the sky running from green-blue through rose to gold, with reeds in the foreground](images/showpieces/murmuration.webp)

*Painted by `examples/murmuration.py`.*

The flock is a ribbon that twists, and each of its fourteen thousand birds is one short stroke of the pen. `ink_lines` inks them together, so a crowd of birds is as dark as one heavy stroke and no darker. The sky is four washes, each graded by an array you pass as the `body` of `wash`.

## Dahlia

![A pink dahlia with 233 pointed petals in crossing spirals, on a green stem with three toothed and veined leaves, lettered Dahlia](images/showpieces/dahlia.webp)

*Painted by `examples/dahlia.py`.*

Petal `n` opens 137.5 degrees round from the one before it, and the spirals follow from that. `wash_cells` paints the petals, and two arrays shade them: one dark where a petal goes under the next, one for its veins. A second colour is charged into the leaves while they are wet.

## Alphabet

![The twenty-six capitals in rows of five, each painted a different way with the name of the technique under it: flat wash, graded, charged, mosaic, hatched, salt, masking fluid, wax, spatter, blooms and sixteen more, and the words Twenty-six ways to paint a letter](images/showpieces/alphabet.webp)

*Painted by `examples/alphabet.py`.*

`Hand.cover` fills a letter as a mask, and a mask is all that a wash, a hatching or a glow needs. Each letter is one short function in the script, so this is the place to look for how to do one thing.

## Skye poster

![A poster in flat shapes: a cream sun in rings of gold, orange, rose and violet over dark layered mountains, the same rings broken by waves in the sea below, a small sailing boat, and SKYE in large letters that turn from rose to blue](images/showpieces/skye-poster.webp)

*Painted by `examples/skye_poster.py`.*

The hills are the Cuillin as they stand from the pier at Elgol, worked out from radar heights in seven bands of distance and drawn twice as steep. Sky, hills, sea and boat are one call of `wash_cells`. The title is a wash inside `Hand.cover`, graded down the letters. The sun is where the design wanted it.

## Star chart

![A round chart of the northern sky in dark indigo: thousands of cream dots of different sizes, some orange, joined into constellations, the Milky Way as a violet band across it, star names in small cream letters and the months round the rim](images/showpieces/star-chart.webp)

*Painted by `examples/star_chart.py`.*

The pole is in the middle, and a month stands beside the stars that are due south at midnight halfway through it. The 3,856 stars are kept white with `resist` before the night is washed over them, and the wash is thin where the Milky Way is. Each name is written along the circle its star turns on, set about its middle with `align="middle"`.

## Prelude in C

![Five coloured bands flowing from left to right, grey-blue at the bottom and rose at the top, rising and falling as notes do and darker in places, crossed by thin pen lines that join the notes, with bar numbers below and the octaves of C marked at the left](images/showpieces/prelude.webp)

*Painted by `examples/prelude.py`.*

Every note of Bach's prelude, BWV 846. In all but the last three bars it is five voices, and each is a band as high as its note. A band is dark where its note is a semitone or a tone from another in the same bar, in any octave, so you can see the harmony tighten and let go. That strength is an array, passed as the `body` of `wash`. In bars 33 and 34, which run through more notes, the bands follow the two lowest notes and the lowest, middle and highest of the run above.

## The dark hours

![A chart of a year, months across and the hours from noon to noon down: gold day at the top and bottom, and a dark blue night across the middle that is wide in winter and narrow in June, with pale upright bars of moonlight each month and two steps where the clocks change](images/showpieces/dark-hours.webp)

*Painted by `examples/dark_hours.py`.*

How dark every quarter hour of 2027 is at Ambleside, worked out from the heights of the Sun and the Moon. Four pigments are laid, each as strong as an array says: ochre for day, rose for the Sun near the horizon, ultramarine for twilight and indigo for the night, which is full when the Sun is eighteen degrees down. In the script, `sky_positions.py` holds the formulas; they agree with published sunrises and sunsets to a few minutes.

## Hachures

![A mountain drawn in short dark pen strokes that run downhill over a pale green ground, thick and close on the steep shaded sides, with a blue lake and the names Yr Wyddfa, Garnedd Ugain, Crib Goch, Glyder Fawr and Llyn Llydaw](images/showpieces/hachures.webp)

*Painted by `examples/hachures.py`.*

Maps showed hills this way before contours. `hatch` takes two arrays from the heights of Yr Wyddfa: how steep the ground is and how far it faces from the light, which sets how close the strokes stand, and the way the ground falls, which they follow. `ink_lines` tapers each stroke toward its foot.

## Where to go next

- [Paint your own shapes](how-to/paint-your-own-shapes.md) starts from an outline of your own.
- [`pyntpot.ink`](reference/ink.md) and [`pyntpot.letters`](reference/letters.md) describe every function named here.
