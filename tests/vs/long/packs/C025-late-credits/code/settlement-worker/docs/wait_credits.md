# Late credits

A customer whose van is at the door more than the grace after the end of his window gets a credit. The grace is
`grace_minutes` and the amount `cents` in `config/wait_credits.json`, unless the host has a setting of its own
(`deploys show wait-credits prod`).

- A late delivery earns one credit. A delivery is what an order gets on a day.
- `deliveries` has, for each drop a van has made, the window and the arrival as `wait_windows` and `wait_arrivals` had
  them. The run of 04:00 looks at the days before.
- The open credits go out on Monday at 06:00.
- Support gives one by hand as well (`who` has the name). That is the credit of that delivery.

## What customers hear

- A credit is announced the morning it is made, with the order number and the day. The customer is not told the minutes:
  support has them from the log of wait-credits, on the line of the run that made the credit.
- A customer can ask for one that the run did not make. Support looks at the delivery and decides, and gives it by hand
  when the van was plainly after its time and the records have it wrong. A credit given by hand has the name of who gave
  it, so that somebody can ask.
- Shops pay the credits of their own orders and see each of them on the statement of the week.

## When the figures are asked for

- Finance asks each quarter what was credited, to whom and for how many deliveries, and reads it from the credits and the
  deliveries as they are in the store on that day. Nothing is kept of how a row looked before it was changed, so a row that
  is changed by a script has to be right.

## Putting a delivery or a credit right

- A row of `deliveries` that has another window or time than the other modules have now is changed in place.
- An `open` credit that should not be there is `dropped`, in place. One that was `sent` stays: we don't ask for it back.
- A credit that is missing is made, `open`, at the amount of today. No row is ever removed.
- What support gave stays.
- A script hands nothing on by itself: whoever makes or drops a credit by a script puts the books right as well
  (`docs/wait_books.md` in the ledger service).
