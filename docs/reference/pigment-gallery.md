# Pigment gallery

Every pigment of the registry painted, so a colour can be chosen by eye and not by hex. `PIGMENT_REGISTRY` from `pyntpot.ink` holds the fifteen a map names by role, the ten a painter names by tube, six body colours and the five of Chinese and Japanese ink painting. This page shows each as washes, then how six pairs glaze and what the bundled palettes name. For the tables of every key, see [Pigments](pigments.md).

Every figure is painted on `paper_plate` paper. A wash is the pigment at a density of 0.3, 0.6 or 0.9, but for the body colours, and is glazed by Kubelka-Munk at the pigment's own transparency, so a pigment that covers shows a flatter, duller wash than one that stains. The transparency, and the Colour Index code where the registry records one, are lettered beside each row and repeated in its table. There is no ink bar: the three strengths, glazed, are how the figures show transparency.

## Map pigments

![The fifteen map pigments, one row each: farmland, meadow, orchard, scrub, heath, sand, rock, wetland, built, works, wood, pale, water, relief and rim. Each row holds three washes of the pigment, light to deep from left to right, with its transparency lettered at the right. The land covers are pale greens, tans and greys; wood and water are the deepest.](../images/reference/pigment-gallery-roles.webp)

*Painted by `examples/pigment_gallery.py` (`figure="roles"`), seed 7.* The labels read 0.3, 0.6 and 0.9 across, and the pigment's key down. The right margin letters its transparency. The map's roles are not paint from a tube, so they have no Colour Index code.

| Row | Name | Colour | Transparency | Colour Index |
| --- | --- | --- | --- | --- |
| 1 | `farmland` | `#dfe0b0` | 0.10 | none |
| 2 | `meadow` | `#cfdfae` | 0.09 | none |
| 3 | `orchard` | `#d5dda2` | 0.09 | none |
| 4 | `scrub` | `#c9d5a4` | 0.08 | none |
| 5 | `heath` | `#e0cda2` | 0.14 | none |
| 6 | `sand` | `#ecdfbe` | 0.16 | none |
| 7 | `rock` | `#dcd6c6` | 0.22 | none |
| 8 | `wetland` | `#bfd2cd` | 0.08 | none |
| 9 | `built` | `#ddd3c3` | 0.26 | none |
| 10 | `works` | `#d2cbc0` | 0.28 | none |
| 11 | `wood` | `#a8c286` | 0.05 | none |
| 12 | `pale` | `#d5e0b4` | 0.12 | none |
| 13 | `water` | `#9ec4de` | 0.04 | none |
| 14 | `relief` | `#c9bda4` | 0.30 | none |
| 15 | `rim` | `#c2ad91` | 0.18 | none |

## Painter's pigments

![The ten tube pigments, one row each: ultramarine, cerulean, burnt sienna, raw sienna, yellow ochre, sap green, indigo, perylene maroon, quinacridone rose and Payne's grey. Each row holds three washes, light to deep from left to right, with the transparency and the Colour Index code lettered at the right where there is one.](../images/reference/pigment-gallery-painters.webp)

*Painted by `examples/pigment_gallery.py` (`figure="painters"`), seed 7.* The labels read 0.3, 0.6 and 0.9 across, and the pigment's key down. The right margin letters the transparency, then the Colour Index code; `sap_green`, `indigo` and `paynes_grey` have none.

| Row | Name | Colour | Transparency | Colour Index |
| --- | --- | --- | --- | --- |
| 1 | `ultramarine` | `#2b3d8f` | 0.06 | `PB29` |
| 2 | `cerulean` | `#2a7ab0` | 0.22 | `PB35` |
| 3 | `burnt_sienna` | `#8a3b1c` | 0.20 | `PBr7` |
| 4 | `raw_sienna` | `#b8692a` | 0.18 | `PBr7` |
| 5 | `yellow_ochre` | `#c99a3a` | 0.24 | `PY43` |
| 6 | `sap_green` | `#3f6b2a` | 0.07 | none |
| 7 | `indigo` | `#2c3346` | 0.05 | none |
| 8 | `perylene_maroon` | `#5a1f27` | 0.04 | `PR179` |
| 9 | `quinacridone_rose` | `#b8215e` | 0.05 | `PV19` |
| 10 | `paynes_grey` | `#3b4452` | 0.10 | none |

## Body colours

![The six body colours, one row each: Chinese white, lead white, titanium white, Naples yellow, blue verditer and potter's pink. Each row holds four washes on a dark indigo ground, thin to thick from left to right: a veil, a half tone, a pale tone and nearly the paint's own colour, with the transparency and the Colour Index code lettered at the right.](../images/reference/pigment-gallery-body.webp)

*Painted by `examples/pigment_gallery.py` (`figure="body"`), seed 7.* The labels read 0.05, 0.15, 0.4 and 0.9 across, and the pigment's key down. A pigment with a transparency of 0.5 or more covers (`Pigment.covers`), so it is for light over dark: each wash here lies on full-strength `indigo`. Paint that covers tells when it is very thin, so the densities that suit it are lower than a wash's. `PigmentRegistry.nearest` never chooses one of these, and `pyntpot sheet pigments` leaves them out unless they are named.

| Row | Name | Colour | Transparency | Colour Index |
| --- | --- | --- | --- | --- |
| 1 | `chinese_white` | `#f4f5f2` | 0.80 | `PW4` |
| 2 | `lead_white` | `#f3ecdd` | 0.90 | `PW1` |
| 3 | `titanium_white` | `#fbfaf6` | 0.95 | `PW6` |
| 4 | `naples_yellow` | `#ecd08c` | 0.92 | `PY41` |
| 5 | `blue_verditer` | `#a6cbd9` | 0.92 | `PB30` |
| 6 | `potters_pink` | `#dcaea6` | 0.92 | `PR233` |

The Colour Index codes are the pigments'. The colours and the transparencies are this library's own choice, made by eye: no source gives them.

## Ink and mineral pigments

![The five pigments of ink painting, one row each: pine soot, oil soot, cinnabar, azurite and malachite. Each row holds three washes, light to deep from left to right, with the transparency lettered at the right and the Colour Index code of the two soots. Thin, the pine soot is a bluish grey and the oil soot a brownish one.](../images/reference/pigment-gallery-inks.webp)

*Painted by `examples/pigment_gallery.py` (`figure="inks"`), seed 7.* The labels read 0.3, 0.6 and 0.9 across, and the pigment's key down. All five cover, so no drawing's colour is matched to one. A soot is already most of the way to black at 0.3: `INK_TONES` names five densities that step evenly. The minerals are named as they are dug, and have no Colour Index code.

| Row | Name | Colour | Transparency | Colour Index |
| --- | --- | --- | --- | --- |
| 1 | `pine_soot` | `#23262b` | 0.50 | `PBk6` |
| 2 | `oil_soot` | `#231d19` | 0.50 | `PBk6` |
| 3 | `cinnabar` | `#b5321f` | 0.70 | none |
| 4 | `azurite` | `#2f5c94` | 0.60 | none |
| 5 | `malachite` | `#4a8f72` | 0.65 | none |

## Glaze pairs

![Eighteen pairs of overlapping watercolour discs in three rows of six. Each column is one pair, named on two lines above it: cerulean with yellow ochre, cerulean with burnt sienna, ultramarine with yellow ochre, yellow ochre with indigo, yellow ochre with perylene maroon, and cerulean with quinacridone rose. The top row multiplies the two; the middle row glazes the first over the second and the bottom row the second over the first, and the overlap is plainly a different colour in each row: the pigment laid on top shows more of itself.](../images/reference/pigment-gallery-glazes.webp)

*Painted by `examples/pigment_gallery.py` (`figure="glazes"`), seed 7.* Each column is one pair, the first pigment named on the upper line and the second under it. The rows read multiply, A over B and B over A down, where A is the first of the pair. Multiplying is the same in either order. Glazing is not: the pigment laid on top shows more of itself in the overlap, and these six pairs are chosen because the overlap of A over B is clearly a different colour from B over A (measured, a mean CIE76 colour difference of 9 to 17 between the two rows, where about 3 is the least the eye sees). Multiplying also differs from glazing, by 7 to 17.

| Column | First | Second |
| --- | --- | --- |
| 1 | `cerulean` | `yellow_ochre` |
| 2 | `cerulean` | `burnt_sienna` |
| 3 | `ultramarine` | `yellow_ochre` |
| 4 | `yellow_ochre` | `indigo` |
| 5 | `yellow_ochre` | `perylene_maroon` |
| 6 | `cerulean` | `quinacridone_rose` |

## Palettes

![The plain palette: ten swatches in two rows of five. Each is a wash with its alias lettered above and the pigment it names below: blue is ultramarine, sky cerulean, green sap green, brown burnt sienna, orange raw sienna, ochre yellow ochre, red quinacridone rose, maroon perylene maroon, navy indigo and grey Payne's grey.](../images/reference/palettes.webp)

*Painted by `examples/pigment_gallery.py` (`figure="palettes"`), seed 7.* A palette is a named set of aliases; a theme that sets `palette: plain` writes `sky` where it would write `cerulean`. `Palette.names()` lists the bundled palettes and `Palette.named(name).pigments` maps each alias to the pigment it stands for. Each swatch is a 0.6 wash glazed at that pigment's transparency; an alias bound to a bare hex has no transparency of its own and glazes at `PaperStyle.km_transparency`.

| Palette | Alias | Pigment |
| --- | --- | --- |
| `plain` | `blue` | `ultramarine` |
| `plain` | `sky` | `cerulean` |
| `plain` | `green` | `sap_green` |
| `plain` | `brown` | `burnt_sienna` |
| `plain` | `orange` | `raw_sienna` |
| `plain` | `ochre` | `yellow_ochre` |
| `plain` | `red` | `quinacridone_rose` |
| `plain` | `maroon` | `perylene_maroon` |
| `plain` | `navy` | `indigo` |
| `plain` | `grey` | `paynes_grey` |
