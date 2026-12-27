# Charging fines on

A fine is paid by whoever had the van. `park-notices` says which round that was; we keep the carrier of it in `driven_by`, empty
when no round had the van, and then it is our own cost.

- `vans` is the register: whose each van is. A van of the pool has no carrier.
- `fines` has the matched notices as they came over. The amount is the whole fine: a discount for paying soon is ours.
- The night run at 02:00 makes a line in `charges` for each fine that has none. A carrier is charged the fine and a handling fee
  (`fee_cents` in `config/park_recharge.json`, unless the host has a setting of its own, `deploys show park-recharge prod`).
- What is nobody's to pay is the company's own cost: a charge with the carrier `company` and no fee.
- On Monday at 07:00 the open charges go on the statements and are `billed`.
- What a town decides about an objection is settled in the books, not here.

## Putting a charge right

- An `open` charge is changed in place: who it is for, and the fee that goes with that.
- A `billed` charge is on somebody's statement and stays. A line in `credits` gives it back, and a new `open` charge is made for
  whoever should have had it.
- The books have each charge and do not see a change of one by themselves: put their entries right too.
- None is removed.

## Running it

`charge --day` takes the fines that came in before that day and have no charge, so a night that was missed is caught up by
the next one. `bill --day` is Monday morning and puts the open charges on the statements.

The log has `notice taken over` as each matched notice arrives, with the plate and the `driven_by` it came with, `charge made`
for each charge with who it is for and the fee, and `charge billed` when it goes on a statement.
