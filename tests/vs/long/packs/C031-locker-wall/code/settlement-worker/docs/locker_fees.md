# Storage fees

A parcel is free in the wall on the day it is put in and the day after. Each day after that on which it is still there costs
the customer `cents_per_day` (`config/locker_fees.json`, unless the host has a setting of its own: `deploys show locker-fees
prod`). Days are days in the Netherlands. A day costs what it costs when the fee is made.

The free days are the time the customer has to fetch the parcel from the box it is in. A box is taken up until it is
opened: the days of a parcel end on the day its own box was opened, also when the rest of the order is collected later.

- `puts` has each scan of a driver, `parcels` what the checkout sends about them.
- At 02:40 the run makes a fee for each parcel that was picked up before that day and has none: `days` is the
  number of days that cost, `cents` what they cost together. There is one fee for a parcel.
  A parcel that is taken back pays no storage: the customer pays the fee of its return.
- On Wednesday at 06:00 the open fees are taken off the accounts of the customers.

## Putting a fee right

- An `open` fee is changed in place, or `dropped` when nothing is due.
- A `collected` one is on the statement of the customer's bank, so its row never changes. What was too much goes back with a
  row in `repayments`.
- Support pays back as well, and has its name in `who`. Nobody gets the same money twice.
