# Books of late credits and charges

`incoming` gets a row each time a run hands a ref over: a credit of the settlement worker or a charge of a carrier, its
account, what it is worth in cents and the day. `entries` has the accounts: a shop pays its credits (below zero), a
carrier owes its charges.

- The run of 04:30 brings the entries of each ref up to what was last handed in. A statement for each account goes out on Monday at 07:00, over the week before.
- An entry of a week that has its statement is never changed.

## Statements

- A statement is the sum of the entries of one account over the seven days before the Monday it goes out on. Shops and
  carriers get theirs by mail, and finance takes the same figures into the accounts of the month.
- An account that had nothing that week gets a statement of zero, so that a shop can tell the difference between a quiet
  week and a mail that did not come.

## Putting an entry right

- The entries of a ref add up to what is owed for it: the amount of a credit that is not dropped, or of a charge that is
  not dropped less its note.
- An entry is not changed or removed. What is off gets an entry of its own, kind `correction`, with `corrects` naming the
  entry it corrects, dated today.
- A ref that the books do not have yet gets its entry, or a row in `incoming` for the night to book.
