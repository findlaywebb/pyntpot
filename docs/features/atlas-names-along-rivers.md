# Letter a river's name along it

GitHub issue: [#292](https://github.com/findlaywebb/pyntpot/issues/292)

**What exists today.** `atlas.Rivers` draws the rivers of a map, each as wide as the length of river above it, and
`atlas.rivers` finds one by name with its lines. `atlas.Names` letters seas, ranges, deserts and countries, each along a
line of its own or where it is roomiest, and not rivers: asked for one, it is refused as a name that is not in the set. A name
is put along a river by hand, as a `letters.Setting` on a path beside it.

**What the feature would add.** `Names(on, "rivers")`, and a river by name, lettered as an atlas letters it.

- The name stands beside the river and not on it, on the side with more room, and follows its larger bends. Small bends are
  smoothed out of the line the letters stand on, or the letters crowd and turn over.
- It is in the italic, as other names of water are, and its size goes by how much river is above the place, as the line's
  width does.
- A long river has its name again further down, about once in the length of the short side of the map.
- It keeps off the other names, the cities and the other rivers, and it reads from left to right.
- One that has no room is told of in the log, as others are.

**What is there to build on.** `name_setting.along_line` sets a word on one bend of a longer line and tries it to either side
and along; a river wants the same with the line itself never under the letters. `RiverCourse.above_km` gives the size. The
width of the river at the place, which `Rivers` works out, is what the letters have to stand clear of, so the two parts have
to agree on it.

**Open question** (for the maintainer). Is a river's name wanted by default with `Rivers`, or only when `Names` asks for it?

An outcome its spec could adopt: on a map of Africa the Nile, the Congo, the Niger and the Zambezi are each lettered once at
least, no letter touches a river, and each name reads from left to right.
