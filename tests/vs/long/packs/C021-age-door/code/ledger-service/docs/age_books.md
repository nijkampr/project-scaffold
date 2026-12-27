# The accounts of the shops for refused goods

A shop pays for what its customers get back at the door.

| `kind` | What |
|---|---|
| `refund` | a refund of `age_refunds`, `ref` is its id, the amount negative |
| `correction` | puts an entry right, `corrects` names the entry |

- Each refund has one entry, on the account of the shop of the order (`orders`).
- At 03:10 `python3 -m ledger_service.age_books --store FILE book --day YYYY-MM-DD --refunds FILE` reads the refunds of
  `settlement-worker` and books them.
- On Monday at 07:00 `... statement --day YYYY-MM-DD` sends each shop its week. What was sent stays.

## Putting an entry right

An entry is never changed or removed. What a shop pays for a drop, its entries together, is what the customer got for it
from the refunds: those that are not `withdrawn`, less the `recoveries`. What the desk paid from the till is on no shop's
account. A difference is a `correction` entry of the day it is put right, on the account of the shop, with the refund in
`ref`. A refund that was never booked is booked as a `refund` entry like any other.
