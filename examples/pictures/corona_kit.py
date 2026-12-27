"""The corona of 1878, as Trouvelot told it: two long wings along the Sun's equator, and delicate rays from the poles.

`corona` paints it on a page, in pastel: smeared outward with the finger, wing by wing, then strokes of the stick,
then white by the limb. `SUN` and `PITCH` are where the Sun is on the sheet and how large.

It is a helper, not a picture. None of it is measured; the size of the discs and the way the wings lie are.
"""

import dataclasses

import numpy as np
from chalk_kit import body
from eclipse_sky_kit import Moment
from painting_kit import Page, ramp

from pyntpot.ink import Pen, Sheet, ink_lines, pastel

SEED = 78
#: Where the Sun's middle is on the sheet, and pixels to a second of arc.
SUN, PITCH = np.array([1640.0, 960.0]), 0.275
#: The way the wings lie on the sheet, in radians from the horizontal, y down.
ALONG = 0.7
#: The wings and the rays between them, each as it leaves the Sun and as it ends: degrees round from the Sun's
#: north pole by east, twice; how far out it goes, in the Sun's radii; its half breadth at the limb, in degrees;
#: and how hard the chalk was pressed.
WINGS = (
    (52, 73, 3.0, 11, 0.40), (68, 82, 4.3, 12, 0.60), (86, 90, 5.3, 13, 0.72), (103, 97, 4.7, 12, 0.62),
    (118, 108, 3.3, 11, 0.46), (133, 119, 2.3, 10, 0.32),
    (232, 246, 2.4, 10, 0.34), (247, 258, 3.5, 11, 0.50), (262, 266, 4.4, 13, 0.70), (278, 274, 5.0, 13, 0.66),
    (294, 286, 3.7, 12, 0.52), (309, 297, 2.6, 11, 0.38),
)  # fmt: skip
#: A wing that goes out further than this has long strokes past its end.
LONG = 4.0
#: How the breadth of a stroke of the stick goes, from where it is set down to where it is lifted.
PRESSED = np.interp(np.linspace(0, 1, 9), [0, 0.2, 1], [0.6, 1, 0.12])
#: The rays of the two poles, on each side of the axis: where one leaves, and its length.
RAYS = ((-41, 0.8), (-34, 1.2), (-29, 0.9), (-23, 1.3), (-17, 0.9), (-12, 1.25), (-7, 0.95), (-2, 1.4),
        (4, 1.0), (9, 1.3), (14, 0.9), (20, 1.25), (26, 0.95), (32, 1.2), (39, 0.9))  # fmt: skip


@dataclasses.dataclass(frozen=True)
class Field:
    """Each pixel's place round the Sun: its distance in radii, and its angle from the Sun's north pole by east."""

    r: np.ndarray
    turn: np.ndarray
    off_moon: np.ndarray

    @classmethod
    def of(cls, sheet: Sheet, sky: Moment) -> "Field":
        """The fields of a sheet."""
        y, x = np.mgrid[0 : sheet.h, 0 : sheet.w].astype(np.float32) / sheet.scale
        dx, dy = x - SUN[0], y - SUN[1]
        moon = SUN + PITCH * sky.on_page(*sky.moon_off)
        turn = np.degrees(np.arctan2(-dx, -dy)) + sky.zenith - sky.pole
        edge = np.hypot(x - moon[0], y - moon[1]) - sky.moon_radius * PITCH
        return cls(np.hypot(dx, dy) / (sky.sun_radius * PITCH), turn % 360, edge)


def way(ray: tuple[float, ...], r: np.ndarray) -> np.ndarray:
    """The angle a wing or a ray has turned to, so far out."""
    start, end = ray[:2]
    return start + (end - start) * (1 - np.exp(-(r - 1) / 0.7))


def rays_of_poles() -> list[tuple[float, float, float, float, float]]:
    """The fine rays of both poles, bent away from the axis the more they start from it."""
    rng = np.random.default_rng(SEED)
    out = []
    for pole in (0.0, 180.0):
        for off, length in RAYS:
            start = pole + off + rng.normal(0, 1.5)
            bend = off * 0.42 + rng.normal(0, 1.5)
            out.append((start, start + bend, 1 + length * rng.uniform(0.75, 1.15), rng.uniform(1.0, 2.4),
                        rng.uniform(0.2, 0.5)))  # fmt: skip
    return out


def light(ray: tuple[float, ...], field: Field) -> np.ndarray:
    """How hard the chalk is pressed over one wing or ray: hardest by the limb, and to nothing at its tip."""
    _, _, reach, half, press = ray
    r = np.maximum(field.r, 1.0)
    aside = (field.turn - way(ray, r) + 180) % 360 - 180
    # The breadth is told on the paper and not as an angle: a wing draws to a point as it goes out.
    along = np.clip((r - 1) / (reach - 1), 0, 1)
    breadth = half * (1 + 0.5 * along) * (1 - along) ** 0.55 / r**0.45 + 0.05
    # A wing has lost half its strength by a third of its length.
    fall = np.exp(-2.6 * along) * (1 - along) ** 0.7
    return press * fall * np.exp(-((np.abs(aside) / breadth) ** 1.6))


def streamline(ray: tuple[float, ...], r: np.ndarray, aside: float, sky: Moment) -> np.ndarray:
    """The line a wing or a ray takes outward over some distances, held a little to one side."""
    angle = np.radians(way(ray, r) + aside / r**0.5 + sky.pole - sky.zenith)
    return SUN + (r * sky.sun_radius * PITCH * np.array([-np.sin(angle), -np.cos(angle)])).T


def alone(sky: Moment, scale: float) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """The long strokes that go out by themselves past the wings, as far as the sheet lets them."""
    rng = np.random.default_rng(SEED + 2)
    lines: list[np.ndarray] = []
    widths: list[np.ndarray] = []
    middling = [ray for ray in WINGS if ray[2] > LONG]
    for _ in range(54):
        ray = middling[rng.integers(len(middling))]
        start = 1.6 + 3.6 * rng.beta(1.6, 1.8)
        stop = start + rng.uniform(1.2, 4.2)
        lines.append(
            streamline(ray, np.linspace(start, stop, 20), rng.normal(0, 0.7) * ray[3], sky) * scale
        )
        widths.append(PRESSED * rng.lognormal(-0.2, 0.45))
    return lines, widths


def strokes(
    field_rays: list[tuple[float, ...]], sky: Moment, count: int, scale: float
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Single strokes of the stick along the wings, each from by the limb outward, and their widths."""
    rng = np.random.default_rng(SEED + 1)
    lines: list[np.ndarray] = []
    widths: list[np.ndarray] = []
    share = np.array([ray[2] * ray[4] for ray in field_rays])
    for n in rng.choice(len(field_rays), count, p=share / share.sum()):
        ray = field_rays[n]
        start = 1.02 + (ray[2] - 1) * rng.beta(1.0, 3.2) * 0.7
        stop = min(start + (ray[2] - 1) * rng.uniform(0.12, 0.5), 0.2 + ray[2])
        turn = rng.normal(0, 0.55) * ray[3]
        lines.append(streamline(ray, np.linspace(start, stop, 14), turn, sky) * scale)
        widths.append(PRESSED * rng.lognormal(0, 0.5) * min(ray[3] / 6, 1))
    return lines, widths


def combing(field: Field) -> np.ndarray:
    """A field about 1, streaked along the rays of the Sun, and hardly at all close to him."""
    rng = np.random.default_rng(SEED + 3)
    streaks = np.zeros_like(field.r)
    for cells, share in ((150, 0.5), (420, 0.5), (900, 0.35)):
        around = np.linspace(0, 360, cells + 1)
        streaks += share * np.interp(field.turn, around, rng.normal(0, 1, cells + 1), period=360)
    return np.clip(1 + 0.62 * ramp(field.r, 1.05, 2.4) * streaks, 0, 2.2).astype(np.float32)


def corona(page: Page, sky: Moment, small: np.ndarray) -> Page:
    """The corona: a smear laid with the finger, wing by wing, and strokes of the stick over it.

    `small` is how hard the chalk is pressed for the small sketch, which is laid with the same mark.
    """
    sheet, scale = page.sheet, page.sheet.scale
    field = Field.of(sheet, sky)
    bare = ramp(field.off_moon, -1.5, 1.5)
    wings: list[tuple[float, ...]] = [*WINGS]
    rays: list[tuple[float, ...]] = [*rays_of_poles()]
    side = np.abs(np.sin(np.radians(field.turn)))
    out = np.maximum(field.r, 1) - 1
    # The light is combed out along its rays: streaks a degree or so across, more of them the further out.
    combed = combing(field)
    # What the finger dragged over the Moon was mostly wiped off again.
    clean = 0.4 + 0.6 * bare
    # The finger goes out along each wing, so each lot of wings that lie one way is a mark of its own.
    haze = (0.42 + 0.2 * side) * np.exp(-out / (0.42 + 0.4 * side**2))
    lots = (([0, 1, 6, 7], 78.0), ([2, 8, 9], 92.0), ([3, 4, 5, 10, 11], 106.0))
    for n, (lot, towards) in enumerate(lots):
        press = np.clip(
            (1.15 * sum(light(wings[k], field) for k in lot) + 0.5 * haze) * combed, 0, 1
        )
        lean = np.radians(towards + sky.pole - sky.zenith)
        rub_angle = float(np.arctan2(-np.cos(lean), -np.sin(lean)))
        page = page.glaze(
            [
                body(
                    clean
                    * pastel(
                        bare, sheet, pressure=0.7 * press, rub=1.0, rub_angle=rub_angle, seed=n
                    ),
                    "#c3d8cb",
                )
            ]
        )
    lines, widths = strokes(wings + rays, sky, 520, scale)
    stick = ink_lines(
        lines, Pen(width_px=15.0, vary=0.3, lift_px=30, lift_to=0.2), sheet, seed=4, widths=widths
    )
    press = np.clip(0.44 * np.exp(-out / 1.5) + 0.07, 0, 1)
    page = page.glaze(
        [
            body(
                clean
                * pastel(stick * bare, sheet, pressure=press, rub=0.45, rub_angle=ALONG, seed=11),
                "#e3ebe0",
            )
        ]
    )
    # The brightest is a ring by the limb, heavier to the east and west than at the poles.
    ring = (0.7 + 0.3 * side) * np.exp(-np.maximum(field.r - 1.06, 0) / (0.09 + 0.17 * side))
    poles = np.clip(sum(light(ray, field) for ray in rays), 0, 1)
    lines, widths = alone(sky, scale)
    # One in four was drawn with the edge of the stick; the rest are hardly there.
    pen = Pen(width_px=7.0, vary=0.35)
    single = ink_lines(lines[::4], pen, sheet, seed=5, widths=widths[::4])
    faint = [n for n in range(len(lines)) if n % 4]
    single = np.maximum(
        single,
        0.62
        * ink_lines(
            [lines[n] for n in faint], pen, sheet, seed=6, widths=[widths[n] for n in faint]
        ),
    )
    press = np.clip(np.maximum(1.1 * ring + 0.75 * poles, single * 0.50 * np.exp(-out / 5.0)), 0, 1)
    page = page.glaze(
        [
            body(
                clean
                * pastel(
                    bare,
                    sheet,
                    pressure=np.maximum(press, small),
                    rub=0.3,
                    rub_angle=ALONG,
                    seed=12,
                ),
                "chinese_white",
            )
        ]
    )
    # One more touch of the thickest white, where the inner light is whitest.
    press = np.clip(0.8 * side * np.exp(-np.maximum(field.r - 1.03, 0) / 0.07), 0, 1)
    return page.glaze([body(bare * pastel(bare, sheet, pressure=press, seed=13), "titanium_white")])
