# 015: label placement

GitHub issues: [#115](https://github.com/findlaywebb/pyntpot/issues/115) (lettering costs
twice what it did), [#113](https://github.com/findlaywebb/pyntpot/issues/113) (better seats,
and why each was chosen), [#132](https://github.com/findlaywebb/pyntpot/issues/132) (always
letter the start place) and [#52](https://github.com/findlaywebb/pyntpot/issues/52)
("Magdalen Bridge" across Oxford's streets).

## Problem

The placer prices every seat it tries, in numbers spread over five modules. Nothing says why
a name went where it did, a theme cannot change a price, comparing two letterings is done by
hand, and pricing the water made lettering slow. Some seats are poor (the note of #113 lists
them), and a route's own start can go unnamed.

## What this adds

1. **#115.** The same seats, worked out faster.
2. **One value for the prices.** `PlacementStyle`, set by a theme under
   `lettering.placement`, with the shipped numbers as its defaults.
3. **A placement report.** For every name: its seat, the cost of every term, and the next
   seats it could have taken; with the card's metrics (leaders crossed and their lengths,
   names on water, wraps, names dropped).
4. **A compare command.** Two letterings of one card, cropped side by side round every name
   whose seat moved.
5. **A repair pass**, behind a switch that is off by default.
6. **No backing wash under pins and leaders**, which amends ADR 0008.
7. **#132.** The settlement the route starts in is always lettered.
8. **#52.** Seats further out for a name whose near seats are all poor.

## Acceptance criteria

1. Items 1 to 5 move no pixel: on the six place fixtures every label and span is equal,
   field by field, to what the base commit gives.
2. The placer reads its prices from `PlacementStyle` and nowhere else. A test letters a card
   with two sets of prices, and the report shows every term of every name.
3. The style digests of every packaged and example theme are unchanged by item 2.
4. A reported seat's terms add up to its cost, and the seat reported as chosen is the one the
   label holds.
5. Every metric is reported for the five focus places, and those today's cards already meet
   are gated.
6. With the repair pass on, the total cost of the names it reseats never rises, and it stops
   within a stated number of passes.
7. A change that moves a name is kept only when no place card is worse overall for it, judged
   on the before and after images; what moved is listed in its ADR.

## Out of scope (stays in the note of #113, which stays open)

- The interactive placement tool (drag, click, type) and the overrides it saves: its form is
  an open question for the maintainer.
- What is named beyond the start place, the hand and the nib, and where a span's bracket is
  drawn.
