# The credit of an invitation

The night run gives credit to both sides of an invitation that is `open` (`refer_invites` in `checkout-api`), once the
friend has had a delivery. A side has one grant, `GR-...`, with the account, the cents and the order it was for.

- Every delivery counts, also one that the shop hears of late.
- At 02:40 the run looks at the deliveries of the days before.
- The order counts from `minimum_cents`. An order below that gives nothing, and the next one can.
- The amounts are in `config/refer_rewards.json`, unless the host has a setting of its own (`deploys show refer-rewards
  prod`, which also says since when).
- A grant is `active`, `used` (the checkout took it off an order) or `withdrawn`.
- An order that was given back in full gives no credit: `refer_returns` takes it back.
- With each grant goes a row of `notices`, which the app reads to tell the customer. It is added once and never changed:
  what the app shows of the credit is the state of the grant.
- What came in from the handhelds and the shop is in `orders`. The deliveries are numbered as they come in (`seq`).

## Putting credit right

- Credit that a night missed is given with the amounts that the night after the day it was handed over would have used, not those of
  today. The grant is for the order that should have had it.
- Credit of an invitation that turns out not to count is taken back: its `active` grants go to `withdrawn`. What a customer
  has spent is not asked back, so a `used` grant stays `used`.
- A grant that was taken back by mistake is the customer's again: `active`, in the same row or as a new one.
- Rows are never removed.

## The night of invite a friend

The jobs run one after the other, each on the deliveries and refunds of the days before the day it is given. A job that
did not run is run by hand with that day; running one twice for the same day does no harm.

| time  | job | reads | writes |
|-------|-----|-------|--------|
| 02:20 | `refer_returns` | the refunds of the desk, the grants | `taken`, and the state of grants |
| 02:40 | `refer_rewards` | the orders, the invitations of the shop | `grants`, `notices`, `position` |
| 02:55 | `refer_welcome` | the orders, the invitations | `gifts`, `position` |
| 03:10 | `refer_costs` (ledger) | the grants | `entries` |
| 03:30 | `refer_totals` (ledger) | the orders | `totals`, `position` |

### Where to look

- Each job writes its log lines under its own name (`refer-rewards`, `refer-returns` and so on): `logs <name>`, with
  `--grep` for a grant, an order or an invitation.
- What came in during the day is written down as it arrives, with the time the line was written. What the sender says
  happened when is in the line itself.
- Which version runs since when, and which settings the host has, is in `deploys`. The files in `config/` are what a
  host uses when it has no setting of its own.
- The records of a job are its own store. Another job opens a store to read it, and the pages of the module that owns
  it say what its states mean.

### Words

- An invitation is the link between two customers, `IV-`. A grant is the credit of one side of it, `GR-`.
- A depot is where the van starts: `north` and `south`. It says nothing about where the customer lives.
- A delivery is an order that was handed over. An order that was placed is not yet one.

## What the settlement side of invite a friend writes down

One store for each job. A job reads the stores of others as far as it needs them. Only `refer_returns` writes to one that
is not its own: the state of `grants`.

### refer_rewards

| table | one row is | columns |
|-------|------------|---------|
| `orders` | an order of the shop | `order_no`, `account`, `depot`, `cents`, `placed_at`, `state`, `delivered_at`, `seq` |
| `grants` | the credit of one side | `id`, `invite`, `account`, `side`, `cents`, `order_no`, `day`, `state` |
| `notices` | a message to the customer | `grant_id`, `account`, `day` |
| `position` | how far the run got | `name`, `value` |

An order is `placed`, `delivered` or `cancelled`. Only a placed one can change. `delivered_at` is when the driver handed
it over, by the clock of the handheld, and `seq` is the order in which the messages were taken.

### refer_returns

| table | one row is | columns |
|-------|------------|---------|
| `refunds` | a refund of the desk | `id`, `order_no`, `kind`, `reason`, `day` |
| `taken` | a grant that was taken back | `grant_id`, `refund`, `day` |

### refer_welcome

| table | one row is | columns |
|-------|------------|---------|
| `gifts` | a box to pack | `id`, `invite`, `account`, `order_no`, `day` |
| `position` | how far the run got | `name`, `value` |

### The messages

- From the shop: an order was placed (`order`, `account`, `depot`, `cents`, `at`), or cancelled (`order`).
- From the handheld of the driver: delivered (`order`, `at`).
- From the checkout: a grant was used (`grant`, `order`).
- From the refund desk: a refund (`refund`, `order`, `kind`, `reason`, `cents`, `day`).

A message that comes twice changes nothing: an order, a refund and a gift are kept once.
