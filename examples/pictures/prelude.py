"""Bach's Prelude in C as five voices, each brushed across a sheet of music paper in one go.

The prelude is thirty-five bars of broken chords. In all but the last three a bar holds five notes, always taken in the
same order and always twice, so the piece is five voices, and most of the time each holds still or moves by a step. Each
voice is one pull of a flat brush in its own coloured ink, from left to right, as high as its note: the hairs leave
their marks, and the ink gives out toward the end. The pen over them is the piece as it is played, sixteen notes a bar.

A voice is dark where its note rubs against another in the same bar, a semitone or a tone apart in any octave, and pale
where the bar is at rest. You can see the harmony tighten and let go: from bar 24 the bass holds one low G for eight
bars, while the rest darkens and clears over it. Height is by the semitone, and the ten ruled lines are the two staves
where that puts them, so they are not quite evenly spaced.

Bars 33 and 34 run through more notes than five. There the voices follow the two lowest notes and the lowest, the middle
and the highest of the run above them. The last bar is one held chord.

The notes are the Mutopia Project's edition; `showpieces.toml` says where it is. It takes `size=`, the picture's width in
pixels. Run it with `uv run python examples/pictures/prelude.py out/`; it writes `out/prelude.png`.
"""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
from data_by_hand_kit import noise
from painting_kit import layer, paint_from_command

from pyntpot import charts
from pyntpot.ink import Colour, Pen, PigmentLayer, Sheet, blurred, line_distances, ramp, save_image
from pyntpot.letters import Setting

SIZE, HIGH = 2800, 1500
SEED = 31
DATA = Path(__file__).parent / "data" / "prelude.json"
#: The piece: its bars, the semiquavers in one, and the first bar that is not five notes twice.
BARS, BEATS, FREE = 35, 16, 32
VOICES = 5
#: The voices from the bass up: the ink, half the brush's width in full-size pixels, and how strong it is mixed.
INKS = (
    ("indigo", 36, 0.95),
    ("ultramarine", 28, 0.85),
    ("sap_green", 23, 0.90),
    ("yellow_ochre", 21, 1.0),
    ("quinacridone_rose", 20, 0.90),
)
#: How strongly a voice is laid when the nearest other note is this many semitones off, in any octave.
RUB = {1: 1.0, 2: 0.66}
AT_REST = 0.30
#: The lines of the two staves and the Cs, as MIDI pitches.
STAVES = ((43, 47, 50, 53, 57), (64, 67, 71, 74, 77))
CS = {36: "C", 48: "C", 60: "middle C", 72: "C"}
#: Music paper written on with a quill: the lines are a paler brown than the notes.
FAINT = "#94785a"
QUILL = replace(
    Pen(width_px=2.0), vary=0.35, ink=0.85, skip=0.04, ragged_px=0.4, lift_px=6.0, lift_to=0.6
)
MANUSCRIPT = replace(
    charts.COPPER_ENGRAVING,
    paper=replace(charts.COPPER_ENGRAVING.paper, paper_hex=Colour("#eee3c9")),
    black=Colour("#35271d"),
    faces=charts.Faces(words="copperplate", figures="engraver-italic"),
    plate_mark=False,
)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the prelude into `out_dir`, and return the path of the image, `prelude.png`."""
    notes = np.array(json.loads(DATA.read_text(encoding="utf-8")))
    page = charts.Panel(
        (250, 420, 2690, 1370), across=charts.Linear(0, BARS), up=charts.Linear(34, 83)
    )
    ends = [0, BARS]
    staves = [page.at(ends, [pitch] * 2) for staff in STAVES for pitch in staff]
    barlines = [
        page.at([bar] * 2, [staff[0], staff[-1]]) for bar in range(BARS + 1) for staff in STAVES
    ]
    words = [
        Setting("Prelude in C", 128, anchor=(SIZE / 2, 190), align="middle", face="copperplate"),
        Setting("five voices, darker where they rub", 52, anchor=(250, 322), face="copperplate"),
        Setting("J. S. Bach, BWV 846", 52, anchor=(2690, 322), align="end", face="copperplate"),
    ]
    parts = [
        charts.Drawn(
            lines=[charts.Inked(staves, replace(QUILL, width_px=1.7), colour=FAINT)], words=words
        ),
        charts.Drawn(lines=[charts.Inked(barlines, replace(QUILL, width_px=1.5), colour=FAINT)]),
        charts.Drawn(
            lines=[charts.Inked([page.at(ends, [60, 60])], "hair", dash_px=(34, 22), colour=FAINT)]
        ),
        *_played(page, notes),
        *(
            charts.Note(page, str(bar), (bar - 0.5, 84.6), size=1.2)
            for bar in (1, *range(5, BARS + 1, 5))
        ),
        charts.Axis(page, "left", at=tuple(CS), texts=tuple(CS.values()), ruled=False),
    ]
    layers = charts.chart_layers(
        charts.Chart((SIZE, HIGH), parts, manner=MANUSCRIPT), scale=size / SIZE, seed=SEED
    )
    # The paper was ruled before anyone wrote on it: its lines, the first ink of the chart, go under the brush.
    ruled, brown = layers.ink.pop(0)
    layers.paper = layers.paper + (brown - layers.paper) * ruled[..., None]
    layers.colour += _brushed(page, _voices(notes), layers.sheet)
    path = out_dir / "prelude.png"
    save_image(layers.composited(), path, seed=SEED)
    return path


def _played(page: charts.Panel, notes: np.ndarray) -> list[charts.Drawn]:
    """The notes as the pen has them: a head for each, longer for a held one, and a thin line through each half bar."""
    at = page.at((notes[:, 0] + 0.5) / BEATS, notes[:, 1])
    halves = notes[:, 0] // (BEATS // 2)
    runs = [at[halves == half] for half in range(2 * (BARS - 1))]
    lean = np.array([[-3.2, 1.6], [3.2, -1.6]])
    heads = [
        spot + lean * (1.8 if held >= BEATS else 1)
        for spot, held in zip(at, notes[:, 2], strict=True)
    ]
    return [
        charts.Drawn(
            lines=[charts.Inked(runs, replace(QUILL, width_px=1.2, ink=0.42), hand="free")]
        ),
        charts.Drawn(
            lines=[charts.Inked(heads, replace(QUILL, width_px=7.5, ink=0.95), hand="exact")]
        ),
    ]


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


def _held(values: np.ndarray, x: np.ndarray, bar_px: float) -> np.ndarray:
    """A value a bar as a value a column, held through each bar and eased into the next."""
    column = np.clip((x / bar_px).astype(int), 0, BARS - 1)
    return blurred(values[column][None].repeat(2, 0), bar_px * 0.20)[0]


def _brushed(page: charts.Panel, voices: np.ndarray, sheet: Sheet) -> list[PigmentLayer]:
    """Each voice as one pull of a flat brush from the first bar to the last."""
    k = sheet.scale
    left, right = page.box[0] * k, page.box[2] * k
    x = np.arange(sheet.w, dtype=np.float32)
    along, bar_px = np.clip(x - left, 0, right - left), (right - left) / BARS
    height = page.at(0, voices.ravel())[:, 1].reshape(voices.shape) * k
    rub = _rub(voices)
    out = []
    for nth, (ink, half, mixed) in enumerate(INKS):
        seed = 100 * nth
        sway = 5 * k * (_slow(sheet.w, 330 * k, seed + 1) - 0.5)
        middle = _held(height[:, nth], along, bar_px) + sway
        line = np.stack([x, middle], 1)[:: max(round(4 * k), 1)]
        near = line_distances(line, w=sheet.w, h=sheet.h)
        gone = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        column = np.interp(near.along, gone, line[:, 0]).astype(int)
        body = _held(rub[:, nth], along, bar_px) * mixed
        wide = half * k * (0.80 + 0.30 * body) * (0.94 + 0.12 * _slow(sheet.w, 60 * k, seed + 2))
        hair = _hairs(near.off / wide[column], column, sheet, seed + 3)
        # The brush is full at the first bar and all but dry at the last: the paper shows between the hairs.
        dry = 0.10 + 0.24 * along[column] / (right - left)
        kept = 0.12 + 0.88 * ramp(hair + 0.42 * (sheet.paper - 0.5) - dry, -0.09, 0.13)
        inside = wide[column] - np.abs(near.off)
        ends = np.minimum(right + (60 * hair - 20) * k - x, x - left + 14 * k * hair)
        cover = np.clip(inside + 0.5, 0, 1) * np.clip(ends, 0, 1)
        rim = np.exp(-np.maximum(inside, 0) / (2.2 * k))
        density = body[column] * (0.52 + 0.80 * hair + 0.22 * rim)
        out.append(layer(cover * kept * density, ink))
    return out


def _slow(wide: int, cell: float, seed: int) -> np.ndarray:
    """A number for each column, 0 to 1, that wanders over about `cell` pixels."""
    return noise((2, wide), (2, cell), seed)[0]


def _hairs(across: np.ndarray, column: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """How much ink each hair of a brush carries, 0 to 1, from one side of its stroke (-1) to the other (1)."""
    k, rows = sheet.scale, 120
    fine = noise((rows, sheet.w), (2.6, 340 * k), seed)
    broad = noise((rows, sheet.w), (13.0, 620 * k), seed + 1)
    # The hairs spread and close again as the hand presses, so no streak keeps to one side of the brush for long.
    closed = 0.86 + 0.28 * _slow(sheet.w, 260 * k, seed + 2)
    drift = 0.22 * (_slow(sheet.w, 400 * k, seed + 3) - 0.5)
    place = np.clip((across * closed[column] + drift[column] + 1.3) / 2.6, 0, 1) * (rows - 1.001)
    row, share = place.astype(int), place % 1
    carried = 0.55 * fine + 0.45 * broad
    return carried[row, column] * (1 - share) + carried[row + 1, column] * share


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
