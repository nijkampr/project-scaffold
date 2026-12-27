# The share of the shops

A shop that delivers for a member who paid no fee gets 2.00 for it (`share_cents`) out of what the passes bring in.

- `incoming` is what the checkout tells: `order` when an order is placed, `called_off` and `delivered` later. Each has the
  fee the order paid and, for a free one, the pass it went on.
- `holders` has the passes the company sold, with the member who bought each. An order on a pass number that is not there
  (the test passes of the staff) gets nothing.
- The run at 03:10 books one `share` for each order that was delivered free.
- `funds` has for each pass what its entries come to; whoever writes an entry changes it.
- On Monday at 07:00 each shop gets a statement of the week before.
- A fee the shop has had stays with it, also when the customer gets it back: there is no share on top.

## Putting an entry right

An entry is never changed or taken out, and a week that has a statement gets no new ones. What is wrong or missing goes
into a new entry of the week that is still open: a missing share is a `share`, one that should not have been booked is taken back with a `correction` that
has its id in `corrects`.
