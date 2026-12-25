# 0093 — A theme chooses the pin at the end of a leader

Status: accepted

Issue: #149. It amends ADR 0067: the open ring facing its leader is the default of a field.
`LetteringStyle` gains five fields. No pixel moves.

## Context

A leader ends in the open ring of ADR 0067, sized from the type and turned so its gap faces
the leader. That ADR left the icon and its turn to one place in code and to this issue.

## Decision

1. Five fields on `LetteringStyle`, set under `lettering` in a theme:

   | Field | Default | Sets |
   |---|---|---|
   | `pin_icon` | `open_ring` | `open_ring`, `closed_ring`, `dot`, `cross`, `flag` or `none` |
   | `pin_turns` | `true` | whether the icon turns to face its leader |
   | `pin_angle_deg` | 0 | which way it faces when it does not, y down, as `label_pen_angle_deg` |
   | `pin_size_mult` | 1 | the size, over the ring's own radius (0.14 of the type, 2.2 px at least) |
   | `pin_gap_mult` | 1 | the open ring's gap, over the gap ADR 0067 fits to the pens |

   The size and the gap are multipliers because today's look is no fixed number of pixels:
   both follow the type size and the pens.
2. Each icon faces with one side, and the leader meets each where the icon stays readable:

   | Icon | Faces with | The leader ends |
   |---|---|---|
   | `open_ring` | its gap | at the centre, through the gap; at the ring if it does not come through |
   | `closed_ring` | nothing | at the ring, so the ring does not fill to a dot (issue #130) |
   | `dot` | nothing | at the centre, under the ink |
   | `cross` | the space between two arms | at the arms' reach |
   | `flag` | its staff | at the foot of the staff |
   | `none` | nothing | at the place |

3. A flag never leans. Turned like a ring it would lie on its side, so the way it faces only
   chooses the side its cloth flies to: away from the leader.
4. A cross's arms are half as long again as the ring's radius, and a dot is six tenths of
   it. At the ring's own size the pen fills a cross to a blot and a dot outweighs its name.
5. A closed ring starts where its leader meets it and runs one side past its start. The nib
   draws a stroke in at its ends, so a ring that only met itself shows a nick.
6. One pin serves places, landmarks and the caller's notes.
7. `maps.lettering_pins` draws the icons. The leader is drawn first and only cut short, so a
   new icon moves no letter and bends no leader. The fields are in
   `DIGEST_OMITS_AT_DEFAULT`; a changed one moves `lettering_digest` and no base plate.
8. A size that is not above 0, a gap below 0 and an angle outside -360 to 360 are refused
   when the theme loads.

`LetteringStyle` moves to `maps.lettering_style`, because `style_groups.py` was at its line
budget. It is still exported from `pyntpot.maps`.

## Rejected

- **A `lettering.pin` sub-table**: no style group has one, and five fields that start `pin_`
  merge one by one over a base theme just as well.
- **A pin per kind of name**: nothing asks for it yet, and it would multiply the fields.
- **Dropping the leader with `none`**: a name set away from its place still needs the line.

## Consequences

- The label placer does not know the pin's size. A pin several times the default can touch
  its own name or a neighbour's.
- A leader cut at an icon's edge is a different stroke to the nib, which draws each mark's
  bristles from its points, so its weight can differ from the same leader run whole. Over
  60 leaders the spread of weights is the same cut or whole.
- Every icon was looked at on the Oxford card at 720 px, enlarged three times.
