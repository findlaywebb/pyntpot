<!-- Generated from examples/pictures/east-asian-ink.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# East Asian ink

Pictures after the ink painting and the woodblock prints of China and Japan, where a stroke is laid once and the bare paper does as much as the ink.

## Studies of water

![Six album leaves on a pale mount, drawn in ink line on brown silk: ripples like fish scales, a wide river, a breaking wave with clawed foam, a whirlpool, a moon over a nearly empty sea, and a rapid parting round two rocks](east-asian-ink/water-studies.webp)

*Painted by `examples/pictures/water_studies.py`.*

Six waters in line alone, a subject Ma Yuan made his own in an album of about 1222. These leaves copy none of his: the album was not to be seen while they were painted.
The line itself is studied from the stream in *Bamboo and Ducks by a Rushing Stream*, a scroll the Cleveland Museum of Art gives to him (1967.145): grey, trembling, often in pairs, and lifted before it is done.
Every line is a few pulls of a small round brush, laid with `lay_strokes`, and each pull has a pressure, a wetness and a tone of its own.
In the wave and the rapid the tone depends on the place, so one crest and one tongue of water are dark and the rest goes pale. Rocks and mist are not drawn: they are where the lines part or stop.
The seal is a mountain, and no one's.

## Pines in mist, after Hasegawa Tohaku

![A pair of six-fold screens, one above the other: groups of pines in brown-black ink on old buff paper, the near ones dark and bristling, the far ones pale and blurred, and more than half of the panels left empty as mist](east-asian-ink/pines-in-mist.webp)

*Painted by `examples/pictures/pines_in_mist.py`.*

After the pair of screens Hasegawa Tohaku painted about 1595, now in the Tokyo National Museum. The manner is his: dry strokes, damp distance and mist that is only bare paper.
The arrangement of the trees is our own, and so is the seal, a mountain, which is the gallery's and no artist's.
About 17,000 needles are laid as brush strokes, thrown upward off each bough like the teeth of a comb and laid many at a time by `lay_strokes`: a pale layer, a grey one, and black on the two nearest trees alone.
The far trees went down first and were blurred, as on damp paper; the near ones are dry over them.
The mist is a field of noise that says how much of each tree to leave out, so a trunk stops in the air. The right screen is the upper one.

## Fine wind, clear morning, after Hokusai

![A woodblock print of a red mountain with streaks of snow at its top, standing right of centre against a blue sky full of thin scalloped bands of cloud, its foot green and thick with small dark trees](east-asian-ink/clear-morning.webp)

*Painted by `examples/pictures/clear_morning.py`.*

After Katsushika Hokusai's print of about 1830, from memory. The blocks are our own cutting, nothing is copied from a scan, and his title, signature and seal are left out.
It is eight printings from five blocks. Each shape is drawn as a mask, cut in short straight facets by `cut_block`, and printed by `print_block` a hair out of register, each its own way.
The dark top of the sky, the red that fades down the slope and the green that fades up it are `bokashi`: a block wiped by hand before it is printed.
The lines across the sky are the grain of one plank, made by `wood_grain`, and the pale flecks are fibres of the paper that no block reached.
Clouds and snow are not printed at all. They are bare paper.

## Sudden shower at the bridge, after Hiroshige

![A tall woodblock print of people hurrying over an arched timber bridge under umbrellas, straw capes and a mat, through dense slanting rain from a black cloud, with a man poling a raft on the river and a grey bank beyond](east-asian-ink/sudden-shower.webp)

*Painted by `examples/pictures/sudden_shower.py`.*

After Utagawa Hiroshige's print of 1857 of a sudden shower over a bridge in Edo, from memory. The arrangement and the blocks are ours, nothing is copied from a scan, and his title, signature and seals are left out.
The rain is two blocks of long straight lines at two slants, printed last, over everybody.
The cloud is one wipe of black ink whose lower edge wanders. The river is printed twice from one block, wiped both times so that it darkens towards us.
Because the colours are clear, whatever stands in front has to be cut out of every block behind it: `Drawing` in the block print kit does that, line and colour together.
