# Reports of goods that arrived in bad shape

A driver who hands over an order keys on his handheld what is broken, leaking, crushed or thawed. Each such thing is a
report. A stop where all is well only leaves a log line. Since we have the app, a customer can report the same way himself.

| Field of a report | Is |
|---|---|
| `report` | its number, `DR-...`, given by the device or the app |
| `order`, `carrier` | the order, and the carrier whose driver brought it |
| `article`, `name` | what it is: the number of the article, and its name as it is on the box |
| `pieces` | how many of them are in bad shape, not how many were ordered |
| `kind` | `broken`, `leaked`, `crushed` or `thawed` |
| `source` | `door` for the handheld, `app` for the customer |
| `delivered_at`, `at` | when the order was handed over, and when this was reported (UTC) |

- `reports` has one row a report. `name` is kept, the number of the article is only in the log line.
- `in_time` says whether the report came soon enough for a claim on the carrier. What soon enough means is in the contract
  with the carriers (`docs/damage_claims.md` in the settlement worker).
- A report that comes too late still gets the customer his money back. Only the claim on the carrier is not made.
- The refunds get every report (`docs/damage_refunds.md`), and the claims get it from there.

## Putting a report right

A report is changed in place: `in_time` follows the contract. The other fields are what was reported and stay. The claims
module keeps a copy of `in_time` in `damages`, which is put right with it.

## Looking a report up

The desk gets questions by order number. `python3 -m checkout_api.damage_reports --store FILE list --day YYYY-MM-DD` prints
what was reported on a day, one line each: the report, the order, the carrier, the name and how many pieces.

The log of the job has two kinds of line:

| Line | Written when |
|---|---|
| `delivered whole` | a stop where nothing was wrong, with the order and the carrier |
| `report taken` | a report came in, with its number, order, carrier, article, pieces, kind, source and `in_time` |
