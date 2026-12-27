# What the credit costs

The credit of an invitation is a cost of marketing. At 03:10 the run books what was given and is not booked yet, on the
marketing account (`entries`). On Monday at 07:00 the statement of the week before goes to finance (`statements`).

- The account is for the credit that was given, both sides, with the cents of each grant. It stays when credit is used,
  taken back or lapses: that is settled at the end of the year.
- A side is booked once. A grant that was restored as a new row (`refer_rewards`) is the same credit and gets no
  second line.
- Both sides of an invitation get the same amount.

## Putting an entry right

An entry of a week that has its statement stays as it is: a `correction` entry with the difference is added, with
`corrects` naming the wrong one. An entry of the open week may be changed or corrected the same way. Nothing is removed.

## What finance gets

Finance sees the statements of `refer_costs` and, separately, the deliveries by depot of `refer_totals`. Neither one
moves money: the credit comes off orders in the shop.

- A statement is one row for a week: the sum of the lines of that week, and the day it was sent. It is made once.
- A line that is added after its week was sent goes into the statement of the week it is dated in.
- The deliveries by depot are for planning the vans. They count each delivery once, on the day it was handed over,
  whether or not anybody in the order was invited.

### At the end of the year

The account is compared with what was used (`spends` in the shop). The part that was given and not used stays on the
account as owed to customers. Credit that was taken back is taken off then, not before: the lines of the account are
about what was given.

## What the ledger side of invite a friend writes down

| table | one row is | columns |
|-------|------------|---------|
| `entries` | a line of the marketing account | `id`, `invite`, `grant_id`, `kind`, `cents`, `day`, `corrects` |
| `statements` | a week that was sent | `id`, `week`, `cents`, `sent_on` |
| `totals` (`refer_totals`) | the deliveries of a day in a depot | `day`, `depot`, `deliveries` |
| `position` (`refer_totals`) | how far the count got | `name`, `value` |

- A line is `cost` when the night run booked it and `correction` when it was added to put another one right. A line with
  no `grant_id` of its own stands for the whole invitation.
- `week` is the Monday the week started on. The sum of a statement is that of the lines dated in the seven days from
  there, whatever invitation they belong to.
- Amounts are whole cents everywhere, and a negative one takes off.
