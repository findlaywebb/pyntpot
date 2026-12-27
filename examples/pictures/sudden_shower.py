"""A shower at the bridge: people running over a timber bridge under a black cloud, in blocks, after Hiroshige.

It is our own cutting and our own arrangement, from memory of his print of 1857 of a sudden shower over a bridge in
Edo; nothing in it is copied from a scan, and it has no cartouche, no signature and no seal, since those would be his.
"""

from pathlib import Path

import numpy as np
from block_print_kit import Drawing, Press, bars, ribbon
from painting_kit import Page, paint_from_command
from shower_figures_kit import Walker, in_a_cape, raft, under_a_mat, under_an_umbrella

from pyntpot.ink import Canvas, Colour, PaperStyle, Sheet, paper_plate

SEED = 57
#: The picture's full size, and the print's edges on it.
W, H = 2040, 2980
LEFT, TOP, RIGHT, BOTTOM = 105, 105, 1935, 2860
#: The blocks, but for the line and the rain.
COLOURS = ("water", "far", "bank", "deck", "timber", "straw", "robe", "wear")


def near(u: np.ndarray | float) -> np.ndarray:
    """The near edge of the bridge's deck, from the left of the print, 0, to the right, 1."""
    u = np.asarray(u, float)
    x = LEFT - 40 + (RIGHT - LEFT + 80) * u
    return np.stack([x, 2325 - 610 * u - 175 * np.sin(np.pi * u)], axis=-1)


def across(u: np.ndarray | float, share: float) -> np.ndarray:
    """A place on the deck: so far along, and so far over from the near edge to the other."""
    u = np.asarray(u, float)
    deep = share * (270 - 130 * u)
    return near(u) + np.stack([0.26 * deep, -deep], axis=-1)


def shore(page: Drawing, rng: np.random.Generator) -> None:
    """The river, and beyond it two depths of trees and roofs that the rain has greyed; the bank runs aslant."""
    x = np.linspace(LEFT - 20, RIGHT + 20, 190)
    foot = 1150 - 0.105 * (x - LEFT)
    page.lay(
        "water", np.concatenate([np.stack([x, foot], 1), [(RIGHT + 20, H), (LEFT - 20, H)]]), line=0
    )
    for colour, tall, broad in (("far", 128, 96.0), ("bank", 74, 58.0)):
        top = np.zeros_like(x)
        at = LEFT - 40.0
        while at < RIGHT + 60:
            wide, high = broad * rng.uniform(0.6, 1.7), tall * rng.uniform(0.45, 1.15)
            top = np.maximum(top, high * np.sqrt(np.clip(1 - ((x - at) / wide) ** 2, 0, 1)))
            at += wide * rng.uniform(0.7, 1.5)
        ragged = top + rng.uniform(-5, 5, len(x))
        page.lay(
            colour,
            np.concatenate([np.stack([x, foot - ragged], 1), np.stack([x, foot + 5], 1)[::-1]]),
            line=0,
        )
    for at in np.sort(rng.uniform(LEFT, RIGHT, 9)):
        y, wide = float(np.interp(at, x, foot)), rng.uniform(46, 92)
        roof = [
            (at - wide / 2, y - 30),
            (at - wide / 3, y - 55),
            (at + wide / 3, y - 58),
            (at + wide / 2, y - 33),
        ]
        page.lay("bank", np.array([*roof, (at + 0.4 * wide, y), (at - 0.4 * wide, y)]), line=0)


def piles(page: Drawing, rng: np.random.Generator) -> None:
    """The legs of the bridge, in threes, tied by a beam, with a ring of broken water round each."""
    for u in (0.99, 0.80, 0.585, 0.345, 0.075):
        size = 1.25 - 0.62 * u
        posts = []
        for back in (2, 1, 0):
            x, y = across(u, 0.92 * back / 2)
            foot = near(u)[1] + 640 * size - 62 * size * back
            posts.append((x, y, foot))
        tie = np.array(
            [
                (posts[2][0] - 62 * size, posts[2][2] - 330 * size),
                (posts[0][0] + 66 * size, posts[0][2] - 300 * size),
            ]
        )
        for n, (x, y, foot) in enumerate(posts):
            lean = rng.uniform(-4, 4)
            line = np.array([(x, y), (x + 0.5 * lean, 0.5 * (y + foot)), (x + lean, foot)])
            page.lay("timber", ribbon(line, np.array([50, 48, 52]) * size))
            page.score(line + np.array([9 * size, 0]), wide=2.0)
            for ring in range(3):
                half = (44 + 25 * ring) * size
                arc = np.linspace(0.12 * np.pi, 0.88 * np.pi, 9) + rng.uniform(-0.15, 0.15)
                page.score(
                    np.stack(
                        [x + lean + half * np.cos(arc), foot - 4 + 0.3 * half * np.sin(arc)], 1
                    ),
                    wide=2.6,
                )
            if n == 1:
                page.lay("timber", ribbon(np.linspace(tie[0], tie[1], 5), 27 * size))


def deck(page: Drawing, rng: np.random.Generator) -> None:
    """The beams, the boards and the far rail."""
    u = np.linspace(-0.07, 1, 64)
    size = 1.25 - 0.62 * u
    for drop, thick in ((74, 26), (24, 46)):
        page.lay("timber", ribbon(near(u) + np.stack([0 * u, drop * size], 1), thick * size))
    page.lay("deck", np.concatenate([near(u), across(u, 1.0)[::-1]]))
    at = -0.06
    while at < 1:
        page.score(np.array([near(at), across(at + 0.004, 1.0)]), wide=2.3)
        at += rng.uniform(0.013, 0.021) * (1.15 - 0.4 * at)
    rail(page, 1.0, 0.86)


def rail(page: Drawing, share: float, small: float) -> None:
    """A rail of the bridge: posts, a bar half way up and a bar on top."""
    u = np.linspace(-0.07, 1, 64)
    tall = small * (136 - 64 * u)
    for at in np.linspace(-0.055, 0.98, 14):
        x, y = across(at, share)
        high, wide = small * (136 - 64 * at), small * (21 - 10 * at)
        page.lay(
            "timber",
            ribbon(np.array([(x, y + 8), (x, y - high / 2), (x, y - high)]), wide),
            line=2.8,
        )
    for up, thick in ((0.5, 10.0), (1.0, 21.0)):
        page.lay(
            "timber",
            ribbon(
                across(u, share) - np.stack([0 * u, up * tall], 1),
                thick * small * (1.25 - 0.62 * u),
            ),
            line=3.0,
        )


def crowd(page: Drawing, rng: np.random.Generator) -> None:
    """Six people and a mat, the far ones first."""

    def on(u: float, share: float, way: int) -> Walker:
        x, y = across(u, share)
        return Walker(float(x), float(y), 262 - 112 * u, way)

    under_an_umbrella(page, on(0.90, 0.60, 1), ("robe", "straw"), tilt=0.25)
    in_a_cape(page, on(0.735, 0.70, -1), rng)
    under_a_mat(page, on(0.605, 0.42, 1))
    under_an_umbrella(page, on(0.345, 0.68, -1), ("wear", "far"), tilt=0.12)
    under_an_umbrella(page, on(0.235, 0.36, -1), ("robe", "straw"), stride=0.13, tilt=0.3)


def rain(slant: float, count: int, rng: np.random.Generator) -> list[np.ndarray]:
    """Long straight cuts, all at one slant, each thin at its ends."""
    cuts = []
    for x in np.linspace(LEFT - 900 * abs(slant), RIGHT + 900 * abs(slant), count):
        y = TOP - rng.uniform(0, 900)
        while y < BOTTOM:
            long = rng.uniform(420, 1500)
            start = np.array([x + rng.normal(0, 9) + slant * (y - 1400), y])
            line = start + np.linspace(0, long, 5)[:, None] * np.array(
                [slant + rng.normal(0, 0.0025), 1.0]
            )
            cuts.append(ribbon(line, rng.uniform(1.9, 3.3) * np.array([0.5, 1.0, 1.1, 0.9, 0.5])))
            y += long + rng.gamma(1.6, 70)
    return cuts


def cloud(press: Press, rng: np.random.Generator) -> np.ndarray:
    """How dark the cloud is at each place: a wipe whose lower edge the printer let wander."""
    tone, scale = press.wiped(TOP + 150, TOP + 470), press.sheet.scale
    h, w = tone.shape
    x = np.arange(w) / scale
    waves = [
        (a * np.sin(2 * np.pi * x / b + rng.uniform(0, 6.3)))
        for a, b in ((58, 1250), (44, 560), (20, 240))
    ]
    lower = np.rint(np.sum(waves, axis=0) * scale).astype(int)
    rows = np.clip(np.arange(h)[:, None] - lower[None, :], 0, h - 1)
    return tone[rows, np.arange(w)[None, :]]


def main(out_dir: Path, size: int = W) -> Path:
    """Print it, `size` pixels wide, as `sudden-shower.png` in a directory."""
    scale = size / W
    sheet = Sheet(w=size, h=round(H * scale), gran_px=4.0, seed=SEED, scale=scale)
    style = PaperStyle(
        paper_hex=Colour("#eee3cb"), paper_edge="aged", paper_vignette=0.2, paper_pulp=0.12
    )
    page = Page(sheet, style, paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), style))
    press = Press(page, line_px=19, seed=SEED)
    rng = np.random.default_rng(SEED)

    drawn = Drawing(page, COLOURS, seed=SEED)
    shore(drawn, rng)
    raft(drawn, Walker(560, 1440, 150, -1), rng)
    piles(drawn, rng)
    deck(drawn, rng)
    crowd(drawn, rng)
    rail(drawn, 0.0, 1.0)

    frame = press.mask(
        [np.array([(LEFT, TOP), (RIGHT, TOP), (RIGHT, BOTTOM), (LEFT, BOTTOM)], float)]
    )
    block = {name: press.cut(drawn.mask(name) * frame) for name in COLOURS}
    whole = press.cut(frame)
    air = press.cut(frame * press.mask([np.array([(0, 0), (W, 0), (W, 950), (0, 1150)], float)]))
    press.pull(air, "paynes_grey", 0.13, grain=0.5, baren=0.2)
    press.pull(block["water"], "azurite", 0.30 + 0.38 * press.wiped(BOTTOM, 1500), grain=0.4)
    press.pull(block["water"], "indigo", 0.5 * press.wiped(BOTTOM + 60, 2300), grain=0.4)
    press.pull(block["far"], "paynes_grey", 0.34)
    press.pull(block["bank"], "indigo", 0.62)
    press.pull(block["deck"], "yellow_ochre", 0.62, grain=0.35)
    press.pull(block["timber"], "burnt_sienna", 0.46, grain=0.35)
    press.pull(block["straw"], "naples_yellow", 0.8)
    press.pull(block["robe"], "indigo", 0.66)
    press.pull(block["wear"], "cinnabar", 0.5)
    press.pull(whole, "pine_soot", 0.88 * cloud(press, rng), grain=0.45, baren=0.2)
    line = np.maximum(
        drawn.mask("key") * frame,
        press.mask(bars((LEFT, TOP, RIGHT, BOTTOM), wide=5.0, seed=SEED)),
    )
    press.line(press.cut(line, finest_px=1.2), "indigo", 0.82)
    for slant, count, tone in ((-0.16, 150, 0.52), (-0.095, 105, 0.42)):
        press.pull(
            press.cut(press.mask(rain(slant, count, rng)) * frame, finest_px=1.1),
            "indigo",
            tone,
            grain=0.1,
            baren=0.0,
        )
    return press.finish(whole).write(out_dir / "sudden-shower.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", W)
