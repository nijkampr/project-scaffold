# Renewals of the plans

- `plans` has a row per member: the kind of plan (`month` is thirty days, `year` 365), the day it is paid up to and how the
  member pays (`card` or `debit`).
- At 00:30 the run makes a charge for every plan that is paid up to that day or an earlier one, when the member is `active`
  at the plan desk. The period of the charge begins where the last one ended. A member who paused or ended is not charged.
- `charges` has them. A charge is `pending` until the bank answers, then `paid` or `failed`. One that failed is made again by
  the next run.
- The prices are in `config/plan_renewals.json`, unless the host has a setting of its own (`deploys show plan-renewals
  prod`).
- A member pays one price for a period. `repayments` has money given back for a charge that was paid.

## Putting a charge right

A charge that should not have been made and is still `pending` is called back: it becomes `cancelled`, and the bank takes
nothing. One that is `paid` stays as it is, and `repayments` gets a row for it with what is given back. Where a row is
there, the money has been given back already. A paid charge that was given back has to leave the books of the ledger too.
Rows of `charges` are not removed, and nothing is charged after the fact.
