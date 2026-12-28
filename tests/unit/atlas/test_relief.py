"""Heights on a map: the ground itself, its shade, its tints, and a surface read under every pixel."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.atlas import (
    Graticule,
    Hachures,
    Isolines,
    MapPanel,
    ReliefWash,
    StepsKey,
    Surface,
    Tints,
    sampled,
)
from pyntpot.atlas.ground import ground_on, ground_shapes
from pyntpot.charts import (
    COPPER_ENGRAVING,
    GOUACHE,
    LITHOGRAPH,
    Chart,
    Manner,
    Tone,
    paint_chart,
)
from pyntpot.ink import Light, Sheet, blurred

BOX = (20.0, 20.0, 620.0, 620.0)
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)
AFRICA = MapPanel.of(BOX, "Africa")
LNGS, LATS = np.arange(-60.5, 100), np.arange(-69.5, 70)


def _over_africa(height) -> Surface:
    """A surface whose height is worked out from the longitude and the latitude of each cell."""
    lng, lat = np.meshgrid(LNGS, LATS)
    return Surface(np.asarray(height(lng, lat), np.float64) + 0 * lng, LNGS, LATS)


def _at(squares, field: np.ndarray, place: tuple[float, float]) -> float:
    """What a field over some squares of the map of Africa has at a place."""
    column, row = ((AFRICA.at(*place)[0] - squares.corner) / squares.step_px).astype(int)
    return float(field[row, column])


#: A ridge down the 20th meridian, 3,000 metres high.
RIDGE = _over_africa(lambda lng, _: 3000 - 100 * np.abs(lng - 20))
#: 100 metres for each degree north of the equator, and as far under it to the south.
NORTHWARD = _over_africa(lambda _, lat: 100 * lat)


class TestGround:
    """The heights that relief is drawn on."""

    def test_a_deep_sea_does_not_pull_the_coast_down(self) -> None:
        """Land 100 metres high all over is about that high to its coast, and nowhere more than a few under the sea that is 5,000 deep beside it."""
        land = AFRICA.mask("Africa", Sheet(w=640, h=640, gran_px=3))
        lng, lat = np.meshgrid(LNGS, LATS)
        places = np.stack([lng.ravel(), lat.ravel()], axis=1)
        there = AFRICA.shows(places)
        heights = np.full(len(places), -5000.0)
        column, row = AFRICA.at(*places[there].T).astype(int).T
        heights[there] = np.where(land[row, column] > 0.5, 100, -5000)
        surface = Surface(heights.reshape(lng.shape), LNGS, LATS)
        shapes = ground_shapes(AFRICA, "Africa", sea=False, lakes=True)
        ground = ground_on(AFRICA, surface, shapes, sea=False, step_px=2.0)
        found = ground.heights[np.isfinite(ground.heights)]
        assert found.mean() == pytest.approx(100, abs=5)
        assert found.min() > -10

    def test_land_and_sea_are_the_whole_map(self) -> None:
        """Away from the edge every square is on the one or the other, or shared out between them."""
        land, sea = (
            ground_on(
                AFRICA,
                NORTHWARD,
                ground_shapes(AFRICA, None, sea=wet, lakes=False),
                sea=wet,
                step_px=2.0,
            )
            for wet in (False, True)
        )
        both = (land.cover + sea.cover)[12:-12, 12:-12]
        assert np.abs(both - 1).max() < 0.35


class TestReliefWash:
    """The shade of hills."""

    def test_the_side_turned_from_the_light_is_dark(self) -> None:
        """With the light from the upper left the east of a ridge is in shade, and with it from the right the west."""
        for azimuth, dark, pale in ((315, (24, 5), (16, 5)), (90, (16, 5), (24, 5))):
            light = Light(azimuth_deg=azimuth, lit=0.05, shaded=0.95)
            wash = ReliefWash(AFRICA, RIDGE, light=light)
            squares = wash._ground.laid
            assert _at(squares, wash.shade, dark) > 0.5
            assert _at(squares, wash.shade, pale) < 0.25

    def test_level_land_has_no_shade(self) -> None:
        """Land as high all over is left as it is."""
        assert ReliefWash(AFRICA, _over_africa(lambda *_: 500)).shade.max() < 0.01

    def test_there_is_no_cliff_where_the_heights_end(self) -> None:
        """At the edge of a survey that covers a part of the map nothing is darker than the slope itself, and past it there is no shade."""
        values = np.array(RIDGE.values)
        values[:, 85:] = np.nan
        wash = ReliefWash(AFRICA, replace(RIDGE, values=values))
        squares = wash._ground.laid
        near = [_at(squares, wash.shade, (lng, 5)) for lng in np.arange(22, 27, 0.1)]
        assert max(near) <= near[0] + 0.1
        assert near[-1] == 0

    @pytest.mark.parametrize(
        "manner", [COPPER_ENGRAVING, LITHOGRAPH, GOUACHE], ids=["wash", "crayon", "gouache"]
    )
    def test_a_smooth_dome_in_whole_metres_has_no_lines_across_it(self, manner: Manner) -> None:
        """On ground that is nearly level, in heights with no fractions, no way across the paper has streaks along it: none is over twice as uneven as most."""
        dome = _over_africa(
            lambda lng, lat: np.round(900 - 0.35 * ((lng - 18) ** 2 + (lat - 3) ** 2))
        )
        net = Graticule(AFRICA, every=90)
        bare, laid = (
            np.asarray(paint_chart(Chart((640, 640), parts, manner=manner), seed=4)).mean(axis=2)
            for parts in ([net], [ReliefWash(AFRICA, dome), net])
        )
        shade = laid - bare
        grain = (shade - blurred(shade, 10))[180:330, 150:400]
        down, across = np.indices(grain.shape)
        uneven = []
        for angle in np.radians(range(0, 180, 5)):
            line = np.rint(across * np.cos(angle) + down * np.sin(angle)).astype(int)
            line -= line.min()
            long = np.bincount(line.ravel())
            mean = np.bincount(line.ravel(), grain.ravel()) / np.maximum(long, 1)
            uneven.append(mean[long > 60].std())
        assert max(uneven) < 2 * np.median(uneven)

    def test_heights_in_whole_metres_shade_as_exact_ones_do(self) -> None:
        """Rounding a gentle dome to a metre moves its shade by under a twentieth of the darkest."""

        def dome(lng: np.ndarray, lat: np.ndarray) -> np.ndarray:
            return 900 - 0.35 * ((lng - 18) ** 2 + (lat - 3) ** 2)

        exact = ReliefWash(AFRICA, _over_africa(dome)).shade
        whole = ReliefWash(AFRICA, _over_africa(lambda *at: np.round(dome(*at)))).shade
        assert np.abs(exact - whole).max() < 0.05

    def test_it_is_laid_on_the_land_alone(self) -> None:
        """Its shapes are the land's, with the large lakes left out of them, and its strength is a tone over them."""
        first, *_ = ReliefWash(AFRICA, RIDGE, of="Africa", colour="#445566").drawn(PLAIN).colours
        assert first.colour == "#445566"
        assert isinstance(first.strength, Tone)
        assert len(first.holes) > 0


class TestTints:
    """Heights in layers of colour."""

    def test_a_place_is_in_the_tint_of_its_height(self) -> None:
        """Where the land rises by 100 metres a degree, 5 and 15 and 25 degrees north are in three tints, and each is in one."""
        tints = Tints(AFRICA, NORTHWARD, (1000, 2000), of="Africa")
        shares = tints.shares()
        squares = tints._ground.laid.finer(2)
        for lat, own in ((5, 0), (15, 1), (25, 2)):
            found = [_at(squares, share, (22, lat)) for share in shares]
            assert found == [float(n == own) for n in range(3)]
        whole = np.sum(shares, axis=0)[np.isfinite(squares.values)]
        assert np.abs(whole - 1).max() < 1e-5

    def test_a_tint_ends_along_its_level(self) -> None:
        """A pixel and a half over the tenth parallel the upper tint is whole, and as far under it there is none."""
        tints = Tints(AFRICA, NORTHWARD, (1000,), of="Africa")
        upper, squares = tints.shares()[1], tints._ground.laid.finer(2)
        x, y = AFRICA.at(22, 10)[0]
        for off, share in ((-1.5, 1.0), (1.5, 0.0)):
            column, row = ((np.array([x, y + off]) - squares.corner) / squares.step_px).astype(int)
            assert upper[row, column] == share

    @pytest.mark.parametrize(
        ("height", "sea"),
        [(200.0, False), (0.1, False), (4321.7, False), (-3000.0, True)],
        ids=["a hill", "a beach", "a high plain", "the floor of the sea"],
    )
    def test_level_ground_on_a_step_is_wholly_over_it(self, height: float, *, sea: bool) -> None:
        """A plain as high as a step is all in the tint that its key says starts there, smoothed or not, and one just under it in the lower."""
        for off, upper in ((0.0, 1), (-0.01 * abs(height), 0)):
            plain = _over_africa(lambda lng, _, high=height + off: high + 0 * lng)
            for smooth_px in (None, 0.0):
                shares = Tints(AFRICA, plain, (height,), sea=sea, smooth_px=smooth_px).shares()
                assert shares[1 - upper].max() == 0
                assert {*np.unique(shares[upper]).tolist()} <= {0, 1}
                assert shares[upper].mean() > 0.9

    def test_the_tints_go_to_the_very_edge_of_the_earth(self) -> None:
        """Every square that has any of a map of the world on it is in a tint, so that the colour ends along the edge itself and not in steps."""
        world = MapPanel.world((10, 10, 590, 300), 11)
        everywhere = Surface.over((-180, -90, 180, 90), np.full((360, 720), -3000.0))
        tints = Tints(world, everywhere, (-1000,), sea=True, smooth_px=0)
        whole = np.sum(tints.shares(), axis=0)
        cover = tints._ground.finer(2).cover
        assert np.abs(whole[cover > 0] - 1).max() < 1e-5

    def test_the_depths_are_of_the_sea(self) -> None:
        """For the sea the tints are blue and lie round the land."""
        first, *_ = Tints(AFRICA, NORTHWARD, (-2000, -200), sea=True).drawn(PLAIN).colours
        assert int(first.colour[5:], 16) > int(first.colour[1:3], 16)
        assert np.ptp(first.shapes[0], axis=0) == pytest.approx([600, 600])
        assert len(first.holes) > 0

    def test_a_key_has_a_sample_of_each_tint_and_none_for_what_is_missing(self) -> None:
        """Three tints are three samples in the same colours, with their heights in words."""
        tints = Tints(AFRICA, NORTHWARD, (1000, 2000))
        key = StepsKey(tints, "Metres", (30, 400)).drawn(PLAIN)
        assert [each.colour for each in key.colours] == [colour for colour, _ in tints.tones(PLAIN)]
        told = [word.text for word in key.words]
        assert told == ["Metres", "under 1000", "1000 to 2000", "2000 and over"]

    def test_the_colours_can_be_the_callers(self) -> None:
        """One colour is a tint of it to a shade of it, and one for each step is as it was given."""
        own = ("#ffffff", "#cccccc", "#888888")
        assert [c for c, _ in Tints(AFRICA, NORTHWARD, (0, 9), colours=own).tones(PLAIN)] == [*own]
        tones = Tints(AFRICA, NORTHWARD, (0, 9), colours="#4f86a0").tones(PLAIN)
        assert len({colour for colour, _ in tones}) == 3

    @pytest.mark.parametrize(
        ("told", "message"),
        [
            ({"steps": ()}, "steps rise"),
            ({"steps": (200, 200)}, "steps rise"),
            ({"steps": (1, 2), "colours": ("#ffffff",)}, "2 steps make 3 tints, and there are"),
            ({"steps": (1,), "of": "PER"}, "none of this land is on this map"),
        ],
        ids=["none", "level", "colours", "off-the-map"],
    )
    def test_tints_that_stand_for_nothing_are_refused(self, told, message: str) -> None:
        """The message says what is wrong."""
        with pytest.raises(ValueError, match=message):
            Tints(AFRICA, NORTHWARD, **told)


class TestSampled:
    """A surface under every pixel of a sheet."""

    @pytest.mark.parametrize("scale", [1.0, 0.5], ids=["print", "proof"])
    def test_a_pixel_has_the_number_of_its_place(self, scale: float) -> None:
        """The surface that is its own latitude is the latitude that the map reads at each pixel's middle."""
        sheet = Sheet(w=round(640 * scale), h=round(640 * scale), gran_px=3, scale=scale)
        got = sampled(AFRICA, NORTHWARD, sheet)
        assert got.shape == (sheet.h, sheet.w)
        for x, y in ((100, 200), (400, 330)):
            lat = AFRICA.read([(x + 0.5 / scale, y + 0.5 / scale)])[1][0]
            assert got[round(y * scale), round(x * scale)] == pytest.approx(100 * lat, abs=1)

    def test_past_the_edge_of_the_earth_there_is_none(self) -> None:
        """The corner of a sheet with a globe on it is NaN, and its middle is not."""
        globe = MapPanel.globe(BOX, over=(20, 0))
        got = sampled(globe, NORTHWARD, Sheet(w=640, h=640, gran_px=3))
        assert np.isnan(got[30, 30])
        assert got[320, 320] == pytest.approx(0, abs=20)


@pytest.mark.parametrize(
    "part",
    [Tints, ReliefWash, Hachures, Isolines],
    ids=["Tints", "ReliefWash", "Hachures", "Isolines"],
)
def test_a_country_moved_on_the_map_may_have_heights_on_it(part) -> None:
    """A map whose ground in dispute is given by name takes each part that lies on heights, and lays them as any map does."""
    panel = MapPanel.of(BOX, "Africa", disputed={"Somaliland": "Somalia"})
    told = {Tints: {"steps": (0, 1000)}, Isolines: {"levels": (0, 1000)}}.get(part, {})
    drawn = part(panel, NORTHWARD, **told).drawn(PLAIN)
    assert drawn.colours or drawn.lines
