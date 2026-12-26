# Runbook: releasing pyntpot

A release is a merged release PR and a tag pushed straight after it. The `Publish`
workflow (`.github/workflows/publish.yml`) does the rest: it fails unless the tag is `v`
plus the project version, runs the checks, builds, uploads to PyPI by trusted publishing,
then creates the GitHub release with the changelog section as notes and the dists attached.

## Once, before the first release

1. **Pending trusted publisher on PyPI.** The project is not on PyPI yet, so create a
   pending publisher at https://pypi.org/manage/account/publishing/ with owner
   `findlaywebb`, repository `pyntpot`, workflow `publish.yml` and environment `pypi`. A
   pending publisher does not reserve the name, so create it close to the tag.
2. **The `pypi` environment** exists under Settings, Environments on GitHub (the workflow
   names it).
3. **GitHub settings** (Settings, General, and the repository page):
   - Description: the same text as the PyPI summary (`description` in `pyproject.toml`).
   - Topics, craft first: `watercolour`, `watercolor`, `pen-and-ink`, `hand-drawn`,
     `hand-lettering`, `generative-art`, then `maps`, `gpx`, `openstreetmap`.
   - Homepage: the PyPI page once it exists.
   - Social preview: upload `docs/images/social-preview.jpg` (there is no REST endpoint).
4. **Pages.** Under Settings, Pages, set the source to GitHub Actions so the docs site is
   published at https://findlaywebb.github.io/pyntpot/.

## Each release

1. Branch `release-X.Y.Z` from `main`.
2. Set `version` in `pyproject.toml`; run `uv lock`.
3. Draft the changelog section from the PR titles since the last tag (ADR 0042):
   `uvx git-cliff@2.14.2 --unreleased --tag vX.Y.Z`. Paste it into `CHANGELOG.md` as
   `## [X.Y.Z] - DATE`, edit the entries into plain sentences a user reads, keep breaking
   changes first, and add the compare link at the foot.
4. Repoint the README's image URLs from the previous tag (or `main`) to `vX.Y.Z`, and its
   "What's new" link to the new page; PyPI shows the images at the tag, so the page keeps
   its pictures.
5. For a minor release, write `docs/releases/X.Y.0.md`: the new features with pictures and
   commands, and how to upgrade. Add it to `docs/releases/index.md`, newest first, to the nav in
   `mkdocs.yml` and to the link on `docs/index.md`.
6. Gate: `uv run prek run --all-files`, `uv run pytest -m "not golden"`,
   `uv build && uv run twine check --strict dist/*` (do not commit `dist/`), and the dash
   gate in `CONTRIBUTING.md`.
7. Merge the release PR, then **push the tag immediately**, because the README names images
   at the tag: `git tag vX.Y.Z <merge commit> && git push origin vX.Y.Z`.
8. Watch the `Publish` run. Check the PyPI page shows the images and the GitHub release
   exists with its notes and two dists.

## Tag without a command line

A Claude Code cloud session can open and merge the release PR but not push the tag: its proxy
refuses any ref that is not a branch. Without a command line, make the tag in a browser. A phone's
will do:

1. Check that `main` is still at the release's merge commit. Merge nothing else until the tag
   exists.
2. Open https://github.com/findlaywebb/pyntpot/releases/new. In the tag menu type `vX.Y.Z` and
   choose **Create new tag: vX.Y.Z on publish**. Leave the target as `main` and the title and
   notes empty, then choose **Publish release**. This makes the tag, which starts the `Publish`
   workflow.
3. Delete that release, and keep the tag. The workflow creates the release itself, with the
   notes and the dists, and its `release` job fails when one is already there.
4. If the release was still there when the `release` job ran, the upload to PyPI is not
   affected. Delete the release, then re-run the failed job only.

## If a publish run fails

A version whose tag was never pushed is on neither PyPI nor GitHub, as 0.2.0 is not: leave its
changelog section, say so in it, and release the next version.

Fix the cause and move on with a new version. Never re-run the failed `v0.0.1` and
`v0.0.2` publish jobs: once the publisher exists a re-run would upload those two
candidates, which are not for general use, and 0.1.0 is the first upload. A failure
before the upload step leaves nothing on PyPI; delete the tag, fix on a new commit and tag
again. A file uploaded to PyPI can never be replaced, so a failure after the upload
needs a new version.
