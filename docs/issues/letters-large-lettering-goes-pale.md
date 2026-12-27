# Large lettering goes pale, with dark joins
GitHub issue: [#285](https://github.com/findlaywebb/pyntpot/issues/285)

A name written far larger than the default 20 pixels loses its ink. The nib widens with the type
size, the ink it lays spreads over the wider stroke, and at 300 pixels the strokes are
see-through, with a dark patch wherever two of them cross or join.

- Seen: "Rydal" at a `label_pen_width_px` of 3 is solid at 40 and 90 pixels, uneven at 190, and pale
  with dark joins at 300.
- Found while painting the titles of `examples/pictures/alphabet.py` and `examples/pictures/skye_poster.py` for spec
  026. Both fill their titles with `Hand.cover` and a wash instead, which is the way round it.
- A fix would keep the density in the middle of a stroke as the nib widens. It must leave names at
  the sizes maps use unchanged, byte for byte.
