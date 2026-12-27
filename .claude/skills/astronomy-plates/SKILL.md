---
name: astronomy-plates
description: Use when painting the sky from data - the Moon, planets, stars, nebulae, eclipses, comets, orbits, spectra - as an observer at the eyepiece or an engraver of the time would have drawn it. Triggers include "draw Saturn", "moon phases", "star map", "Hertzsprung-Russell diagram", "orbits of the planets", "after Trouvelot", "Galileo's moons", "white on black paper", "chalk on dark paper", "gouache". This is science and not astrology - no zodiac, no figures drawn round the constellations.
---

# astronomy-plates

Load `paint-a-picture` first. A diagram with axes also wants `period-data-graphics`.

## The one principle

**On dark paper you paint the light, and every pale speck is a claim.** The paper is the darkest thing there. A flake of dust, a fleck of spatter or a grain of paper that would be charm on cream is, here, a star that does not exist.

## The three kinds

| Kind | Ground | Made of | After |
| --- | --- | --- | --- |
| A drawing at the eyepiece | Night, blue-grey or black paper | White laid thin over pencil; chalk; a circle for the field | Trouvelot, Lord Rosse |
| A wash study | Cream | Sepia and grey; rich dark at the terminator; a hard limb | Galileo 1610, Nasmyth |
| A plate or a diagram | Cream, ruled | Dots, orbits, axes, engraver's letters | Fraunhofer 1814, Maunder |

## Light on dark

- The paper is one of `pyntpot.ink.PAPERS`: `night`, `black`, `blue_grey`, `brown`, `buff` or `cyanotype`. A `paper_hex` alone is a flat fill, and looks like a screen.
- `pyntpot.ink.PigmentLayer` has a transparency as its third number, and body colour needs it: without one, white paint on dark paper vanishes. Take it from `pyntpot.ink.pigment`, as `pigment("chinese_white").transparency`.
- Strengths of white, and which white: [reference/body-colour.md](reference/body-colour.md).
- A nebula or a moon is pressure, not wash density: more of the paper's high places covered, not a whiter film. Use a dry mark (`Pen.crayon` or `Pen.pencil` of `pyntpot.ink.Pen`, or `pyntpot.ink.tint` in crayon) and build it up. A pastel stick is coming: `paint-a-picture/reference/still-to-come.md`.
- White lettering is `pyntpot.letters.inscribe` with a `pyntpot.letters.InkingStyle` in a pale `ink`, some `grain`, and a `wander` of about 0.6.

## Stars

- Size goes with light, on a scale you state; the brightest are wide enough to show they were touched on, not plotted. No two are quite round.
- Colour from the colour index, held back: at the eyepiece most stars are white.
- Real glow is small. A veil from `pyntpot.ink.blurred` at about half strength is enough, and only round the brightest.

## True to the sky

- Say which way is up. A naked-eye chart has north up and east to the **left**; most telescopes of the time turned it over. The caption says which.
- Say the limit of what is shown: "to the 6th magnitude".
- Dates and times are UT, and the calendar is named where it matters: Galileo's nights are Gregorian.
- Positions come from an ephemeris or a catalogue file, never from memory. The script reads a file; it fetches nothing.
- An ephemeris is what the sky did; an observer's sketch is what they saw. If both are on the sheet, they are drawn differently.

## Worked example

`scripts/pleiades.py OUT` draws the eleven stars of the cluster down to the 6th magnitude, 640 pixels wide in about five seconds, from the star file the gallery already has. Its weak points: the glow round each star is hardly there, and the names are brighter than some of the stars.

## Gotchas

- **Spatter for texture put 26 false stars on the Pleiades.** It looked better and it was untrue. Texture on dark paper goes darker, or stays out of the field.
- **A name set to the right of one star covered the next.** Labels in a cluster are placed by hand, each on its own side, and checked at 1:1.
- **Catalogues under CC BY-NC cannot be used here**, and some of the convenient ones are. Check before you gather.
