# Losses and finds

The goods in the halls belong to the shops. What a count differs from what the stock said is a loss or a find of the
shop whose goods they are, at what it paid for them (`prices`). `places` says what stands in which bin. `incoming` has
the closed count lines with their `diff`, as the checkout has them.

- At 02:30 an entry is made for what the counts of before that day differ.
- On Monday at 07:00 each shop gets a statement of the entries of the week before (`statements`).

## The tables

- `prices`: what a shop paid for a piece of an article of its own, in cents, one row for an article.
- `places`: which article stands in which bin, in the order the goods came there.
- `entries`: `line` is the count line, `kind` is `loss`, `find` or `correction`, `pieces` and `cents` are below zero for a
  loss. `day` is the day it was booked, `who` is `night` or the name of a hall manager.
- `statements`: a shop, the week it is about (`week` is its first day), the sum in cents and when it was sent.

## What the shops do with it

A shop takes the statement into its own books and asks about lines it does not believe. A loss is money the shop has
to take, a find is money it gets. The auditors of a shop look at the entries a quarter later, one by one, which is why
nothing that was sent is rewritten.

## Questions of a shop

A shop that does not believe an entry asks with the article and the night. The answer is found through `line`: the
count line says which bin, which round and what was keyed, and the checkout says what it took to be in the bin then.

## Putting an entry right

- An entry that is on a statement stays as it is. A `correction` entry books the difference, with the count line in `line`,
  the entry it is about in `corrects` and whoever made it in `who`.
- One that is not on a statement yet may be changed in place or get a correction in the same way.
- A correction that a hall manager booked by hand counts like any other.
- When the checkout changes the `diff` of a line that was booked, nothing tells this store.
