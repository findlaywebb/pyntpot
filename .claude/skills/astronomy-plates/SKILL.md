---
name: astronomy-plates
description: Use when painting the sky from data - the Moon, planets, stars, nebulae, eclipses, comets, orbits, spectra - as an observer at the eyepiece or an engraver of the time would have drawn it. Triggers include "draw Saturn", "moon phases", "star map", "Hertzsprung-Russell diagram", "orbits of the planets", "after Trouvelot", "Galileo's moons", "white on black paper", "chalk on dark paper", "gouache". This is science and not astrology - no zodiac, no figures drawn round the constellations.
---

# astronomy-plates

Load `paint-a-picture` first. A diagram with axes also wants `period-data-graphics`.

## The one principle

**On dark paper you paint the light, and every pale speck is a claim.** A fleck of spatter that would be charm on cream is, here, a star that does not exist.

## The three kinds

| Kind | Ground | Made of | After |
| --- | --- | --- | --- |
| A drawing at the eyepiece | Night, blue-grey or black paper | White laid thin over pencil; chalk; a circle for the field | Trouvelot, Lord Rosse |
| A wash study | Cream | Sepia and grey; rich dark at the terminator; a hard limb | Galileo 1610, Nasmyth |
| A plate or a diagram | Cream, ruled | Dots, orbits, axes, engraver's letters | Fraunhofer 1814, Maunder |

## A ball, and what falls on it

**Edged steps, not a ramp.** A smooth fade reads as an airbrush, on a globe as on an egg. Where each step goes, and the numbers for a planet, a corona and a chart's fine lines: [reference/globes-and-skies.md](reference/globes-and-skies.md).

- A planet is two steps of wash, then strokes along its belts, some with dry ends.
- A lit Moon is three washes and a black shadow, each laid flat where the light falls under a level, and bare paper for the rest.
- Steepen the slopes for the shading and never for the shadows: a shadow's length is a measurement.

## Light on dark

- The paper is one of `pyntpot.ink.PAPERS`: `night`, `black`, `blue_grey`, `brown`, `buff` or `cyanotype`. A `paper_hex` alone looks like a screen.
- The steps are in `docs/how-to/paint-light-on-dark-paper.md`, but spatter no stars. How strong, how hard pressed and which white: [reference/body-colour.md](reference/body-colour.md).
- Give each `pyntpot.ink.PigmentLayer` its pigment's `transparency`, or white on dark paper vanishes.
- A nebula or a moon is chalk, `pyntpot.ink.pastel`, and its light is drawn in `pressure`: more of the paper's tooth covered, not a whiter film. Rubbed colour goes first, unrubbed over it; one `rub_angle` a mark, one `seed` a colour. Dark lanes are bare paper. A shape drawn in density instead looks airbrushed.
- White lettering is `pyntpot.letters.inscribe` with a `pyntpot.letters.InkingStyle` in a pale `ink`, some `grain`, and a `wander` of about 0.6.

## Stars

- Size goes with light, on a scale you state; the brightest show that they were touched on, not plotted. Colour is from the colour index, held back.
- Real glow is small: a rub of chalk at a `pressure` of about 0.3, and only round the brightest.

## True to the sky

- Say the limit of what is shown, and which way is up. A naked-eye chart has north up and east to the **left**; most telescopes of the time turned it over.
- Dates and times are UT, and the calendar is named where it matters: Galileo's nights are Gregorian.
- Positions come from an ephemeris or a catalogue file, never from memory. A row is not always a star, and where a query stops is no gap in the sky: JPL's main belt ends at 3.200 au by definition.
- An ephemeris is what the sky did; an observer's sketch is what they saw. Draw the two differently.
- A note in the margin is a claim: test each against the data before it is lettered. Check how finely a spectrum was sampled before you trust a line in it.

## Worked examples

`scripts/pleiades.py OUT`: eleven stars down to the 6th magnitude, white and chalk on night paper, 640 pixels wide in about three seconds. Weak points: the chalk is thickest where two stars are close, and the names outshine the faint ones. In the gallery:
- `examples/pictures/butterflies.py`: 27,885 dabs that are the data, in two calls of `ink_lines`, and a Sun in `pyntpot.ink.stipple`. `examples/pictures/asteroid_gaps.py`: 30,000 dots inked patch by patch, so that the ink runs low by patches.
- `examples/pictures/moon_quarter.py`: a lit ball in brown wash. `examples/pictures/milky_way.py` and `examples/pictures/eclipse_1878.py`: chalk on dark paper. `examples/pictures/saturn_years.py`: thirty globes, a coat at a time.
- `examples/pictures/four_moons.py`: a thread whose width is how near the moon was, and beside it what Galileo noted each night.

## Gotchas

- **"+3.1" in a cursive hand read as "-3.1".** Write 3.1 N. or S.
- **A moon that moves east is passing behind its planet**, and not before it.
- **The half-tone washes of a crescent, let onto the night side, turned its earthlight orange.** Keep them off it.
- **Spatter for texture put 26 false stars on the Pleiades.** Texture on dark paper goes darker, or stays out of the field.
- **A name set to the right of one star covered the next.** Place the labels of a cluster by hand.
- **A Moon whose night side was as bright as paper, ruled in dashes, was a map and not a ball.** Lit side bare, night sunk in a dark wash, crisp black shadows only at the terminator, a single touch of white for each peak beyond it.
