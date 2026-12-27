# Charges of the carriers

A carrier pays a charge for each drop its van made more than the grace after the window through its own doing. The amount
is `cents` in `config/wait_charges.json`, unless the host has a setting of its own (`deploys show wait-charges prod`).

- Our own vans (`own`) pay nothing. Each van pays for its own lateness, also when two vans carry one order.
- `lates` has the drops the credit run measured as late, with the minutes after the window. The run of 04:10 makes the
  charges for the days before.
- A charge is `open` until the invoices of Monday 07:00, then `invoiced`.
- A carrier can object. The office then lowers `cents`, down to 0. That is decided and stays.

## What a carrier sees

- The invoice of Monday has one line for each charge, with the drop and the day. A carrier gets no window and no arrival
  with it, and asks dispatch when it wants them, which most do for a handful of lines a month.
- A round that left the hall after its time is in `gate` with both moments. The gates send `plan` in the early morning,
  `in` when the van is let in and `out` when it is let out. A gate that loses its line sends what it has when it is back,
  and a message that comes twice does no harm, since the first one counts.

## Who decides what

- Dispatch decides which carrier drives which round. The office settles what a carrier brings up about an invoice, and
  finance settles what the books of a carrier say at the end of a quarter.

## Putting a charge right

- A row of `lates` with other minutes than the delivery took is changed in place.
- An `open` charge that should not be there is `dropped`, in place. An `invoiced` one stays, and a row in `notes` gives the
  cents back on the next invoice (`who` says where it comes from).
- A charge that is missing is made, `open`. A drop that has a charge row, dropped or waived, gets no other.
- A script hands nothing on by itself: whoever makes, drops or notes a charge puts the books right as well
  (`docs/wait_books.md` in the ledger service).
