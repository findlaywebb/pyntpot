# A hand leaves a character its face lacks blank, and says nothing
GitHub issue: [#288](https://github.com/findlaywebb/pyntpot/issues/288)

`Hand.write` and `Hand.cover` leave a gap where the face has no glyph for a character. Nothing is
raised or logged, so a name can lose a letter on a finished picture without anyone being told.

- Seen: lettering for the painting run of spec 026, where a sign the print hand lacks came out as a
  space. `pyntpot.letters.word` says it does this, so it is known and not an accident.
- `inscribe`, with the period faces, does better already: it sets a sign with a plain likeness as
  that.
- A fix would do the same for a hand, and log a warning naming the character and the text when there
  is no likeness. Names from map data come from outside, so it should not raise.
