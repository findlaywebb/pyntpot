"""Bach's Prelude in C as five streams of water: every note of BWV 846, and nothing else.

The prelude is thirty-five bars of broken chords. In all but the last three a bar holds five
notes, always taken in the same order and always twice, so the piece is five voices, and most of
the time each holds still or moves by a step. Each voice is a stream here, from left to right, as high as its note. The
pen line over them is the piece as it is played: sixteen notes a bar, one dot each.

A stream is dark where its note rubs against another in the same bar, a semitone or a tone apart
in any octave, and pale where the bar is at rest. You can see the harmony tighten and let go: from
bar 24 the bass holds one low G for eight bars, while the rest darkens and clears over it. `wash`
takes that as a field.

Bars 33 and 34 run through more notes than five. There the streams follow the two lowest notes
and the lowest, the middle and the highest of the run above them. The last bar is one held chord.

The notes are the Mutopia Project's edition; `showpieces.toml` says where it is. It takes `size=`, the
picture's width in pixels. Run it with `uv run python examples/pictures/prelude.py out/`; it writes
`out/prelude.png`.
"""

import json
from pathlib import Path

import numpy as np
from painting_kit import Page, layer, paint_from_command

from pyntpot.ink import WashOptions, blurred, brush_from_id, ink_lines, wash
from pyntpot.letters import Setting

#: The picture's width in pixels, and its height as a share of it.
SIZE, HIGH = 2200, 0.54
SEED = 31
DATA = Path(__file__).parent / "data" / "prelude.json"
#: The piece: its bars, the semiquavers in one, and the first bar that is not five notes twice.
BARS, BEATS, FREE = 35, 16, 32
VOICES = 5
#: The streams from the bass up: pigment, half width as a share of the picture's width, and strength.
STREAMS = (
    ("indigo", 0.0150, 0.95),
    ("ultramarine", 0.0110, 0.85),
    ("cerulean", 0.0085, 0.95),
    ("yellow_ochre", 0.0075, 1.0),
    ("quinacridone_rose", 0.0070, 0.90),
)
#: How strongly a stream is laid when the nearest other note is this many semitones off, in any octave.
RUB = {1: 1.0, 2: 0.66}
AT_REST = 0.30
#: The left and right of the music, and the heights of its lowest and highest notes, as shares of the width.
LEFT, RIGHT, LOW, HIGHEST = 0.055, 0.962, 0.468, 0.125
#: The lowest note and the highest, as MIDI pitches, and the Cs between them.
PITCHES = (36, 81)
CS = {36: "C", 48: "C", 60: "middle C", 72: "C"}


def _voices(notes: np.ndarray) -> np.ndarray:
    """The pitch of each of the five voices in each bar."""
    rows = []
    for bar in range(BARS):
        pitches = notes[notes[:, 0] // BEATS == bar, 1]
        if FREE <= bar < BARS - 1:
            run = np.sort(pitches[2:])
            rows.append([pitches[0], pitches[1], run[0], run[len(run) // 2], run[-1]])
        else:
            rows.append(np.sort(pitches[:VOICES]))
    return np.array(rows, float)


def _rub(voices: np.ndarray) -> np.ndarray:
    """How strongly each voice is laid in each bar: more, the closer the nearest other note is."""
    apart = np.abs((voices[:, :, None] - voices[:, None, :] + 6) % 12 - 6)
    apart[apart == 0] = 12
    nearest = apart.min(axis=2)
    return np.select([nearest == step for step in RUB], list(RUB.values()), AT_REST)


def _smoothed(values: np.ndarray, x: np.ndarray, bar_px: float, start: float) -> np.ndarray:
    """A value a bar as a value a column, held through each bar and eased into the next."""
    column = np.clip(((x - start) / bar_px).astype(int), 0, BARS - 1)
    return blurred(values[column][None].repeat(2, 0), bar_px * 0.20)[0]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the prelude into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `prelude.png`.
    """
    k = size / SIZE
    notes = np.array(json.loads(DATA.read_text(encoding="utf-8")))
    voices = _voices(notes)
    page = Page.blank(size, round(HIGH * size), seed=SEED, wet_share=0.35)
    sheet = page.sheet
    x, y = page.grid()
    start, bar_px = LEFT * size, (RIGHT - LEFT) * size / BARS

    def level(pitch: np.ndarray) -> np.ndarray:
        return size * (LOW + (HIGHEST - LOW) * (pitch - PITCHES[0]) / (PITCHES[1] - PITCHES[0]))

    options = WashOptions(wobble=2.0, rim_px=8 * k, gran=0.24, tooth=0.22, uneven=0.3)
    streams = []
    for nth, (paint, half, strength) in enumerate(STREAMS):
        middle = _smoothed(level(voices[:, nth]), x[0], bar_px, start)
        body = _smoothed(_rub(voices)[:, nth], x[0], bar_px, start) * strength
        # A stream narrows to nothing at each end, and is a little wider where it is stronger.
        ends = np.clip(np.minimum(x[0] - start, RIGHT * size - x[0]) / (1.2 * bar_px), 0, 1) ** 0.5
        wide = half * size * (0.72 + 0.42 * body) * ends
        cover = np.clip(wide - np.abs(y - middle) + 0.5, 0, 1)
        field = np.broadcast_to(body, cover.shape)
        streams.append(
            layer(wash(cover, sheet, body=field, pool=0.35 * field, options=options), paint)
        )
    page = page.glaze(streams)

    at = np.c_[start + (notes[:, 0] + 0.5) / BEATS * bar_px, level(notes[:, 1])]
    halves = notes[:, 0] // (BEATS // 2)
    played = [at[halves == half] for half in range(2 * (BARS - 1))]
    pen = brush_from_id("MAJ6-e", 1.0 * k)[0]
    line = ink_lines(played, pen, sheet, seed=SEED)
    dot = np.array([[-1.5, 0.0], [1.5, 0.0]]) * k
    struck = [
        spot + dot * (2 if note[2] >= BEATS else 1) for spot, note in zip(at, notes, strict=True)
    ]
    dots = ink_lines(struck, brush_from_id("MAJ6-e", 4.0 * k)[0], sheet, seed=1)

    names, staves = [], []
    for pitch, name in CS.items():
        height = float(level(np.array(pitch)))
        staves.append(np.array([[start, height], [RIGHT * size, height]]))
        names.append(Setting(name, 23 * k, anchor=(start - 14 * k, height + 7 * k), align="end"))
    for bar in (1, *range(5, BARS + 1, 5)):
        middle = start + (bar - 0.5) * bar_px
        names.append(
            Setting(str(bar), 25 * k, anchor=(middle, (LOW + 0.036) * size), align="middle")
        )
    faint = ink_lines(staves, pen, sheet, seed=2)
    page = page.glaze(
        [
            layer(0.16 * faint, "paynes_grey"),
            layer(0.34 * line, "indigo"),
            layer(0.9 * dots, "indigo"),
        ]
    )
    title = Setting("Prelude in C", 62 * k, anchor=(start, 0.062 * size), tracking=0.02)
    about = "J. S. Bach, BWV 846. Five voices, darker where they rub."
    under = Setting(about, 27 * k, anchor=(start, 0.086 * size), tracking=0.02)
    page = page.letter([title], pen_px=2.8 * k).letter([*names, under], pen_px=1.6 * k)
    return page.write(out_dir / "prelude.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
