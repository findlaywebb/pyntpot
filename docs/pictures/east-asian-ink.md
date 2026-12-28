<!-- Generated from examples/pictures/east-asian-ink.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# East Asian ink

<p class="on-github" data-search-exclude>Reading this on GitHub? The same page is on <a href="https://findlaywebb.github.io/pyntpot/pictures/east-asian-ink/">the documentation site</a>, with search and a menu.</p>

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

## Enso

![One circle in black ink on an empty cream sheet, drawn clockwise in a single stroke from a full, round start at the foot, streaked with bare paper from the top on and gone before the ring closes; a small red seal low on the right](east-asian-ink/enso.webp)

*Painted by `examples/pictures/enso.py`.*

A circle in one stroke and one breath, as Zen monks have long painted it. It is an exercise and after no one painter; the dry end was studied beside calligraphy by Ikkyu Sojun and Yueshan Daozong in the Cleveland Museum of Art.
`BrushStroke` draws all of it at once: a brush about 300 pixels wide, dipped once, whose hairs run dry one by one.
Thirty-two were painted from thirty-two seeds and this is number 26. It was chosen because its ink gives out before the ring can close, and the opening breathes. None was corrected.
The paper is `xuan`, raw and absorbent. Where the brush was full, the edge of the stroke was given to `WetWash` and feathered into the sheet; where it was dry no water was laid, so each hair stays sharp. The seal is a mountain, and no one's.

## Bamboo in wind, after Wen Tong and Zheng Xie

![A tall hanging scroll, mostly bare paper: a thick dark bamboo leaning out of the left side, a bowed one rising near the middle, a thin pale one behind it, and sprays of black and grey leaves all blown to the right](east-asian-ink/bamboo-in-wind.webp)

*Painted by `examples/pictures/bamboo_in_wind.py`.*

After the manner of ink bamboo that Wen Tong began in the 1000s and Zheng Xie carried on in the 1700s, and not after any one of their scrolls. It was painted beside Puming's *Bamboo in the Wind*, of the 1300s, in the Cleveland Museum of Art (1953.246).
A stem is a stroke to each joint, and the brush is filled again only at every second or third, so the tone falls and comes back. A leaf is one stroke, pressed and lifted: it leaves its twig the way the twig grows, and then the wind takes it.
Near leaves are black and far ones grey, in the same ink. One stem is broken off by the edge of the paper.
The paper is `xuan`, raw and absorbent. Where a stroke was full its edge was given to `WetWash` and feathered into the sheet, the grey strokes first and the black ones apart from them; the dry ones brought no water and stayed sharp. The seal is a leaf, and no one's.

## Orchid, plum and chrysanthemum, three album leaves

![Three cream album leaves side by side in black and grey ink: an orchid with long crossing leaves and pale flowers, a plum bough, pale above and dark below, with black moss and small outlined flowers, and two chrysanthemums with outlined petals over soft dark leaves](east-asian-ink/flower-album.webp)

*Painted by `examples/pictures/flower_album.py`.*

Two ways to paint a flower, side by side: boneless, where one wet stroke is the whole petal or leaf, and in outline, where a line goes round it and the paper is the petal.
The orchid is boneless throughout, in the general manner of scholars' orchids, and has no ground drawn under it.
The plum is after Wang Shishen's *Plum Blossoms*, probably of 1739 (1985.366): a boneless bough, black moss along its upper edge, flowers in line. The bough's brush was loaded with ink on one side only, `Dip(edge=)`, so each length goes from pale to dark across. The chrysanthemum is after the petals in Chen Hongshou's *Paintings after Ancient Masters*, of the first half of the 1600s (1979.27.2.17), set over boneless leaves. Both are in the Cleveland Museum of Art. The arrangements are ours.
The orchid and the leaves of the chrysanthemum were soaked into raw `xuan` paper with `WetWash`. Their petals and lobes stand a few pixels apart, so the ink creeps into the gap from both sides and leaves a pale line. The seals are a leaf and a mountain, and no one's.
