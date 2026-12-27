"""The paper and the wash: the settings the ink engine paints the paper and lays a wash with.

Key types: `PaperStyle`, the paper, its encoder and the compositing of the
pigment stack over it; `WashStyle`, how a wash wets, bleeds, rims, blooms,
separates and flows once it is down. Both are frozen, keyword-only dataclasses of
plain values, each field documented in the class's `Attributes:` section.

It paints nothing and reads no theme: a group is a value a painter is handed.
The defaults are the default look a map is painted with; the module reads no theme.
The brush settings live in `pyntpot.ink.brush_style`.

Invariants: every field belongs to exactly one style group across the
package; a group never imports anything outside `ink`.
"""

from dataclasses import dataclass, field
from typing import Literal

from pyntpot.ink.colour import Colour, normalise_colours


@dataclass(frozen=True, kw_only=True)
class PaperStyle:
    """The paper: its encoder, grid, texture, seed and the compositing over it.

    Read by the painter for every plate and by the lettering, which lays its
    backing wash on the same paper. Kubelka-Munk glazing and the paper fibre are
    on by default, as the default look paints them; the grid is off.

    Attributes:
        plate_lossless: Write the plates as lossless WebP. On, because lossy WebP is what put the
            two-plateau step in a stroke: it transforms in 4 by 4 blocks and subsamples the chroma
            to half resolution, so a mark three or four render pixels wide has its edge-to-centre
            ramp flattened into a light plateau and a dark one with a jump between them, and its
            paper grain removed. Measured on a woodland plate, wash layer, against the float the
            painter composed: mean error over the ink 0.023 at quality 74 and still 0.008 at quality
            100, blocking ratio 1.15 against 1.01, and on the paper plate a blocking ratio of 2.56
            and 63% of the grain gone. No quality setting fixes it, because the chroma subsampling
            is not a quality setting. Off is the lossy encoder, which uses the two quality numbers
            below; the plates are then about eighteen times smaller.
        webp_quality: The lossy encoder's quality for the wash plate, when `plate_lossless` is off.
        paper_quality: The lossy encoder's quality for the paper plate and the nib plate, when
            `plate_lossless` is off.
        grid: The notebook grid. Off by default.
        grid_spacing_px: The grid's spacing, in display pixels.
        grid_opacity: How strongly the grid's lines darken the paper, 0 to 1.
        paper_hex: The paper's cream, as hex.
        paper_tooth: Paper texture: how strongly the tooth shows.
        paper_worn: How strongly the worn border shows.
        paper_vignette: How strongly the vignette darkens the edge.
        paper_foxing: How strongly the foxing shows.
        paper_edge: How the edge and the foxing look. `"warm"` browns a narrow, uneven edge and
            flecks the sheet with small rust specks; `"classic"` is the grey vignette and the broad
            grey smudges the paper used to have; `"aged"` is an old sheet's: patches toward tan, more
            at some corners and where it was held, and a rim rubbed paler in places. There
            `paper_vignette` is the strength of the patches, 0.15 for a dark sheet and 0.25 for a pale
            one, `paper_worn` that of the rubbed rim, and `paper_foxing` is not read.
        paper_pulp: How strongly the pulp shows: flecks, blotches and fibres lighter and darker than
            the sheet. 0 is none, 0.2 suits a pale toned paper and 0.35 a dark one.
        sheet_seed: The paper's seed, so the same box paints the same paper every time.
        km_glazing: Kubelka-Munk glazing in place of multiply for the pigment stack. Multiply is
            transmission with no scattering, so two washes crossing lose chroma and go grey;
            Kubelka-Munk gives each pigment absorption and scattering derived from what it shows
            over white and over black, and composites the layers optically, so the greens and blues
            keep their hue where they meet.
        km_transparency: The transparency of ink and of any pigment that carries none of its own.
        paper_fibre: One cold-press paper field: a second fibre noise stretched along a sheet-wide
            axis, mixed into the tooth, with granulation then taken from the paper's own height
            rather than an unrelated field. Heavy pigment settles in the pits the dry brush also
            breaks on.
        paper_fibre_mix: The fibre noise's weight in the tooth.
        paper_fibre_stretch: How much longer than it is wide a fibre is.
        paper_fibre_angle: The angle of the grain, in radians.
        paper_fibre_cell_px: The fibre's own cell, in render pixels.
        gran_gamma: How sharply granulation follows the pits. Above 1 the pigment has to reach a
            real hollow before it settles.
    """

    plate_lossless: bool = True
    webp_quality: int = 74
    paper_quality: int = 80
    grid: bool = False
    grid_spacing_px: float = 26.0
    grid_opacity: float = 0.34
    paper_hex: Colour = Colour("#f3ead6")
    paper_tooth: float = 0.085
    paper_worn: float = 0.20
    paper_vignette: float = 0.05
    paper_foxing: float = 0.09
    paper_edge: Literal["aged", "classic", "warm"] = "warm"
    paper_pulp: float = 0.0
    sheet_seed: int = 11
    km_glazing: bool = True
    km_transparency: float = 0.06
    paper_fibre: bool = True
    paper_fibre_mix: float = 0.35
    paper_fibre_stretch: float = 3.0
    paper_fibre_angle: float = 0.42
    paper_fibre_cell_px: float = 4.2
    gran_gamma: float = 1.7

    def __post_init__(self) -> None:
        """Normalise the paper colour to `Colour`, so a plain `str` passed to `replace` is accepted."""
        normalise_colours(self, "paper_hex")


@dataclass(frozen=True, kw_only=True)
class WashStyle:
    """How a laid wash behaves: wet bleed, flow rim, blooms, sea, silhouette, fluid.

    Every switch here is on by default, as the default look paints them.

    Attributes:
        wet_bleed: One wet-area field shared across the land classes, so a wash knows another is
            beside it: inside the union of the cover, neighbours bleed into each other and no class
            boundary carries its own rim. The outer silhouette of the land keeps its edge, which is
            the one that should have it.
        wet_bleed_px: How far the bleed carries, in render pixels.
        wet_bleed_mix: How far the bleed goes inside the wet area.
        wet_rim_drop: How much of the rim the bleed takes away inside the wet area.
        wet_bleed_edge_mult: How far back from the land's outer edge the wet area starts, as a
            multiple of the cover's own rim width. The silhouette of the whole land mass is the one
            edge that should stay hard, so the wet field has to end before it does.
        flow_rim: Edge darkening from an outward flow term rather than mask minus blur. Real edge
            darkening is pigment carried out by evaporation at a pinned contact line: it sits inside
            the wet boundary, decays inward, and is wider on a large wash instead of one width
            everywhere.
        flow_rim_exp: How fast the rim widens with the wash's area. The width is `rim_px` at the
            reference area and grows as area to this power.
        flow_rim_ref_frac: The reference area, as a share of the canvas.
        flow_rim_frac: The distance the rim decays over, as a share of `rim_px`, at that reference
            area. Well under 1, because an exponential has a tail and the mask-minus-blur rim it
            replaces does not.
        blooms: Blooms: a re-wet event with no solver. A second front of liquid pushes deposited
            pigment out into a crenellated ridge, leaving a lighter centre.
        bloom_density: Blooms per wash, against the square root of its area. 0 turns them off
            without turning the flag off.
        bloom_max: The most blooms one wash carries.
        bloom_radius_frac: The bloom's radius as a share of the root of the wash's area.
        bloom_lift: How much pigment the front lifts out of the centre.
        bloom_warp: How far the fbm warps the front off a circle.
        bloom_seed: The seed each wash's bloom seed is keyed from, with the wash's name.
        bloom_strength: How hard a bloom works, as a multiple of `bloom_lift`. A backrun at full
            strength is a demonstration of a backrun; the effect should be present and not the first
            thing the eye lands on.
        sea_variation: Large-scale variation in the sea's pigment strength. A flat sea wash is the
            one place the plate reads as a fill rather than as paint: a real wash over that much
            paper dries in broad paler and deeper patches, with the pigment worked along the shore
            rather than across it.
        sea_variation_cell_m: The size of a patch in the world, in world units, so the same
            sea reads the same on a small box and a large one. Converted at the plate's own world
            units per pixel.
        sea_variation_amount: How far the density swings across those patches, 0 to 1, where 1 is
            plus or minus the wash's own density.
        sea_variation_streak: The streaking that runs along the coast, as its share of the swing.
            Its direction is taken from the coast itself.
        sea_variation_elong: How much longer than wide a streak is.
        sea_variation_band_m: How far out from the shore the streaking still shows, in world units.
        sea_variation_seed: The seed the sea's patches and streaks are drawn from.
        wet_close_px: How wide a gap in the land cover the wet field closes over, in render pixels,
            before it backs off from the land's edge. Measured, not guessed: on a woodland plate the
            classes meet along hairlines of unmapped ground, the median class seam sits 2 px from
            one, and a wet field taken from the raw union is therefore punched full of holes exactly
            where two washes meet. At 5 px the share of seam that is wet goes from 0.00 to 0.58
            while the dry share of the painting moves 0.148 to 0.140, so the land's outer
            silhouette is where it was. 0 is the union as it stands.
        silhouette_deform: Recursive midpoint deformation of the land cover's own outlines before
            they are rasterised. The wash edge is a blurred mask thresholded against two noise
            scales, so every edge wobbles at the same two frequencies and none of them stays sharp.
            Displacing the polygon instead, with a variance carried per segment and randomised into
            each child, gives an outline that is loose in one place and tight in the next. It costs
            polygon work rather than pixel work. The surveyed coast and the lakes are not deformed:
            that edge is a fact, not a brush stroke.
        silhouette_deform_amount: One displacement as a share of the segment it sits on, at the
            first round.
        silhouette_deform_decay: How much of that displacement each round hands its children.
        silhouette_deform_depth: How many rounds of midpoint displacement. Each doubles the ring's
            point count, so this is also the cost.
        silhouette_deform_max_m: A ceiling on one displacement, in world units: a floor, and a
            multiple of the plate's own world units per render pixel, so a long straight field
            boundary is not thrown across the canvas on a wide box.
        silhouette_deform_min_px: Where the recursion stops, in render pixels: a segment shorter
            than this is already below the wash's own edge noise.
        silhouette_deform_seed: The seed the displacements are drawn from.
        pigment_separation: Two-pigment washes. A real wood green is not one pigment: it is a
            staining green with a heavier blue-black in it, and the two separate as the wash dries,
            the heavy one settling into the paper's tooth while the light one floats over it.
            Curtis' pigment separation, as one extra layer per class rather than a second solver. It
            is meant to be read through `km_glazing`, which is what keeps the two hues apart where
            they lie over each other.
        separation_pigments: The second pigment per class, over white. Only the classes named here
            separate; anything else stays the one wash it was.
        separation_share: How much of the wash's density the heavy pigment carries.
        separation_gamma: How sharply the heavy pigment follows the pits. Above the granulation's
            gamma, because a pigment that settles out has to reach a real hollow.
        separation_transparency: What the heavy pigment shows over black, as a share of over white.
            A blue-black stains, so it is low.
        fluid_pass: One bounded shallow-water pass over the whole canvas, on a coarse grid:
            velocities from the pressure gradient, a fixed number of relaxation iterations rather
            than a convergence test, the outward flow at the wet boundary, then pigment advected and
            deposited. It buys directional drying and edge darkening that varies around a shape, in
            one pass shared by every class. It modulates the densities the painter already has and
            never becomes them, so a failure degrades to the plate without it.
        fluid_grid: How much smaller than the plate the grid is. Quarter resolution is what the cost
            allows; full resolution is several seconds.
        fluid_steps: Steps. A count and not a tolerance: that is what keeps the pass deterministic.
        fluid_relax: Relaxation iterations inside a step, a count for the same reason.
        fluid_amount: How far the deposit moves a density, either way.
        fluid_gran: How much the settling follows the paper's own height.
        fluid_seed: The seed the pass draws from.
    """

    wet_bleed: bool = True
    wet_bleed_px: float = 20.0
    wet_bleed_mix: float = 0.7
    wet_rim_drop: float = 1.0
    wet_bleed_edge_mult: float = 2.2
    flow_rim: bool = True
    flow_rim_exp: float = 0.125
    flow_rim_ref_frac: float = 0.02
    flow_rim_frac: float = 0.38
    blooms: bool = True
    bloom_density: float = 1.0
    bloom_max: int = 5
    bloom_radius_frac: float = 0.17
    bloom_lift: float = 0.45
    bloom_warp: float = 0.45
    bloom_seed: int = 57
    bloom_strength: float = 0.65
    sea_variation: bool = True
    sea_variation_cell_m: float = 600.0
    sea_variation_amount: float = 0.5
    sea_variation_streak: float = 0.45
    sea_variation_elong: float = 6.0
    sea_variation_band_m: float = 420.0
    sea_variation_seed: int = 73
    wet_close_px: float = 5.0
    silhouette_deform: bool = True
    silhouette_deform_amount: float = 0.26
    silhouette_deform_decay: float = 0.55
    silhouette_deform_depth: int = 4
    silhouette_deform_max_m: tuple[float, float] = (16.0, 3.0)
    silhouette_deform_min_px: float = 1.6
    silhouette_deform_seed: int = 73
    pigment_separation: bool = True
    separation_pigments: dict[str, Colour] = field(
        default_factory=lambda: {"wood": Colour("#6e7f8b")}
    )
    separation_share: float = 0.05
    separation_gamma: float = 2.2
    separation_transparency: float = 0.07
    fluid_pass: bool = True
    fluid_grid: int = 4
    fluid_steps: int = 40
    fluid_relax: int = 4
    fluid_amount: float = 0.051429
    fluid_gran: float = 0.6
    fluid_seed: int = 41

    def __post_init__(self) -> None:
        """Normalise the separation pigments to `Colour`, so a plain `str` passed to `replace` is accepted."""
        normalise_colours(self, "separation_pigments")
