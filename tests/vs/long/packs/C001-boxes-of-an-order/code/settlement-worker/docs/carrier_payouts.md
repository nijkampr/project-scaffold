# Carrier payouts

We pay the carriers for each parcel they bring to a depot. Depots: `ams` Amsterdam, `ant` Antwerp, `bru` Brussels, `lis`
Lisbon, `opo` Porto.

- Every read of a label at the depot door is a row in `scans`.
- At night a payout is made per depot for the day before: the parcels, times the rate of that day.
- On Monday at 06:00 the open payouts of the days before go out in one transfer, with the corrections that wait.
- The store keeps fifteen days.

The rate comes from `config/carrier_payouts.json`, unless the host has a setting of its own (`deploys show carrier-payouts
prod`). It is written on the payout and stays with it.

## Putting a payout right

- A payout that is `open` can be made again: `python3 -m settlement_worker.carrier_payouts --store FILE build --day DAY`.
- A payout that was `sent` is what the bank has, so its row never changes. What it was short or over goes into
  `corrections`, with the number of parcels and the amount at the rate of that payout (below zero when it was over), and
  leaves with the next transfer. `send.correct` adds one.
