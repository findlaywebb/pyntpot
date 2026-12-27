<!-- Generated from examples/pictures/data-by-hand.toml. Edit that and not this, then run: PYTHONPATH=tests uv run python tests/golden/make_pictures.py -->

# Data by hand

Charts as they were drawn before there were machines to draw them: ruled in pen, tinted by brush and lettered by hand. The numbers are real, and each picture says where they come from.

## The price of wheat, and wages, 1565 to 1821

![An engraved chart on old folded paper. Fifty-two yellow bars, shaded with ruled lines, give the price of wheat from 1565 to 1821 and climb steeply after 1790. Below them a red line of wages rises slowly over a blue wash, and twelve tinted boxes along the top give the reigns.](data-by-hand/wheat-and-wages.webp)

*Painted by `examples/pictures/wheat_and_wages.py`.*

After William Playfair, 1821. Every tone in the bars is a line ruled with `ink_lines` and a `Pen` that comes to a point. No two bars are ruled alike, and the lines stop short of the wages in one and run over them in the next. The colour is `wash` on a `misfit` of each shape, on a dry sheet so that its edge dries crisp; two or three neighbouring bars at a time have a thinner yellow. The red is one pull of a small brush, laid a little above the engraved line. The copper has left its mark in the paper, and the sheet has been folded once and has set off on itself.

**Data.** The price of a quarter of wheat in shillings and the week's wages of a good mechanic, as transcribed in the HistData package from Playfair's plate of 1821. He gives no wages after 1810. The figures are facts from a work long out of copyright.
