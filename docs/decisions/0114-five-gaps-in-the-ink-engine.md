# 0114 — Five gaps in the ink engine

Status: accepted

Issues: #276, #279, #280, #281, #282. Follows spec 031. Amends 0068: `Sheet` gains `damp` and `scale`.

## Context

The ten showpieces of spec 026 worked round what `ink` lacked. They changed a sheet's `wet` field in
place to dry it, which paled every wash; they multiplied every length by their size over the size they
were designed at, which could not reach the blurs in `soften` or the paper's own noise; and a fluid
pass failed on a plate under 32 pixels a side.

## Decision

- **The rule for lengths.** *Handed a sheet, positions and arrays are render pixels, lengths are full-size,
  and the function multiplies them by `sheet.scale`. With no sheet, work at full size, then multiply the
  points by the scale.* It holds for `wash`, `wash_cells`, `charge`, `salt`, `pastel`, `paper_plate`, `ink_lines` (since 0112) and the sheet itself.
- **A picture is designed at a scale of 1 and proofed under it.** A sheet of another scale holds the full-size sheet's
  fields: the lattices are drawn at the full size, so the generator makes the same draws, and each pixel of the proof is
  the mean of what it covers. They correlate with the print's own fields brought down at over 0.99, grain
  included, and cost less than the full-size sheet.
- **`damp` is read by `soften` alone.** `settle` reads `wet` as it was drawn, so a dry sheet is not a pale one.
- **`fluid_modulate` takes finer cells on a small plate**, so that there are eight a side wherever there are as many pixels.

- **Eight functions make the fields a mark takes.** `filled`, `blurred`, `ramp` and `resized` are the painting kit's own
  arithmetic, to the bit. `edge_distance` is over 0 inside a mask and under 0 outside, `line_distances` gives how far along a line
  and to which side, and `rise_angle` is the angle `hatch` takes. The distances are exact ones and not `chamfer_distance`, which
  the map's washes are pinned to and which stays. They know no sheet, so they are in the plate's own pixels.
- **`Pigment.covers` is a transparency of 0.5 or more.** `nearest` passes over a pigment that covers, a caller's own as well as
  ours, because a drawing's pale fill is a thin wash with the paper showing, and body colour would hide the paper. It takes one
  only from a registry where every pigment covers.
- **Six body colours join the registry**, after the ten tubes: `chinese_white`, `lead_white`, `titanium_white`, `naples_yellow`,
  `blue_verditer` and `potters_pink`. They are in no exported table, so `PAINTERS_PIGMENTS` keeps its ten. Their Colour Index codes were checked
  against the Color of Art Pigment Database (artiscreation.com) on 2026-12-27; their colours and transparencies are chosen by eye, as no source
  gives them. The pigment sheet leaves them out unless they are named, and lays them on indigo, because pale paint on cream paper shows nothing.

- **A toned paper is a `PaperStyle`.** `paper_pulp` shows flecks, blotches and fibres, and `paper_edge="aged"` is an old sheet's edge: tan in
  patches, more at some corners and where it was held, with a rim rubbed paler in places. Toward tan is darker on a cream sheet and paler on a dark one, so
  one edge does for both. An even vignette reads as a photo filter at full size. Both are off unless asked for. `PAPERS` names six: `buff`, `brown`, `blue_grey`, `night`, `black` and `cyanotype`. The pulp has a generator of its own, so no
  field drawn after it moves. `Sheet.noise` takes a generator, which is how a mark draws a field at the sheet's scale without moving the sheet's own.

- **Pastel is a thickness of powder, and the share it hides is `1 - exp(-thickness)`.** `pastel(cover, sheet, *, pressure, rub, rub_angle, seed)`. The
  thickness's logarithm follows the tooth, the powder's own specks, lumps of 14 pixels and the felt, so a tone has one hump of thin dust and a long tail
  of full grains. A threshold on the tooth, the first attempt, came out in two values like a stencil. A finger's smear is an average along one line that is
  pressed into the hollows and misses in places. Dust has no argument: a pastel without it is the stencil again.
  A pigment that covers hides far more of the paper than its density says, so the density handed back is that share to the power 2.2, fitted to the body
  colours; without it the paper was grey between the grains.

## Alternatives

- **A length in pixels, multiplied by the caller.** What the showpieces do. It cannot reach a length the caller is not asked for.
- **Drawing a proof's fields at its own size.** Every blotch falls elsewhere, and so does every field drawn after.
- **Even-odd holes in `filled`**, as issue #282 sketched. Two petals that overlap would cut each other, so shapes are a union and `holes`
  are named.
- **`damp` and `scale` on `WashOptions`.** They are true of the paper and the picture, and a second mark on the sheet would have to be told again.

## Consequences

- **Breaking for a theme or a palette that already uses one of the six names.** A theme's own pigment or alias, a palette's alias, and a `.gpl`
  swatch that reads as one ("Titanium White") are refused, as for any built-in name, with a message that says what to write instead. The names
  are the tubes' own, so a prefix to dodge the clash was not worth its cost to every script.
- No golden, docs image or pinned hash of a picture moves. The hash of `PaperStyle`'s own field list does, for the new field; no style's digest moves.
- The gallery's first ten pictures take `filled`, `blurred`, `ramp` and `resized` from `ink`, and the kit keeps its own four for the pictures
  that import them from it. `depth` stays in the kit, since its coarser steps are what the pictures are pinned to. `Page.blank` takes `damp` as
  the sheet does; what the ten multiply the wet field by is `wet_share`.
- **`charge`, `salt` and blooms are not the same on a proof.** The grid `charge` runs on is set by its reach in render
  pixels, so its fingers fall elsewhere and a drop covers less, down to little over half at a fifth of the size.
  Salt and blooms keep their number and size and not their places. The docstrings say so.
- `w / scale` and `h / scale` should be whole. They are rounded, and a proof that rounds to another full size is on another sheet.
