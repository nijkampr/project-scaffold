# Points lapse

A point is good for a year (`days` in the config). At 01:20 the run lapses what is left of each lot that is a year old.

- `lots` has the points of an account as they came in: `order` points from a delivery, `support` points, and `card` points brought
  over from the paper card. `day` is the date of the points, `added_on` the night they were written here. `used` is what was
  spent of them.
- The feed fills `lots` from the grants of the checkout, from support and from the card desk. Nobody adds to it by hand, and a
  repair of grants reaches it by the feed.
- `lapses` has what the run took, `restores` what was given back.

## Putting a lapse right

- A lapse is never changed or taken out.
- Points that lapsed and should not have are a row in `restores`, one for the whole of that lapse, with the day it was done and
  who did it. Support writes its own name there, and nothing is restored twice.
