# NibStyle.label_wash is named for the backing wash

GitHub issue: [#183](https://github.com/findlaywebb/pyntpot/issues/183)

Area: letters, with maps (themes).

`GLOSSARY.md` names the pale patch lifted under a name the backing wash, and keeps wash
for a layer of pigment laid over a coverage mask (`pyntpot.ink.wash`). ADR 0076 renamed
the flag of one setting and one mark: `Setting.backing_wash` and `Mark.backing_wash`.
The nib's own switch still says wash:

- `NibStyle.label_wash` in `letters/style.py`, "whether the backing wash is lifted at
  all", and the theme key `nib.label_wash` (`pen-and-ink.yaml` sets it);
- its three siblings `label_wash_alpha`, `label_wash_dark_floor` and `label_wash_spread`,
  which a rename of the first alone would leave behind.

Why it is still here: a style group's digest hashes its field names, and `nib` is a
lettering group, so renaming any of the four moves `lettering_digest()` and `digest()` of
every style and theme. The pinned `LETTERING_DIGEST`, `DIGEST`, the fed-colour pins and
every packaged theme's pinned digests move with it, and every cached nib plate is stroked
again. `DIGEST_OMITS_AT_DEFAULT` keeps a digest still for an added field only, not a
renamed one.

Possible fix: rename the four to `label_backing_wash`, `label_backing_wash_alpha`,
`label_backing_wash_dark_floor` and `label_backing_wash_spread` in a change that is
allowed to re-pin the digests (ADR 0069 did so for `drawn_as`), or first give the digest
a rule that hashes a renamed field under the name it had. Either needs an ADR. Each
rename adds a row to `maps.theme_check.RENAMED_KEYS`, regenerates the theme schema and
changes `pen-and-ink.yaml` and `docs/reference/style-fields.md`.
