# Books of the shops: hand-backs

The shop that sold an order pays for what its customer handed to a driver.

- `incoming` has each refund as the settlement worker made it. `entries` has what was booked: `cents` and, inside it,
  `vat`, both below zero for a refund.
- At 03:10 the refunds that have no entry are booked. The VAT is the part of the amount at the rate of the thing
  (`products`), to the cent, half a cent up.
- On Monday at 07:00 each shop gets the statement of the week before. From then on the entries of days before that Monday
  are closed.

## Putting an entry right

- An entry of an open week may be changed in place.
- An entry of a closed week is never changed: a new entry with `corrects` set to its id and the difference, in `cents` and
  `vat`, puts it right.

## What the shop sees

Each statement lists the entries of the week with the order they belong to, the amount and the VAT inside it. A shop that
does not agree rings the service desk, which looks up the order and the refund behind the line. Nothing is taken off a
statement by hand: the books are the source for the accounts of the shops, and what the accountant of a shop has filed
must still be there, line by line, when he asks a year from now.
- For a hand-back the account of the shop ends up with what its customer should have had: what we paid him too much is our
  own loss, with the VAT in it. A refund that is put right does not come into the books by itself.
