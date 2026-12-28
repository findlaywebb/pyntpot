# A step of the stages slider can change nothing that is seen
GitHub issue: [#303](https://github.com/findlaywebb/pyntpot/issues/303)

`tests/support/recorder.py` keeps a sheet as a stage when its mean moves by more than 0.004 of 255 from
the stage before. A layer that is too faint to see moves it by that much too, so the slider moves and the
picture does not.

- Seen: 8 of the gallery's 610 steps change under a thousandth of the sheet by more than 12 of 255, at 900
  pixels. Two of them change none of it: the first step of `deaths-by-month` and of `hereditary-stature`.
  The others are two in `eclipse-1878`, two in `moon-shadow`, and one each in `earthquakes` and
  `march-on-moscow`, where the marks added are few and small.
- A fix would ask for a share of the sheet that has moved by enough to see, and not only for the mean. The
  few small marks of the last six are worth keeping, so the bar goes between them and the first two.
- The recorder is among the inputs of every full-size paint, so a change to it paints all the gallery again,
  which takes the docs run on `main` about 20 minutes. It is best done with the next change that does so anyway.
