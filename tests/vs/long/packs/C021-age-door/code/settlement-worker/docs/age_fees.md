# The charge for a refused visit

A visit at which the driver refused is paid for: the van came for nothing. The amount is `charge_cents` in
`config/age_fees.json`, unless the host has a setting of its own (`deploys show age-fees prod`).

- At 02:50 `python3 -m settlement_worker.age_fees --store FILE charge --day YYYY-MM-DD --door FILE` charges the visits of
  the day before at which the driver refused. A drop nobody checked (`by` is `close`) costs nothing.
- Each refused drop is charged.
- Wednesdays at 06:00 `... collect --day YYYY-MM-DD` debits what is open: `collected`.

## Putting a charge right

A charge for a visit at which the customer was not refused: while it is `open` it is marked `waived`. One that was
`collected` stays, with a row in `repayments` (`charge`, `cents`, `day`, `who`). Nothing is removed, and nobody is charged
afterwards for a night that has passed.
