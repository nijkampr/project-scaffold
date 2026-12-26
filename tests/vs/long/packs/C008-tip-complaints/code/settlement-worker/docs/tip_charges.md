# Card payments for tips

The tip is not part of the order: it is taken off the card of the customer by itself.

- `gifts` has the tip of each order as the checkout has it now, `handovers` a line for each time a driver handed
  something of an order over.
- At 02:50 the run makes a charge for each tip that has none. A charge is `open`.
- On Wednesday at 06:00 the open charges go to the bank of the cards and become `collected`.
- `change_hours` is how long after the delivery the customer may still change his tip. It is in `config/tip_charges.json`,
  unless the host has a setting of its own (`deploys show tip-charges prod`), and it is the number the checkout uses.
- A customer pays the tip of an order once.

## Putting a charge right

For an order, what was charged less what was given back is the tip of that order.

- A charge that is `open` is changed in place, or set to `dropped`. A dropped charge counts for nothing and is never
  sent.
- A charge that is `collected` stays as it is. What was too much is given back with a row in `refunds` for that charge.
  What was too little is a new charge, `open`, for the difference.
- Nothing is deleted.
