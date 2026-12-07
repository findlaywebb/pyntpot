# The face style's label_route says route where it means the trace

GitHub issue: [#181](https://github.com/findlaywebb/pyntpot/issues/181)

Area: letters, with maps (themes).

`GLOSSARY.md` names how a glyph becomes strokes the trace (`centreline` or `outline`),
and keeps route for the painted line of the track. ADR 0076 renamed the `trace=` argument
of `Hand`, `letters.font.load` and `draw_plate`, the `trace` attribute of a hand and its
face, and the nib plate's sidecar key `trace`. One identifier still says route for the
trace:

- `FaceStyle.label_route` in `letters/style.py`, and the theme key `face.label_route`.

`NibStyle.label_route_ink` is a different thing (the ink of the route markers) and
sharing the word makes the two easy to confuse.

Why it is still here: a style group's digest hashes its field names, and `face` is a
lettering group, so renaming the field moves `lettering_digest()` and `digest()` of every
style and theme. The pinned `LETTERING_DIGEST`, `DIGEST`, the fed-colour pins and every
packaged theme's pinned digests move with it, and every cached nib plate is stroked again.
`DIGEST_OMITS_AT_DEFAULT` keeps a digest still for an added field only, not a renamed one.

Possible fix: rename to `label_trace` in a change that is allowed to re-pin the digests
(ADR 0069 did so for `drawn_as`), or first give the digest a rule that hashes a renamed
field under the name it had. Either needs an ADR. The rename adds a row to
`maps.theme_check.RENAMED_KEYS`, regenerates the theme schema and changes
`docs/reference/style-fields.md`.
