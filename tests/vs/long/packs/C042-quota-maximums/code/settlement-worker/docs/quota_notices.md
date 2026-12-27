# Notices about an order

- At 03:00 the run queues a notice for each removal of the days before that has none, and sends what is queued.
- `kind` is `taken` for units that came off an order, `back` for units the desk put back in, and `sorry` for an order from
  which something was taken off without cause. `ref` is the removal, and is empty for a `sorry`.

## Putting a notice right

A notice that was sent cannot be taken back. A customer who was told that something came off, when it should not have, gets
one `sorry` for that order, whatever the number of units or lines: queue it, the run sends it. An order where nothing was
taken off without cause gets none. What has a make-good is in the store of the picking (`makegoods`).
