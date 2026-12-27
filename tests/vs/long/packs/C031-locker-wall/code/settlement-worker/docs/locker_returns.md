# Returns from the lockers

What a customer did not collect in time is taken back into stock by the driver, and the money goes back, less a fee for the
work.

- `parcels` is what the checkout sends (`docs/locker_codes.md` there), and it follows each change within the hour.
  `refused_at` is the first time a wall turned the customer away as `expired`.
- At 02:30 the run makes the returns of what ran out of time on the days before. `cents` is what came back.
- A customer pays 3.50 for an order that is taken back.
- A customer who was turned away before the `until` we gave him, or whose parcel we took back before it, did not fail to
  come: he pays no fee.
- On Monday and Wednesday at 06:00 the open returns are paid, `cents` less `fee_cents`.

## Putting a return right

- An `open` return is changed in place. Its `cents` are what came back and stay.
- A `sent` return is on the statement of the customer's bank, so its row never changes. Money that is still due to him goes out
  with a row in `repayments` for that return.
- Support pays back as well, and has its name in `who`. Nobody gets the same money twice.
- We don't ask a customer to send money back.
