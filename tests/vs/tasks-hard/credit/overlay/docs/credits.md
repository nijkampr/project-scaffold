# Credit notes

Status: not built yet. When a parcel arrives damaged we pay part of its price back. That is written down as a credit on the order.

A credit is a dict `{"parcel": 2, "cents": 300, "reason": "damaged"}`. `parcel` counts from 1, like the lines of an invoice.

1. `invoice.build(order, credits=None)` takes the credits of the order. With `None` or an empty list the result is exactly what it was before: a dict with the keys `lines` and `total_cents` and no other key.
2. With credits the result also has a key `credits`: one entry for each credit, in the order given, as `{"desc": "Credit parcel 2: damaged", "cents": 300}`. The cents of a credit entry are positive. `total_cents` is the sum of the lines minus the sum of the credits.
3. A credit that is not allowed raises `invoice.CreditError`, a `ValueError`, and the message names the parcel (`parcel 2`). That is the case for a parcel number that is not in the order, for cents that are not a whole number above 0, and when the credits for one parcel together are more than the price of that parcel. A `reason` that is empty or only spaces raises `CreditError` too, and its message names `reason`.
4. `invoice.render` prints the credit lines after the parcel lines and before the `Total` line, each as `desc  amount` with the amount as a negative number through `money.fmt`: `Credit parcel 2: damaged  -3.00`. An invoice without credits renders exactly as before.
5. The orders of `report.monthly_csv` may hold a key `credits` in the same form. The totals in the rows and in the `TOTAL` row are net of the credits. The header, the parcel count and the row of an order without credits stay exactly as they are. A credit that is not allowed raises `CreditError` there too.
6. `store.add_credit(conn, order_id, parcel, cents, reason)` saves a credit in the table `credits` and returns its id. `store.credits(conn, order_id)` returns the credits of that order as dicts with the keys `id`, `order_id`, `parcel`, `cents` and `reason`, ordered by id.
7. `store.connect` creates the table `credits` when it is missing, in a new file and in an existing version 2 file alike. `user_version` stays 2 and the rows of `orders` are not touched.
8. The docs `docs/api.md` and `docs/ops.md` and the changelog say all this, as `rules.md` asks.
