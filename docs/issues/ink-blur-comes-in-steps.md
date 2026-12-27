# A blur's width comes in steps, and none is under 1.41 pixels
GitHub issue: [#289](https://github.com/findlaywebb/pyntpot/issues/289)

`pyntpot.ink.noise.blur` runs three box passes, and a box is a whole number of cells across. A width
asked for is rounded to the nearest box, and anything from 0.4 up to about 1.58 is given the least
one, whose standard deviation is 1.41 cells.

- Seen: 0.5, 1.0 and 1.5 all give the same field. Found while tuning the wet wash of spec 027.
- It matters most on a small sheet. A softness of 1.6 pixels at full size is asked for as 0.8 at half
  scale and comes out as 1.41, so a proof is softer than the finished picture.
- A fix would give the box's two end cells a share, so that every width is met. That moves nearly
  every painted pixel by a little, so all the goldens would be pinned again: it wants a change of its
  own.
