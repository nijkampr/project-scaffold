# Delivery fees

A customer pays for the hour of his delivery, once, and only for a delivery that was not cancelled.

- `events` is what the checkout sends: `booked`, `moved` and `cancelled`, each with the whole booking as it was after that
  change, the fee of its hour and `at`, the moment the customer made it. A cancelled booking does not come back.
- `slots` is how each booking stands. At 02:30 the run takes the new events in, and then makes a charge of the fee of the
  hour for every booking of a day that is over and has none.
- On Wednesday at 06:00 the open charges are taken off the accounts of the customers.
- The charges go on to `slot_books` as they are made.

## Putting a charge right

- A row of `slots` is changed in place when it does not say how the booking stands. That goes for a booking the checkout
  cancelled by hand as well: it is `cancelled` here, or it gets charged once its day is over.
- A charge that is `open` and should not be there is `dropped`, in place. An open one with the wrong fee gets the right one.
- One that was `collected` is on the statement of the customer's bank, so its row never changes. He gets the money back with
  a row in `repayments` (the whole fee, or what he paid too much), which goes out the same day. One that was collected too
  low stays: we don't ask for the rest.
- Nobody gets money back twice for the same charge.
