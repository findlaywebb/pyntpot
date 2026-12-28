# 0120 — A gallery that is hung

Status: accepted

Spec: `specs/040-inspiring-gallery/`. Amends 0115 (the registry's keys, what `docs/pictures/` holds) and 0034 (pages of the site outside its theme, and a second
publish).

## Context

The site shows 76 finished pictures as a contact sheet and seven long pages. Every picture has the same size, none has an address of its own, and the committed files are at most 1,400 pixels wide, where the
sheets are 2,100 to 3,600 (19 of them measured). So nobody sees the grain, the order the paint went down or the number behind a bar. The Markdown pages also have to stay: GitHub shows them, the search and the strict link check read
them, and the release notes link to their headings.

## Decision

- **One gallery, at the addresses it has.** `docs/pictures/*.md` stay generated and stay the source. When the site is built a hook, `tests/gallery_hook.py`, replaces what MkDocs made of them with hung pages, and adds a page for each picture at
  `pictures/<family>/<name>/` and two indexes, `pictures/by-room/` and `pictures/painted-with/`. The words of a page are what MkDocs rendered, so links are checked once. The build fails if a heading's address is missing from the page that takes its place.
- **The hook is in `tests/`**, as the reference's extension is. `docs/` is what is published, and the lint, type and length gates do not look there. The `dev` group takes in the `docs` group,
  so that MkDocs is there for the type gate to read.
- **Four keys, all optional.** A family has `hang`, the walls of its room, and `front`, how many of them hang on the first page. A picture has `label`, one line as on a museum's wall, and `beside`, up to three pictures with
  what to look for in each. A picture that no wall names is hung by a rule from its shape, so a new picture still takes two files and no other edit.
- **A piece on a wall is `script`, or `script@x,y`** for a detail about a spot, in shares of the sheet. A picture hangs whole once and has one detail at most, so a detail's file needs no number.
- **Details are committed, inside the budgets there are.** At most 250,000 bytes each, counted in their family's 4.5 MB and the gallery's 25 MB, neither of which changes. A room's name, lettered by the library, is at most 25,000 bytes. The hang
  then depends on nothing but the repository.
- **Tiles and stages are never committed.** They are painted by a CI job after the site is out, kept in a cache, and published by a second deploy. Each picture's folder has a stamp with two hashes: of all it was painted from, which says when to paint
  again, and of the committed picture, which says whether it may be shown. A sheet stays up while it is painted again, unless the picture beside it has changed.
- **A newer push cancels an older run.** Each deploy first asks whether its commit is still the head of `main`. A deploy that waits its turn in a queue could take the place of a newer one.
- **A stage is a sheet the script made**, or one layer of a stack it laid in one call where the layers laid singly come to the same sheet. Nothing is staged for the page, and no script is changed to give more.
- **A reading is exact, or there is none.** It is there only where a number is drawn and not lettered, and comes from the data and scales the script draws with. Three pictures have one.
- **The pages are outside the theme**, on one pale wall in both of the site's schemes, because the pictures were chosen on it. They have one style sheet and one script without a build step, and work without the script. Their bar leads
  back to the site's home.

## Measured

| | |
| --- | --- |
| The gallery before this, of 25,000,000 bytes | 12,550,530 |
| The 22 details | 3,431,468 |
| The gallery with them and the rooms' names | 16,084,002, so 8,915,998 are left |
| `data-by-hand`, of its 4,500,000 | 3,008,868 before, 3,571,626 with its details |
| A strict build of the site with a trial of the hook | 19 s |
| Painting a picture and recording its stages, 19 of them, one at a time | 21 to 87 s, mean 47 s, up to 2.1 GB |
| All 76, two at a time on four cores | 30 min; 128 MB; 62 have four stages or more |
| The built site with all of them | 159 MB, 86 pages in the hang, built in 24 s |
| The first run on `main`, with nothing painted yet | the first publish live in 1 min, all 76 painted three at a time in 21 min, the second publish live in 23 min |
| The cache it saved | 126,065,240 bytes |

## What it costs

- **About 4 MB in every clone**, once, and a detail's weight again each time its picture is repainted.
- **Some 20 minutes of painting after a change to the engine.** It is beside the publish, so what is late is only the close views of what changed. A new picture costs its own minute.
- **A cache of 126 MB.** GitHub drops one that nothing has read for seven days, and then all of it is painted again.

## Alternatives rejected

- **Tiles in the repository.** 43 MB for 62 pictures, and as much again at each change of the engine.
- **Tiles attached to a release.** Somebody has to upload them, and nothing notices when they are stale.
- **A second gallery beside the first.** Two addresses for every picture, and one of them would rot.
- **Pages inside the theme.** Its column is 688 pixels wide, and its menus stand beside every picture.
- **An index by colour.** Built and dropped: nobody looks for a picture by the name of a colour, and it needed a sentence to explain it.
- **One function that reads any chart's parts.** Of 14 charts looked at, one still held its numbers in its parts. The rest hold finished shapes.
- **A higher budget for details.** They fit.

## Consequences

- **`data-by-hand` is nearly full.** With its details it has room for about five more pictures. After those it needs a second family, as 0115 has it, and not a larger budget.
- **Two deploys of one commit in one run work**, though `deploy-pages` sends the commit as the build's version both times. It could not be tried before `main`, so the second deploy fetches a file with its run's number from the live
  site, and fails when it is not there. On the first run it was there within 15 seconds.
- **A run from before this one must not be started again.** It has the workflow of its own commit, which does not ask whether that commit is still the head of `main`, and would put the older site over this one.
- A picture's own page is in neither the site's search nor its sitemap. Its room is in both.
- `navigation.instant` stays off: it would load a hung page into the theme's frame.
- A family cannot be called `by-room`, `painted-with` or `lettering`, nor a picture's script `details` or `thumbnails`.
