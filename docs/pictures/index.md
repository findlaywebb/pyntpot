<!-- Generated from examples/pictures/*.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Gallery

Finished pictures, all painted by pyntpot. Each leads to a larger one and to how it was painted.

## [Astronomy](astronomy.md)

[![Jupiter's four moons, 1610](astronomy/thumbnails/four-moons.webp "Jupiter's four moons, 1610")](astronomy.md#jupiters-four-moons-1610)
[![Spots upon the Sun](astronomy/thumbnails/butterflies.webp "Spots upon the Sun")](astronomy.md#spots-upon-the-sun)
[![The gaps in the belt of asteroids](astronomy/thumbnails/asteroid-gaps.webp "The gaps in the belt of asteroids")](astronomy.md#the-gaps-in-the-belt-of-asteroids)
[![The dark lines in the light of the Sun](astronomy/thumbnails/solar-spectrum.webp "The dark lines in the light of the Sun")](astronomy.md#the-dark-lines-in-the-light-of-the-sun)
[![Stars known to have planets](astronomy/thumbnails/planet-hosts.webp "Stars known to have planets")](astronomy.md#stars-known-to-have-planets)

[Jupiter's four moons, 1610](astronomy.md#jupiters-four-moons-1610), [Spots upon the Sun](astronomy.md#spots-upon-the-sun), [The gaps in the belt of asteroids](astronomy.md#the-gaps-in-the-belt-of-asteroids), [The dark lines in the light of the Sun](astronomy.md#the-dark-lines-in-the-light-of-the-sun), [Stars known to have planets](astronomy.md#stars-known-to-have-planets).

## [Showpieces](showpieces.md)

[![Koi](showpieces/thumbnails/koi.webp "Koi")](showpieces.md#koi)
[![Agate](showpieces/thumbnails/agate.webp "Agate")](showpieces.md#agate)
[![Murmuration](showpieces/thumbnails/murmuration.webp "Murmuration")](showpieces.md#murmuration)
[![Dahlia](showpieces/thumbnails/dahlia.webp "Dahlia")](showpieces.md#dahlia)
[![Alphabet](showpieces/thumbnails/alphabet.webp "Alphabet")](showpieces.md#alphabet)
[![Skye poster](showpieces/thumbnails/skye-poster.webp "Skye poster")](showpieces.md#skye-poster)
[![Star chart](showpieces/thumbnails/star-chart.webp "Star chart")](showpieces.md#star-chart)
[![Prelude in C](showpieces/thumbnails/prelude.webp "Prelude in C")](showpieces.md#prelude-in-c)
[![The dark hours](showpieces/thumbnails/dark-hours.webp "The dark hours")](showpieces.md#the-dark-hours)
[![Hachures](showpieces/thumbnails/hachures.webp "Hachures")](showpieces.md#hachures)

[Koi](showpieces.md#koi), [Agate](showpieces.md#agate), [Murmuration](showpieces.md#murmuration), [Dahlia](showpieces.md#dahlia), [Alphabet](showpieces.md#alphabet), [Skye poster](showpieces.md#skye-poster), [Star chart](showpieces.md#star-chart), [Prelude in C](showpieces.md#prelude-in-c), [The dark hours](showpieces.md#the-dark-hours), [Hachures](showpieces.md#hachures).

## Paint one yourself

Each picture is one script in `examples/pictures/`, written with pyntpot's public names, so you can copy it and change it. Give it an output directory:

```bash
uv run python examples/pictures/four_moons.py out/
```

Most take under a minute. `--size` sets another width. A small one is a quick proof and not the same picture, because the grain of the paper and the wobble of an edge are measured in pixels.

The scripts share `painting_kit.py`, which holds the page and a few ways to make an array to paint with. Keep it beside a script you copy. A picture that shows data reads it from [`examples/pictures/data/`](https://github.com/findlaywebb/pyntpot/tree/main/examples/pictures/data), and its page names the source and the licence.

- [Paint your own shapes](../how-to/paint-your-own-shapes.md) starts from an outline of your own.
- [`pyntpot.ink`](../reference/ink.md) and [`pyntpot.letters`](../reference/letters.md) describe every function the pages name.
- [The pictures in these docs](../gallery.md) are the smaller ones that the tutorials, the guides and the reference show.
