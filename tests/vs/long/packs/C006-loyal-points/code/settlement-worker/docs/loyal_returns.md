# Points that go back

A customer who hands goods back loses the points they gave, in the same proportion as the money.

- `given` is what the checkout gave for an order, all its deliveries together, sent here by the feed once in the evening.
  Nobody fills it by hand.
- Goods come back in two ways (`how`): at an intake hall, or at the door, where the driver books them on his phone while he is
  there. A driver who booked the wrong thing withdraws it, and it counts for nothing.
- A return is `open` until its points are taken back, `done` after that, or `withdrawn`.
- At 01:00 the run takes back the points of every open return of the days before: of the points given for the order, the share
  that the goods handed back are of the amount (`points * cents // cents`), rounded down.

## Putting a take right

- A row of `takes` is never changed or taken out.
- Points that are missing from an account are a new row, dated the day it is done, with the return it is for.
- Support takes points back by hand, with its name in `who`. A return that has a take is settled.
- A withdrawn return takes nothing, whenever it was withdrawn.
