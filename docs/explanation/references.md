# References

The sources behind each technique pyntpot implements: per technique, its key, its canonical source, the work read while designing it, and the code that carries it out.

Each source was fetched and checked on the date its status shows; the status says how, and a line without one cites no new source.

A docstring names an entry by its key, in the line ``Source: `<key>` in docs/explanation/references.md.``

## `kubelka-munk` Kubelka-Munk glazing

- Canonical source: Kubelka; Munk (1931). *Zeitschrift für technische Physik* 12, 593. [verified-via-index: cited in the reference list of Kubelka 1948, https://doi.org/10.1364/JOSA.38.000448, whose Optica page 200 shows its title, author and year, by first author, year, journal, volume and first page; second author from the design record; title, initials and last page in no fetched record, so not cited; 2026-10-07]
- Design input: Curtis, C. J.; Anderson, S. E.; Seims, J. E.; Fleischer, K. W.; Salesin, D. H. (1997, year from the design record, not shown on the page). Computer-Generated Watercolor. https://grail.cs.washington.edu/projects/watercolor/paper_small.pdf [verified: PDF 200, title and every author in the text; 2026-10-07]
- Design input: Van Laerhoven, T.; Van Reeth, F. (2005). Real-time simulation of watery paint. *Computer Animation and Virtual Worlds* 16(3-4), 429-439. https://doi.org/10.1002/cav.95 [verified-via-index: Crossref record by bibliographic search, publisher page 403 challenge; 2026-10-07]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.compositing.km_rt`, `pyntpot.ink.compositing.km_plate`

## `multiply-compositing` multiply compositing

- Canonical source: W3C (2024). Compositing and Blending Level 1. W3C Candidate Recommendation Draft, 21 March 2024. https://www.w3.org/TR/compositing-1/ [verified: page 200, title and w3c-state W3C Candidate Recommendation Draft, updated 2024-03-21; 2026-10-07]
- Design input: Watson, Z. (Stamen Design) (2012). Watercolor Process. https://stamen.com/watercolor-process-3dd5135861fe/ [verified: page 200 with its pinned words, published 2012-03-26; 2026-10-07]
- Design input: Osman (osmanyy.com) (2025). Risograph.css. https://osmanyy.com/projects/risograph-css/ [verified: page 200 with its pinned words, published 2025-07-03; 2026-10-07]
- Implemented in: `pyntpot.ink.compositing.multiply_plate`, `pyntpot.ink.compositing.composite`, `pyntpot.maps.compose_steps.painted_map`

## `zhang-suen` Zhang-Suen thinning

- Canonical source: Zhang, T. Y.; Suen, C. Y. (1984). A fast parallel algorithm for thinning digital patterns. *Communications of the ACM* 27(3), 236-239. https://doi.org/10.1145/357994.358023 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.letters.skeleton.thin`

## `douglas-peucker` Douglas-Peucker simplification

- Canonical source: DOUGLAS, D. H.; PEUCKER, T. K. (1973). ALGORITHMS FOR THE REDUCTION OF THE NUMBER OF POINTS REQUIRED TO REPRESENT A DIGITIZED LINE OR ITS CARICATURE. *Cartographica* 10(2), 112-122. https://doi.org/10.3138/FM57-6770-U75U-7727 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.polyline.simplify`, `pyntpot.ink.line_geometry.thinned`

## `chaikin` Chaikin corner cutting

- Canonical source: Chaikin, G. M. (1974). An algorithm for high-speed curve generation. *Computer Graphics and Image Processing* 3(4), 346-349. https://doi.org/10.1016/0146-664X(74)90028-8 [verified-via-index: Crossref record, publisher page 200 stub without authors; 2026-10-07]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.polyline.smooth`

## `catmull-rom` Catmull-Rom spline

- Canonical source: Catmull, E.; Rom, R. (1974). A CLASS OF LOCAL INTERPOLATING SPLINES. *Computer Aided Geometric Design*, 317-326. https://doi.org/10.1016/B978-0-12-079050-0.50020-5 [verified-via-index: Crossref record, publisher page 200 stub without authors; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.ink.curves.spline`

## `centripetal-catmull-rom` centripetal Catmull-Rom curve

- Canonical source: Yuksel, C.; Schaefer, S.; Keyser, J. (2011). Parameterization and applications of Catmull-Rom curves. *Computer-Aided Design* 43(7), 747-755. https://doi.org/10.1016/j.cad.2010.08.008 [verified-via-index: Crossref record; 2026-12-27]
- Implemented in: `pyntpot.ink.tuft_path._curve`

## `monotone-cubic` monotone piecewise cubic interpolation

- Canonical source: Fritsch, F. N.; Butland, J. (1984). A Method for Constructing Local Monotone Piecewise Cubic Interpolants. *SIAM Journal on Scientific and Statistical Computing* 5(2), 300-304. https://doi.org/10.1137/0905021 [verified-via-index: Crossref record; 2026-12-27]
- Implemented in: `pyntpot.ink.tuft_path.values_at`

## `marching-squares` marching squares contours

- Canonical source: Lorensen, W. E.; Cline, H. E. (1987). Marching cubes: A high resolution 3D surface construction algorithm. *ACM SIGGRAPH Computer Graphics* 21(4), 163-169. https://doi.org/10.1145/37402.37422 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.maps.contours.marching_squares`, `pyntpot.ink.mask_tracing.traced`, `pyntpot.ink.level_tracing.level_lines`
- Note: the 2-D case. `pyntpot.ink.mask_tracing.traced` rings what a coverage mask covers, by whole arrays, and `pyntpot.ink.level_tracing.level_lines` follows a level of any field in the same way; `pyntpot.maps.contours.marching_squares` traces one level's contour polylines through the square cells of a grid of samples, each crossing interpolated linearly along a cell edge.

## `lanczos` Lanczos reduction

- Canonical source: Duchon, C. E. (1979). Lanczos Filtering in One and Two Dimensions. *Journal of Applied Meteorology* 18(8), 1016-1022. https://doi.org/10.1175/1520-0450(1979)018<1016:LFIOAT>2.0.CO;2 [verified-via-index: Crossref record, publisher page 403; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.ink.pad._reduce`, `pyntpot.maps.compose_steps.painted_map`, `pyntpot.maps.compose_steps.route`, `pyntpot.maps.compose_steps.paste_labels`
- Note: the filter is applied through Pillow: each site resizes with `Image.Resampling.LANCZOS` and computes no window of its own.

## `value-noise` value noise

- Canonical source: Lewis, J. P. (1989). Algorithms for solid noise synthesis. *ACM SIGGRAPH Computer Graphics* 23(3), 263-270. https://doi.org/10.1145/74334.74360 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.ink.noise.value_noise`, `pyntpot.ink.noise._value_noise_at`, `pyntpot.ink.tip.fbm1`, `pyntpot.ink.batch_fields.noise_along`, `pyntpot.ink.displacement.displacement`

## `fbm` fractional Brownian motion

- Canonical source: Mandelbrot, B. B.; Van Ness, J. W. (1968). Fractional Brownian Motions, Fractional Noises and Applications. *SIAM Review* 10(4), 422-437. https://doi.org/10.1137/1010093 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.ink.noise.fbm`, `pyntpot.ink.noise.fbm_aniso`, `pyntpot.ink.tip.fbm1`, `pyntpot.ink.batch_fields.noise_along`

## `chamfer-distance` chamfer distance transform

- Canonical source: Borgefors, G. (1986). Distance transformations in digital images. *Computer Vision, Graphics, and Image Processing* 34(3), 344-371. https://doi.org/10.1016/S0734-189X(86)80047-0 [verified-via-index: Crossref record, publisher page 200 stub without authors; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.ink.noise.chamfer_distance`
- Note: the code's two-pass mask uses weights 1 and 1.41421356 (`pyntpot.ink.noise.chamfer_distance`), one sweep down the rows and one back up.

## `distance-transform` exact distance by the lowest parabola

- Canonical source: Felzenszwalb, P. F.; Huttenlocher, D. P. (2012). Distance Transforms of Sampled Functions. *Theory of Computing* 8, 415-428. https://doi.org/10.4086/toc.2012.v008a019 [verified: the journal's page 200, authors, title, volume and pages in its citation tags; 2026-12-27]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.nearest_seed.nearest_seed`, `pyntpot.ink.field_distances.edge_distance`, `pyntpot.ink.field_distances.line_distances`
- Note: the source finds the least distance along each row in turn. Here the parabolas of every row are worked through together, a column at a time, and what comes back is the place of the nearest seed.

## `antialiased-distance` distance to an edge between pixels

- Canonical source: Gustavson, S.; Strand, R. (2011). Anti-aliased Euclidean distance transform. *Pattern Recognition Letters* 32(2), 252-257. https://doi.org/10.1016/j.patrec.2010.08.010 [verified-via-index: Crossref record by bibliographic search; the paper itself not read; 2026-12-27]
- Design input: the canonical source above, its title and record only.
- Implemented in: `pyntpot.ink.field_distances.edge_distance`
- Note: the idea taken is that a pixel's coverage and the mask's slope say where in it the edge lies. The slope here is the steeper side's, held to one pixel, which is this library's own choice.

## `box-blur` Gaussian by three box passes

- Canonical source: Wells, W. M. (1986). Efficient Synthesis of Gaussian Filters by Cascaded Uniform Filters. *IEEE Transactions on Pattern Analysis and Machine Intelligence* PAMI-8(2), 234-239. https://doi.org/10.1109/TPAMI.1986.4767776 [verified-via-index: Crossref record, publisher page 202 with an empty body; 2026-10-07]
- Design input: Watson, Z. (Stamen Design) (2012). Watercolor Process. https://stamen.com/watercolor-process-3dd5135861fe/ [verified: page 200 with its pinned words, published 2012-03-26; 2026-10-07]
- Implemented in: `pyntpot.ink.noise.blur`

## `hillshade` hillshade from slope and aspect

- Canonical source: Horn, B. K. P. (1981). Hill shading and the reflectance map. *Proceedings of the IEEE* 69(1), 14-47. https://doi.org/10.1109/PROC.1981.11918 [verified-via-index: Crossref record, publisher page 202 with an empty body; 2026-10-07]
- Design input: the canonical source above.
- Implemented in: `pyntpot.maps.relief._shade`
- Note: slope and aspect come from `numpy.gradient` central differences (`pyntpot.maps.relief._shade`).

## `hachures` hachures down the slope

- Canonical source: Imhof, E. (2007). Cartographic Relief Presentation. ESRI Press. ISBN 9781589480261. [verified-via-index: OpenLibrary ISBN record 9781589480261 and author record OL1273097A; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.maps.relief_strokes.hachures`, `pyntpot.ink.row_hatching.hatch_rows`
- Note: `pyntpot.ink.row_hatching.hatch_rows` lays the strokes in rows, each between two heights, as the source describes; `pyntpot.maps.relief_strokes.hachures` seeds them on a grid.

## `midpoint-displacement` recursive midpoint displacement

- Canonical source: Fournier, A.; Fussell, D.; Carpenter, L. (1982). Computer rendering of stochastic models. *Communications of the ACM* 25(6), 371-384. https://doi.org/10.1145/358523.358553 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: Hobbs, T. (2017). A Guide to Simulating Watercolor Paint with Generative Art. https://www.tylerxhobbs.com/words/a-guide-to-simulating-watercolor-paint-with-generative-art [verified: page 200 with its pinned words, 2017 in the body; 2026-10-07]
- Design input: Hultman, A. (axelinternet) (2018, last commit, approximate). p5-watercolor. https://github.com/axelinternet/p5-watercolor [maintainer-checked: run log 2026-10-07, owner axelinternet (Axel Hultman), About and README p5 implementation of Tyler Hobbs generative watercolor simulation, last commit about 2018; own page 403; route 5 matched, git ls-remote exit 0 at a3e995a and raw README 200, "p5 implementation of Typer Hobbs generative watercolor simulation"; 2026-10-07]
- Implemented in: `pyntpot.ink.raster.deform_ring`, `pyntpot.ink.polyline.deform_line`

## `edge-darkening` edge darkening as outward flow

- Canonical source: Curtis, C. J.; Anderson, S. E.; Seims, J. E.; Fleischer, K. W.; Salesin, D. H. (1997). Computer-generated watercolor. *Proceedings of the 24th annual conference on Computer graphics and interactive techniques - SIGGRAPH '97*, 421-430. https://doi.org/10.1145/258734.258896 [verified-via-index: Crossref record, publisher page 403 Cloudflare block; 2026-10-07]
- Design input: the canonical source above.
- Design input: Bousseau, A.; Kaplan, M.; Thollot, J.; Sillion, F. X. (2006). Interactive watercolor rendering with temporal coherence and abstraction. *Proceedings of the 4th international symposium on Non-photorealistic animation and rendering*, 141-149. https://doi.org/10.1145/1124728.1124751 [verified-via-index: Crossref record by bibliographic search, publisher page 403 challenge; 2026-10-07]
- Design input: Watson, Z. (Stamen Design) (2012). Watercolor Process. https://stamen.com/watercolor-process-3dd5135861fe/ [verified: page 200 with its pinned words, published 2012-03-26; 2026-10-07]
- Implemented in: `pyntpot.ink.washing.flow_edge`, `pyntpot.ink.washing.wash`, `pyntpot.ink.cell_washing.wash_cells`, `pyntpot.ink.crisp_washing.lay_crisp`

## `backruns` backruns (blooms)

- Canonical source: Curtis, C. J.; Anderson, S. E.; Seims, J. E.; Fleischer, K. W.; Salesin, D. H. (1997). Computer-generated watercolor. *Proceedings of the 24th annual conference on Computer graphics and interactive techniques - SIGGRAPH '97*, 421-430. https://doi.org/10.1145/258734.258896 [verified-via-index: Crossref record, publisher page 403 Cloudflare block; 2026-10-07]
- Design input: the canonical source above.
- Design input: Deegan et al. Coffee-ring drying, named in the design record without a title. [named-only: deegan-coffee-ring; 2026-10-07]
- Design input: A 2019 arXiv study of watercolour drying patterns, named in the design record without a title. [named-only: arxiv-watercolour-drying; 2026-10-07]
- Implemented in: `pyntpot.ink.bloom.bloom`

## `granulation` granulation following the paper

- Canonical source: Curtis, C. J.; Anderson, S. E.; Seims, J. E.; Fleischer, K. W.; Salesin, D. H. (1997). Computer-generated watercolor. *Proceedings of the 24th annual conference on Computer graphics and interactive techniques - SIGGRAPH '97*, 421-430. https://doi.org/10.1145/258734.258896 [verified-via-index: Crossref record, publisher page 403 Cloudflare block; 2026-10-07]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.sheet.Sheet.pits`, `pyntpot.ink.washing.wash`, `pyntpot.ink.washing.settle`, `pyntpot.ink.wet_drying`

## `shallow-water` the shallow-water pass

- Canonical source: Curtis, C. J.; Anderson, S. E.; Seims, J. E.; Fleischer, K. W.; Salesin, D. H. (1997). Computer-generated watercolor. *Proceedings of the 24th annual conference on Computer graphics and interactive techniques - SIGGRAPH '97*, 421-430. https://doi.org/10.1145/258734.258896 [verified-via-index: Crossref record, publisher page 403 Cloudflare block; 2026-10-07]
- Design input: the canonical source above.
- Design input: Lee. Wet-on-wet painting, named in the design record without a title. [named-only: lee-wet-on-wet; 2026-10-07]
- Design input: WetBrush, a lattice-Boltzmann painting work, named in a survey list in the design record without a title. [named-only: wetbrush; 2026-10-07]
- Implemented in: `pyntpot.ink.shallow_water.shallow_water`

## `wet-area-bleed` bleed inside a shared wet-area map

- Canonical source: Luft, T.; Deussen, O. (2006). Real-time watercolor illustrations of plants using a blurred depth test. *Proceedings of the 4th international symposium on Non-photorealistic animation and rendering*, 11-20. https://doi.org/10.1145/1124728.1124732 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: Curtis, C. J.; Anderson, S. E.; Seims, J. E.; Fleischer, K. W.; Salesin, D. H. (1997, year from the design record, not shown on the page). Computer-Generated Watercolor. https://grail.cs.washington.edu/projects/watercolor/paper_small.pdf [verified: PDF 200, title and every author in the text; 2026-10-07]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.washing.wash`, `pyntpot.maps.painter.cover.wet_field`

## `bristle-brush` bristle brush tip and stamp

- Canonical source: Strassmann, S. (1986). Hairy brushes. *ACM SIGGRAPH Computer Graphics* 20(4), 225-232. https://doi.org/10.1145/15886.15911 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: Chu, N. S.-H.; Tai, C.-L. (2005). MoXi: real-time ink dispersion in absorbent paper. *ACM SIGGRAPH 2005 Papers*, 504-511. https://doi.org/10.1145/1186822.1073221 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: Baxter, W. V.; Lin, M. C. (2004). A versatile interactive 3D brush model. *12th Pacific Conference on Computer Graphics and Applications, 2004. PG 2004. Proceedings.*, 316-325. https://doi.org/10.1109/pccga.2004.1348363 [verified-via-index: Crossref record by bibliographic search, issued null, year from the container title PG 2004, publisher page 202 with an empty body; 2026-10-07]
- Implemented in: `pyntpot.ink.stamping.stamp`, `pyntpot.ink.stamping.stamp_along`, `pyntpot.ink.stamping_batch.stamp_many`, `pyntpot.ink.tuft_marking.brush_mark`

## `nib` pen nib stroke

- Canonical source: Nearest published work: Strassmann, S. (1986). Hairy brushes. *ACM SIGGRAPH Computer Graphics* 20(4), 225-232. https://doi.org/10.1145/15886.15911 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.letters.nib.nib_plate`, `pyntpot.letters.nib.nib_rgba`
- Note: the marks are laid through the library's bristle ink pad (`pyntpot.ink.pad.InkPad`); this library's own are the broad-nib width, which follows the angle between the stroke and the nib (`pyntpot.letters.pen_profile.pen_profile`), the optional backing wash under the marks that ask for one, and each ink's layer composited normally over the last rather than multiplied.

## `label-placement` label placement (clearance, set along a line, one name a place)

- Canonical source: Imhof, E. (1975). Positioning Names on Maps. *The American Cartographer* 2(2), 128-144. https://doi.org/10.1559/152304075784313304 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.maps.lettering.placement.place`

## `ink-reservoir` per-bristle ink reservoir with reload

- Canonical source: Baxter, W. V.; Lin, M. C. (2004). A versatile interactive 3D brush model. *12th Pacific Conference on Computer Graphics and Applications, 2004. PG 2004. Proceedings.*, 316-325. https://doi.org/10.1109/pccga.2004.1348363 [verified-via-index: Crossref record by bibliographic search, issued null, year from the container title PG 2004, publisher page 202 with an empty body; 2026-10-07]
- Design input: Chu, N. S.-H.; Tai, C.-L. (2005). MoXi: real-time ink dispersion in absorbent paper. *ACM SIGGRAPH 2005 Papers*, 504-511. https://doi.org/10.1145/1186822.1073221 [verified-via-index: Crossref record, publisher page 403 challenge; 2026-10-07]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.deposit.spend`

## `pigment-separation` pigment separation into the paper's pits

- Canonical source: Curtis, C. J.; Anderson, S. E.; Seims, J. E.; Fleischer, K. W.; Salesin, D. H. (1997). Computer-generated watercolor. *Proceedings of the 24th annual conference on Computer graphics and interactive techniques - SIGGRAPH '97*, 421-430. https://doi.org/10.1145/258734.258896 [verified-via-index: Crossref record, publisher page 403 Cloudflare block; 2026-10-07]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.washing.separated`

## `porous-medium` pigment run through a wet wash

- Canonical source: Vazquez, J. L. (2006). The Porous Medium Equation. Oxford University Press. https://doi.org/10.1093/acprof:oso/9780198569039.001.0001 [verified-via-index: Crossref record; 2026-12-27]
- Design input: original design reading not recorded; the canonical source stands in.
- Implemented in: `pyntpot.ink.charging.charge`
- Note: the code works on a grid coarser than the plate, holds the drops at their own strength for the first part of the run, and stops after a set number of steps.

## `streamlines` evenly spaced streamlines

- Canonical source: Jobard, B.; Lefer, W. (1997). Creating Evenly-Spaced Streamlines of Arbitrary Density. *Visualization in Scientific Computing '97*, Eurographics, 43-55. https://doi.org/10.1007/978-3-7091-6876-9_5 [verified-via-index: Crossref record, publisher page 503; 2026-12-27]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.hatching.hatch`
- Note: the code starts strokes at random over the plate, not from the sides of the last one, and its spacing varies with the tone.

## `poisson-disc` dots kept apart

- Canonical source: Cook, R. L. (1986). Stochastic Sampling in Computer Graphics. *ACM Transactions on Graphics*, 5(1), 51-72. https://doi.org/10.1145/7529.8927 [verified-via-index: Crossref record; 2026-12-27]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.stippling.stipple`
- Note: the code throws darts, as the source does, at places drawn once at random, and the distance kept grows as the tone pales.

## `thin-film` a film of water run over a held bed

- Canonical source: Curtis, C. J.; Anderson, S. E.; Seims, J. E.; Fleischer, K. W.; Salesin, D. H. (1997). Computer-generated watercolor. *Proceedings of the 24th annual conference on Computer graphics and interactive techniques - SIGGRAPH '97*, 421-430. https://doi.org/10.1145/258734.258896 [verified-via-index: Crossref record, publisher page 403 Cloudflare block; 2026-10-07]
- Design input: Chu, N. S.-H.; Tai, C.-L. (2005). MoXi: real-time ink dispersion in absorbent paper. *ACM Transactions on Graphics*, 24(3), 504-511. https://doi.org/10.1145/1073204.1073221 [verified-via-index: Crossref record, which gives the title as MoXi alone; 2026-12-27]
- Implemented in: `pyntpot.ink.wet_flow`, `pyntpot.ink.wet_burst`, `pyntpot.ink.wet_wash.WetWash`
- Note: the code moves water by the slope of its surface and keeps no velocity, so it does not solve the shallow-water equations of the first source; on absorbent paper it lets the same film into the sheet, and does not solve the lattice equations of the second. The eddies that draw a drop out are a look, and no source gives them.

## `edge-pinning` pigment carried to a held edge as it dries

- Canonical source: Deegan, R. D.; Bakajin, O.; Dupont, T. F.; Huber, G.; Nagel, S. R.; Witten, T. A. (1997). Capillary flow as the cause of ring stains from dried liquid drops. *Nature*, 389, 827-829. https://doi.org/10.1038/39827 [verified-via-index: Crossref record; 2026-12-27]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.wet_flow`, `pyntpot.ink.wet_drying`
- Note: the code dries a film faster near its edge by a set factor, where the source derives the rate.

## `pigment-behaviour` how each pigment granulates, stains, blossoms and spreads

- Canonical source: MacEvoy, B. (2015). handprint: colormaking attributes. https://www.handprint.com/HP/WCL/waterb.html, and its sister pages `watere`, `waterg`, `waterr`, `waterw` and `watery` [verified: pages 200, revised 07.I.2015, the key defines each rating from 0 to 4; 2026-12-27]
- Design input: the canonical source above.
- Implemented in: `pyntpot.ink.pigment_behaviour`
- Note: a rating is the source's over 4, averaged over the paints rated. Rows that were not rated say so in the table.

## Read during design, no technique here

- Read during design: Stadia Maps (n.d.). Stamen Watercolor. https://docs.stadiamaps.com/map-styles/stamen-watercolor/ [verified: page 200 with its pinned words; 2026-10-07]
- Read during design: ICA Commission on Map Design (2014). MapCarte 95/365: Pictorial Guide to the Lakeland Fells by Alfred Wainwright, 1955-1966. https://mapdesign.icaci.org/2014/04/mapcarte-95365-pictorial-guide-to-the-lakeland-fells-by-alfred-wainwright-1955-1966/ [verified: page 200 with its pinned words, 2014 in the body; 2026-10-07]
- Read during design: Nelson, J. (Adventures in Mapping) (2024). Tolkien Style Maps in a GIS: part 3, Water. https://adventuresinmapping.com/2024/02/14/7595/ [verified: page 200 with its pinned words, published 2024-02-14; 2026-10-07]
- Read during design: Urban Sketching World (n.d.). Urban Sketching Examples: Line and Wash. https://urbansketchingworld.com/line-and-wash/ [verified: page 200 with its pinned words; 2026-10-07]
- Read during design: Bugbee, L. (2014). Illustrated Wedding Maps. https://thepostmansknock.com/illustrated-wedding-maps/ [maintainer-checked: run log 2026-10-07, Illustrated Wedding Maps, Lindsey Bugbee, 13 March 2014, title, author and year match, process section paywalled; own page 403 challenge; Wayback API 429 after backoff 5, 10, 20, 40 s; snapshot 20261007 connection reset after backoff 5, 10, 20, 40 s; 2026-10-07]
- Read during design: OpenStreetMap via the Overpass API, named in the design record. [named-only: osm-overpass; 2026-10-07]
- Read during design: OSM tagging (landuse, natural, waterway, highway, boundary, historic, tourism, natural=coastline), named in the design record. [named-only: osm-tagging; 2026-10-07]
- Read during design: OpenTopoData SRTM 30 m, named in the design record. [named-only: opentopodata-srtm; 2026-10-07]
- Read during design: Open-Elevation, named in the design record as a fallback. [named-only: open-elevation; 2026-10-07]
- Read during design: Google Fonts: Patrick Hand (vendored, SIL OFL 1.1), named in the design record. [named-only: patrick-hand; 2026-10-07]
- Read during design: Google Fonts: Old Standard, Pinyon Script, Herr Von Muellerhoff and Homemade Apple (carried, their licences beside the README's), named in ADR 0111. [named-only: period-faces; 2026-12-27]
- Read during design: William Playfair's *Commercial and Political Atlas* (1786), Florence Nightingale's diagram of the causes of mortality (1858), Charles Joseph Minard's map of the Russian campaign (1869) and the plates of Ernst Haeckel, for how a plate is lettered; seen as pictures, named only. [named-only: engraved-plates; 2026-12-27]
- Read during design: Hugh Robert Mill, *The English Lakes* (1895), for the depths on the crayon chart, and the charts W. E. B. Du Bois and his students drew for the Paris Exposition of 1900, for its manner. [named-only: lakes-and-exposition; 2026-12-27]
- Read during design: Google Fonts: Caveat, considered and no longer used, named in the design record. [named-only: caveat; 2026-10-07]
- Read during design: SVG filter effects (feTurbulence, feDisplacementMap, feGaussianBlur, feDropShadow), named in the design record. [named-only: svg-filter-effects; 2026-10-07]
- Read during design: CSS mix-blend-mode, named in the design record. [named-only: css-mix-blend-mode; 2026-10-07]
- Read during design: WCAG AA contrast ratios, 3:1 for marks and 4.5:1 for text, named in the design record. [named-only: wcag-aa-contrast; 2026-10-07]
- Read during design: Walk-guide and notebook route maps, National Trust and Ramblers trail leaflets, travel-journal watercolour maps and the Ordnance Survey double-line road style, named only. [named-only: walk-guide-maps; 2026-10-07]
- Read during design: The search terms given to a researcher, named only. [named-only: researcher-search-terms; 2026-10-07]
- Read during design: MapTiler and Stadia notes on Stamen Watercolor, named only; only the Stadia page was read. [named-only: maptiler-stadia-notes; 2026-10-07]
