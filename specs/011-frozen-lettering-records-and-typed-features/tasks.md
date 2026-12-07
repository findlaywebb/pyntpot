# 011 — tasks

Slices and files are in `plan.md` (revision 2).

## Start

- [x] Notes, ADR 0068 and the placer read; the baseline lettering dump recorded on the base.
- [x] Plan reviewed (`review-plan.md`); its findings folded into `plan.md`.

## Slice A: frozen `Label` and `Span` (#191)

- [x] Red: `test_drafts.py`, the frozen and dropped-field tests.
- [x] `drafts.py`; `Label` and `Span` frozen; the placer retyped; `letter` freezes once.
- [x] The drawing reads the frozen records.
- [x] Before/after dump equal; lettering tests and goldens green with tolerance.
- [x] ADR 0077, reference, glossary, snapshot; the note deleted (closes #191).
- [x] Gate stack green; committed.

## Slice B: a typed features payload (#192)

- [ ] Baseline `canonical()` hashes recorded on slice A's commit.
- [ ] Red: `test_payload.py`; `payload.py`.
- [ ] `Features` returns the payload; `OverpassFeatures` parses; `Cache.ensure` writes it.
- [ ] The readers read records.
- [ ] Hashes equal; goldens green with tolerance.
- [ ] ADR 0078, how-to note, reference, glossary, snapshot; the note deleted (closes #192).
- [ ] Gate stack green; committed.
