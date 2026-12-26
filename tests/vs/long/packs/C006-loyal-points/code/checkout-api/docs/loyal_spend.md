# Points as a discount

A customer pays part of a basket with points, a cent for each point.

- The app asks when the customer presses the button. Each question has an id of its own, `req`. A question that the network
  brings twice is taken once.
- A basket has one discount. A question about a basket that has one is turned down.
- From version 5.0 the app numbers the presses on a basket (`press`): `tap-1`, `tap-2`, and so on. Older apps send no number.
  The numbers of one basket say nothing about another.
- A question for fewer points than `min_points` is turned down and takes nothing. The host may have a setting of its own
  (`deploys show loyal-spend prod`).

`spends` has a row for each discount that was taken. The checkout puts the discount on a basket once, whatever the number of
rows: a customer whose points are taken twice for one press has lost them.

## Putting a discount right

- A row of `spends` is never changed or taken out.
- Points that go back are a row in `givebacks`, one for the whole of that spend, with the day it was done and who did it. Support
  writes its own name there. Nothing is given back twice.
- A repair that needs what only the log lines say keeps it in a file in this repo and reads it from there. A command in
  production has the store and no log lines.
