# Globes, skies and diagrams: the numbers

From the gallery's finished pictures, 2,800 to 3,600 px wide. White and chalk are in [body-colour.md](body-colour.md).

## A lit ball

`examples/pictures/moon_quarter.py`, brown washes on cream. The light on the relief is worked out first, and then each wash is laid flat where that light, as a share of the brightest there is, falls under a level:

| Wash | Laid where the light is under | Its outline simplified by |
| --- | --- | --- |
| Palest | 0.36 | 5 px |
| Second | 0.20 | 2.6 px |
| Third | 0.095 | 1.3 px |
| Shadow | 0.03 | 0.8 px |

- The slopes are made 1.8 times as steep for these. The shadows are cast by the true ones.
- `damp` of 0.12 on the sheet. For small shadows 0.12 to 0.2.
- Earthlight is the dark coat let out with water in two edged steps.
- The sky round it is overlapping strokes with round ends, in two coats.

A planet, `examples/pictures/saturn_years.py`: two steps of wash, then strokes along the belts. The dark pad behind each globe varies, and a few have dry ends.

## Chalk and light

| What | Number | Script |
| --- | --- | --- |
| Rubbing that keeps the dark lanes | `rub` 0.4; 0.8 wipes them out | `examples/pictures/milky_way.py` |
| A wing of the corona | Down to half its strength by a third of its length, then about 54 lone strokes, three in four of them faint | `examples/pictures/eclipse_1878.py` |

How hard the chalk is pressed is the brightness of the sky, by equal ratios.

## Ruled diagrams on cream or buff

| What | Number |
| --- | --- |
| Hairlines | `Pen.ruling(1.3)` with a `skip` of 0.08 |
| Crisp bands of colour | `damp` 0.15 to 0.2, `pool` 0.16 |
| Notes in a cursive hand | 37 to 41 px; under 34 they cannot be read |
| White on buff | A thin brown edge round the whites, and round nothing else |

Lay all the lines of one colour in one `pyntpot.ink.ink_lines`: each call builds the sheet's tooth again.
