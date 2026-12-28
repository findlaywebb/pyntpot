# 040: plan

ADR **0120** is written first. It amends 0115 (the registry's keys, what `docs/pictures/` holds, a budget for a detail inside the ones there are) and 0034 (the site's
pages outside the theme, and a second publish). The prototype is outside the repository, at `/tmp/claude-0/s/892745423540/scratchpad/gallery-work/`, called P here; its built site is
`/tmp/claude-0/s/892745423540/scratchpad/gallery/site/`. A plan review has passed, with the changes that are now in this text.

## Where this differs from the brief, and why

1. **The hook is `tests/gallery_hook.py`, not under `docs/hooks/`.** `docs/` is what MkDocs publishes, and ruff, ty and the 400-line test do not look there. In `tests/` every gate already
   applies. `tests/support/reference_defaults.py` is a precedent. MkDocs puts a hook's folder on the path while it loads it, so `support` is found with no setting (tried).
2. **Three readings, not five.** One function walking a chart's parts does not work: of 18 scripts that build a `Chart`, 14 were caught as they handed it over, and one of those (`house_and_wages`) still holds numbers in its parts. The rest hold
   finished shapes. Four paint before that call and were not looked at. Five were proved from the scripts' scales. The eggs and Saturn letter the same numbers beside each egg and globe, so a reading there shows nothing new, and both are cut.
3. **Fifteen pictures to hang, not fourteen.** `hereditary_stature` has its label and was never hung. Fourteen need labels.
4. **A stale picture's tiles stay up** while its committed file is the one they were painted for. Otherwise a change to the engine that moves no pixel takes every close view off the site for an hour.
5. **Not "plates".** In `GLOSSARY.md` a plate is one painted raster layer. The index has the addresses `pictures/by-room/` and `pictures/painted-with/`.

**Cut from the prototype:** all colour; the "Twice as large" button and its keys, since enlarged pixels show nothing and a pinch does it; related pictures chosen by rule, with no written reason; the dark
wall. The page keeps one pale wall in both of the site's schemes, `color-scheme: light`.

## Budgets, at 76 pictures

| | Bytes |
| --- | --- |
| `GALLERY_BYTES` | 25,000,000 |
| Pictures and thumbnails now | 12,550,530 |
| Left | 12,449,470 |
| 22 details, at most 250,000 each (mean in P: 167,000) | 5,500,000 at worst, about 3,700,000 |
| 7 rooms' names, at most 25,000 each (P: 12,000 to 20,000) | about 110,000 |
| Left for new pictures, at 165,000 each | about 8,600,000, or 50 pictures |

Details count in their family's 4,500,000 too. `data-by-hand` has 1,491,132 left and is the tight one, so it has **four** details and keeps room for about five pictures. After that it needs a second family, not a bigger
budget, and ADR 0120 says so. Others: astronomy 3, natural history 4, East Asian ink 3, abstracts 3, showpieces 1, atlas 4. No picture has two. There is no limit on their number but the budgets.

## How it works

**The hook** (`on_files`, `on_page_content`, `on_env`, `on_post_page`, `on_post_build`), tried on the real site with `--strict`, all but the last: exit 0, 19 s.

- `on_files` reads the families again and empties what the hook kept from the last build, so that `mkdocs serve` is never stale. It adds `pictures/<family>/<name>/index.html` for each picture, and the two indexes, as generated files.
- `on_page_content` keeps what MkDocs rendered of each picture's part of the Markdown page, split at its `<h2 id>`. So `how` and `data` are rendered once, by MkDocs, with its link check. No second Markdown library.
  A relative link in a part gains one `../` on the picture's own page.
- `on_env` fills the added files. `on_post_page` returns the hung page in place of the themed one, and **raises if an id in `page.toc` is not in it**.
- `on_post_build` copies tiles, stages and the lettering face (`OldStandard-Regular.ttf`, from `src/pyntpot/letters/fonts/`) into the site, with its licence, `LICENSE-FONT-OLD-STANDARD`, beside it.
- **The bar**: the name at its left leads to the site's home, and the gallery's first page has a link of its own beside it, then the rooms and the index. Nobody is shut in the gallery.
- Search is built from the Markdown: 100 entries of the gallery in the trial, all landing on an id that exists, none lost. A result opens the room at the picture. `navigation.instant` must stay off.

**The rule** for what nobody has hung, after the walls hung by hand (P `build.py`, `by_rule`): wider than 1.55 hangs alone; three tall ones hang together; otherwise two of the most unlike shapes.

**The painted folder**, `.gallery-painted/`, ignored by git. B writes it, A reads it, either works without the other:

```
.gallery-painted/<name>/stamp.json
.gallery-painted/<name>/tiles/<column>-<row>.webp     512 px, less at the right and the foot
.gallery-painted/<name>/stages/00.webp ...            1,400 px wide, 4 to 14 of them, or none
```

`stamp.json`: `{"inputs": sha256, "picture": sha256, "size": [w, h], "stages": ["paper_plate", "wash", ...]}`. `inputs` is of the script, the kits it reaches, the files it `reads`, `src/pyntpot`, `uv.lock` and the painter's own
modules: when it differs, paint again. `picture` is of the committed WebP: when it differs, do not show. The stamp is **written last**, and a folder without one is not read.

## The publish

One workflow, `docs-site.yml`, in four jobs. A pull request runs the first alone.

| Job | Needs | Runs when | Does |
| --- | --- | --- | --- |
| `build` | | always | restores the cache, read only, but on a pull request; builds; uploads the site. Outputs `artifact` and `restored`, the key it restored |
| `deploy` | `build` | a push to `main` | the head check, then `deploy-pages` |
| `paint` | `build` | a push to `main` | restores, paints what is missing or stale, saves; builds and uploads if it painted anything **or** its restored key is not `build`'s. Outputs `artifact`, empty when there is nothing new, and `marker` |
| `deploy-painted` | `deploy`, `paint` | `!cancelled() && needs.paint.outputs.artifact != ''` | the head check, `deploy-pages`, then the proof |

- **Names**: `github-pages-${{ github.run_attempt }}` and `github-pages-painted-${{ github.run_attempt }}`, handed on as job outputs. `deploy-pages` refuses a run that holds two artifacts of one name, which starting a run again would
  give for either of them.
- **Permissions**: only the two deploy jobs hold `pages: write` and `id-token: write`.
- **Cache**: one folder; key `gallery-painted-<run id>-<attempt>`, restored by the prefix `gallery-painted-`, saved with `if: always()` when something was painted. That is recorded when the first picture is done and not at the end, so a
  cancelled job saves what it has. About 110 MB.
- **A newer push while it paints**: a concurrency group for the whole workflow, `${{ github.workflow }}-${{ github.event_name }}-${{ github.event.pull_request.number || github.ref }}`, with `cancel-in-progress: true`. The older run stops and
  saves. The newer publishes at once and paints the rest. A manual run is in a group of its own, so it never cancels a publish. `deploy-pages` cancels its own deployment when its job is cancelled (read in its source, v5.0.1).
- **The head check**: `git ls-remote` gives the head of `main`. If it is not this commit, the job does nothing and passes, which covers an old run started again. If the command fails or says nothing, that is an error.
- **The proof**: `deploy-pages` always sends the commit as the build version, so two deploys of one run look alike to it. So `paint` puts a small file in the site, `pictures/published.txt`, with the run's id and attempt, and `deploy-painted`
  fetches it from the live site, with a query that no cache has seen, at most 20 times, 15 seconds apart. It fails if the file never says `marker`. If two deploys turn out not to work, `deploy-painted` is
  dropped and the saved cache goes out with the next push. That would weaken the criterion under Publishing, and ADR 0120 says so.
- **A picture fails**: the others go out, an `::error::` line names it, and `paint` ends red after its upload. `deploy-painted` runs on the upload and not on the job's colour. A paint further from the kept block means than the pin
  allows is not the committed picture, and counts as failed.
- **The cache was evicted** (7 days unused): the site publishes at once without close views and stages, and all 76 are painted.
- **A pull request** builds with no cache, so it proves the page without the painted files.

**Cost**, measured here one at a time: 19 of the 76 took 21 to 87 s, mean 47 s, up to 2.1 GB, 6% of it recording, and 16 of them gave four stages or more. That is about 59 minutes for all. GitHub's runner has four cores and 16 GB, so three at once: an estimate of 25 to 40 minutes for all, a minute for one new picture, nothing for a change of words.

## S0: the contract, one small commit before the three start

ADR 0120, `.gitignore`, and types with their tests, so that no slice waits for another.

- `tests/support/pictures.py`: `Family.hang`, `Family.front` (3 unless given), `Picture.label`, `Picture.beside` (script to reason, three at most), `Piece`, `read_piece`, `DETAIL_BYTES = 250_000`, `LETTERING_BYTES = 25_000`, `detail_path`, `lettering_path`.
- **The grammar of a hang**: a list of walls, each of one to three pieces. A piece is `script`, or `script@x,y` for a detail about that spot, `x` and `y` in shares of the sheet from its top left, 0 to 1. Refused: a picture of another family or of none, one picture
  whole twice, two details of one picture. A whole and its detail may both hang, on one wall or two. Refused too: a `beside` that names no picture or its own, a family called `by-room`, `painted-with` or `lettering`, a picture whose name is `details` or `thumbnails`.
- `tests/support/hang.py`: `Hung`, `Detail`, `walls(family, ratios)`, by hand and then by the rule, `details(family)`. A detail is 1,800 by 760 alone on its wall and 1,080 by 900 in company.
- `tests/support/painted.py`: `FullSize`, `read_full_size(folder, committed)`, `write_stamp(...)`, `painted_from(folder)`, `tile_path`, `stage_path`, `PAINTED_DIR`, `TILE_PX`.
- `tests/support/readings.py`: `Mark`, `Readings`, `readings(script)`, which returns `None` until C fills it.

## A. Pages, hook, index, style, script

Owns: `tests/gallery_hook.py`; `tests/support/hung_frame.py`, `hung_rooms.py`, `hung_picture.py`, `hung_index.py`, `painted_with.py`; `docs/stylesheets/hung-gallery.css`, `docs/javascripts/hung-gallery.js`; `mkdocs.yml` (one `hooks:` line, above
`nav`); `tests/docs/test_hung_pages.py`, `test_hung_index.py`, `test_painted_with.py`, `test_hung_script.py`; `specs/040-inspiring-gallery/walk.js`.

From P: `prove.js` to `walk.js`, for the real addresses. It blocks every request that is not to the local server, `file:` too, and says which it blocked. `build.py` to the `hung_*` modules, `uses.py` to `painted_with.py`, `base.css`, `gallery.js`. `uses.py` misses what is reached through a module, as in `charts.Bars`: the fix is in P `uses2.py`.
`painted_with.MARKS` lists the public functions and parts that lay something you can see. A picture that reaches none is in a last row, so all are in both orders.

Pages are plain functions of their data, `front_page(families, words, ...) -> str` and so on, where `words` maps an id to the HTML that MkDocs rendered. They do not import MkDocs.

Tests first: every picture is hung whole once in its room, has a page, and is in both orders; a family with no new key is complete; every heading address of `docs/pictures/*.md` is an id on its hung page; every `href` and `src`
exists or is another site's `<a href>`, and nothing else names another site; one `h1`, an `alt` on each image, a table for each reading; no control in the HTML that only the script can work; no Look closer without a
`FullSize`, and no slider for one with fewer than four stages; the bar leads to the site's home and to the gallery; every element the script looks for is one the pages write; the script is under 20,000 bytes.

Proof: `uv run pytest tests/docs/test_hung_*.py tests/docs/test_painted_with.py tests/architecture -n 2` and `uv run --group docs mkdocs build --strict`, with and without a `.gallery-painted/` of three pictures. Then the walk below.

## B. Recorder, full size, details, publish

Owns: `tests/support/recorder.py`, `tests/support/full_size.py`; `tests/golden/make_full_size.py`, `tests/golden/details.py`, `tests/golden/make_pictures.py`, `tests/golden/test_make_pictures.py`; `tests/docs/test_pictures.py`, `test_recorder.py`, `test_full_size.py`, `test_details.py`; `docs/pictures/lettering/`, whose seven names it paints and
commits; `.github/workflows/docs-site.yml`, `golden.yml` (its list of paths).

From P: `record.py` to `recorder.py`, `prep.py` to `full_size.py`, `detail()` in `build.py` and `lettering.py` to `details.py`.

- `record(script, out) -> Recorded(sheet: Path, stages: list[Stage])`, each picture in a process of its own, because it wraps `pyntpot.ink` and `pyntpot.letters` before the script is imported. A stage is named by its function and
  has no colour in its name. A stack laid by one `composite` gives a stage a layer, only where the layers laid singly come to the same sheet (P allows a mean difference of 0.003, where white is 1). Over 14, the ones that changed the sheet most.
- `make_full_size.py --into DIR [--at-once N] [--tell FILE] [SCRIPT ...]`: paints what is missing or stale, removes what is no longer a picture, returns 1 if any failed. When the first picture is done it adds `painted=true` to `FILE`, which the job gives as its output file.
- `make_pictures.py --details`: paints **only** the pictures with a spot, writes their details, and never the picture, thumbnail or means. A normal run cuts the detail too. Every run writes the name of a room that has none, or whose title has changed. WebP 80, then 74, 68 and 60,
  until it is under its budget (the largest in P, the butterflies, needs 60); then it says so and returns 1.

Tests first: a tiny script gives the stages it laid, and its picture is the same to the pixel recorded or not; a stack whose layers laid singly come to another sheet gives one stage and not one a layer; a script that patches one sheet in place gives stages; tiles laid together are the sheet; the inputs' hash moves with the script, a kit, a data
file and the lock, and not with a title; one failure leaves the others painted; a stale picture that fails keeps its old tiles; a detail is its box of the sheet; the gallery's files are pictures, thumbnails, pages, details that are hung and
rooms' names, within every budget.

Proof: `uv run pytest tests/docs/test_pictures.py tests/docs/test_recorder.py tests/docs/test_full_size.py tests/docs/test_details.py tests/golden/test_make_pictures.py tests/architecture -n 2`, and `make_full_size.py` on `house_and_wages`, `koi` and `iceland_wet`, twice: the second paints nothing.

## C. Words and readings

Owns: `examples/pictures/*.toml`; `tests/support/readings.py`; `tests/docs/test_readings.py`. Changes no script, and `docs/pictures/*.md` must come out the same.

From P: `extra.py` (`HANG`, `FRONT`, `WORDS`) for 61 pictures, without the years, without `wheat_in_thirty_lines`, which is not in the repository, and with two details fewer in `data-by-hand` (the heights and the colour for every year). `readings.py` and `readings_house.py`, for three.

- **To hang:** the eleven of the atlas (`earth_above_sahara`, `iceland_wet`, `antarctica_ice`, `godwits_year`, `earthquakes`, `carbon_in_electricity`, `where_refugees_live`, `people_in_circles`, `lines_of_warmth`, `africa_in_hachures`, `mediterranean_chart`),
  `geological_section`, `mars_from_madeira`, `moon_shadow`, `hereditary_stature`. All but the last need a label.
- A **label** is one line, as on a museum's wall: means, maker, year. A **beside** says what to look for in the other picture, and is left out where there is nothing to say. Look at both pictures before writing it.
- A **spot** is chosen on the full-size sheet, where the hand shows most: P `stages76/<name>/` has those of the fifteen to hang and a few more, `record.py` paints any other, `cand.py` and `spots.py` lay out candidates.
- **Readings**: `wheat_and_wages` (53), `house_and_wages` (58), `colour_for_every_year` (367), from each script's own data and scales. The house's panel is inside `main`, so its four numbers are written again here, and the test holds them.

Tests first: each reading's numbers are those of the data file; on a small paint of the script, each box has its mark inside its edge and not outside it (`picture` marker); every other script gives `None`.

Proof: `uv run pytest tests/docs tests/architecture -n 2`, and `git diff --stat docs/pictures` is empty after `make_pictures.py` with no script.

## S4: put together, after the three are merged

`make_pictures.py --details` (about 25 minutes); the build with every picture painted; the walk; `examples/pictures/README.md`, the `paint-a-picture` skill and `GLOSSARY.md` (hang, room, wall, detail, stage, reading); what `CONTRIBUTING.md` (the gallery's paragraph), `docs/README.md` (its line on `pictures/`) and the README say of the gallery. `docs/architecture.md` says nothing of it. Until the details are cut,
`test_pictures.py` is red on the merged branch, and that is the test working.

## Held without a browser, and walked by hand

Tests hold what is on a page, where it leads, what it weighs and that it is true. **By hand**, with `walk.js`, at 1,440, 820 and 360 pixels, before any merge that touches the script or the style:

- the first picture is as wide as the window, and the first room's name is on a laptop's first screen, 1,440 by 900;
- a detail is drawn as wide as its file, one pixel of it to a CSS pixel, where the window has room;
- the keyboard tour, with visible focus; Escape and back from the close view, and where focus lands; a shared spot; drag and pinch; sliders by key, and what they say; narrowing the index, and its address;
- with motion **allowed**, and not only reduced, nothing has an animation or a transition;
- buttons, sliders and the bar's names are 44 pixels high, where P asked for 40, and nothing is under 24; no page is wider than its window;
- JavaScript off; no request to another site; a search result from the themed site; the site's dark scheme.

**Never yet tried, and to be tried once:** Safari, Firefox, a real phone, a screen reader.

## Left alone

`src/pyntpot`, every script, picture and pin, `docs/pictures/*.md`, `tests/support/picture_pages.py`, `docs/gallery.md`, the theme.

## Risks

- **The workflow** has been reasoned and not run. **Two deploys of one commit in one run** cannot be tried before `main`. The proof above shows on the first push whether they work.
- **`actions/cache` is new here.** Pin its current release.
- **Pictures are at most 1,400 pixels wide**, so the widest are a little soft on a sharp screen until the close view opens.
- **A picture's page is not in the sitemap or the search.** Its room is in both.
- **The hang by hand is most of what makes the page good.** The rule alone gives a plainer one.
