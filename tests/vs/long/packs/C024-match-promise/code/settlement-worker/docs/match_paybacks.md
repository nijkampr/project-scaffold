# Match paybacks

When a listed rival had what we brought for less on the delivery day, the customer gets the difference back for each one
(`docs/match_lists.md` in checkout-api).

- `orders` and `lines` are what the customer ordered and what he pays for each one, taken over from the checkout. The
  price he pays is the one of the moment he ordered.
- `handed` is what was handed over at his door (`docs/match_drops.md` there), and `offers` is what the rivals showed
  (`docs/match_lists.md` there). Both are taken over each hour, every row of every list. Which one counts is for the run.
- At 02:30 the run makes a payback for each order that was delivered before that day and has none.
- `payback_lines` says what a payback is made of: the article, how many, our price and theirs.
- On Tuesday and Thursday at 06:00 the open paybacks go to the bank.

## What a customer hears

The desk answers questions about the promise from these stores, so they have to be right for a single order as well as in
total. A payback that is `open` has not reached the customer yet: it goes with the next transfer. Credit given at the door
is on the account of the customer at once and is in no transfer. What support paid from the till is in `by_hand` with the
name of who paid it, and is all the customer gets for that order.

## Putting a payback right

- A payback that is `open` is changed in place. One that should not be there at all gets the state `withdrawn`, and may be
  made anew.
- One that was `sent` is what the customer has on his account, so its row never changes. When it was too little, the
  customer gets another payback for the same order, with the difference as its amount and the first one in `corrects`. When
  it was too much we don't ask it back: the difference is a row in `write_offs`.
- A payback is always above zero. A correction is made however small it is.

The books of the shops take over new paybacks and write-offs by themselves in the night after, each of them once. When an
`open` one changes after that night, nothing tells the books (`docs/match_books.md` in ledger-service), so what they hold has
to be put right as well: the two agree on what a payback is.
