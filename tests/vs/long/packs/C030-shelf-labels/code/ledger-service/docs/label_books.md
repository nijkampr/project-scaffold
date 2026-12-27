# What shops pay for price messages

The radio tags on the shelves cost money for every price they are told. The shops pay 2 cents for every message with a
price of the list that goes to a tag of theirs (`cents_per_price` in `config/label_books.json`), a repeat included.

- `feed` has each message as it went out (`docs/label_batches.md`).
- At 03:10 the booking adds an entry to the account of the shop (`entries`, kind `price`, the message in `ref`).
- On Monday at 07:00 each shop gets the statement of the week before (`statements`).

## Putting an account right

A statement that was sent never changes, and nor do the entries of its week. What was booked wrong gets an entry of kind
`correction` in the running week, with the amount that puts it right (below zero when the shop gets it back), the message
in `ref` and the wrong entry in `corrects`. An entry is never changed or taken out. The same goes for an entry that a
statement has counted outside its week: the correction names that entry.

## Statements

A statement is the sum of the entries of one shop with a `day` from that Monday to the Sunday after it. The prices of
Sunday night are booked on Monday morning, so they are on the next statement. There is one for
a shop and a week, and a shop with no entry in a week gets none.
An account is read by the shop manager against the price list, so an entry always says which message it is about.
