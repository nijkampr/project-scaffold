# Fees for a collection

A customer who has his crates picked up pays 2.00 for it. That is for one collection, whatever happens to it on the way:
a booking and the ones that came instead of it (`instead_of`) are one collection.

- `bookings` is what the checkout sends (`docs/crate_collects.md` there), and it follows each change within the hour.
- At 02:50 the run makes a charge for each collection of the days before that is `booked` and has none.
- On Wednesday at 06:00 the open charges are taken off the accounts of the customers.
- The bank sends a few of them back, mostly for want of money. It tells us within hours, and the job logs which one. The
  charge stays `collected`, but the customer has not paid it. He is not asked a second time.
- A collection that is cancelled before its first night costs nothing. After that the 2.00 stay.

## Putting a charge right

- A charge that is `open` and should not be there is `dropped`, in place.
- One that was `collected` is on the statement of the customer's bank, so its row never changes. He gets the money back with
  a row in `repayments`, which goes out the same day.
- Support pays back as well, and has its name in `who`. Nobody gets the same charge back twice.
- What the bank sent back was never paid, so there is nothing to give back for it. A command that runs in production has the
  store and no log lines. What it needs from those goes with it in a file in this repo.
