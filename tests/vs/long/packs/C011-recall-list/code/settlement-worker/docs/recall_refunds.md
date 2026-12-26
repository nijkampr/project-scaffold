# Recall refunds

A customer who was warned gets back what he paid for that article in that order.

- `money` is what has moved for an article of an order, taken over each hour. `receipt` is what he paid, offers and
  all. `goodwill` is what support gave him for a box that was late. Money that goes to him is below zero.
- At 02:00 the run makes one refund for each warning that has none: one for an order and a recall.
- What a shop paid back at the till is in `by_hand`. It is settled, in full, and gets no refund.
- On Tuesday and Thursday at 06:00 the open refunds go to the bank.

## Putting a refund right

- A refund that is `open` is changed in place. One that should not be there at all gets the state `withdrawn`.
- One that was `sent` is what the customer has on his account, so its row never changes. When it was too much we don't
  ask it back: the difference is a row in `write_offs`.
- A refund is always above zero.
