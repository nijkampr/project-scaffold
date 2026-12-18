# Public functions

**One place for prices.** `quote.price_cents(weight_g, zone, express=False)` returns the price of one parcel in cents. Nothing else adds up a price: labels, invoices, the report and the command line call it.

**`money`**
- `round_half_up(num, den)`: `num / den` as a whole number, halves up. Integers only.
- `fmt(cents)`: text with two decimals, `1234` is `"12.34"`, `-5` is `"-0.05"`.

**`labels.label_text(parcel)`**: one line `ZONE 2 | 1.5 kg | EXPRESS | 12.34`. A parcel is a dict with `weight_g`, `zone` and optionally `express`. The weight shows kilograms with one decimal, the mode is `EXPRESS` or `STANDARD`.

**`invoice.build(order)`**: an order is a list of parcels. It returns `{"lines": [...], "total_cents": n}`. A line is `{"desc": text, "cents": n}`, one per parcel, with desc `"Parcel 1"`, `"Parcel 2"` and so on. `total_cents` is the sum of the lines. `invoice.build(order, credits=None)` also takes credit notes, see `credits.md`; with credits the result has a `credits` list and `total_cents` is net. `invoice.render(inv)` returns text, one line per invoice line as `desc  amount` and a last line `Total  amount`.

**`report.monthly_csv(orders)`**: an order is `{"id", "date", "parcels"}`. The result is CSV text: header `order,date,parcels,total`, one row per order, and a last row `TOTAL,,<parcel count>,<sum>`. Totals are formatted with `money.fmt`.

**`cli.main(argv)`**: `quote <weight_g> <zone> [--express]` prints the price with `money.fmt` and returns 0. A bad weight or zone prints `error: <message>` on stderr and returns 2.

**`store`**: `connect(path)` opens (and creates) the SQLite file, `add_order(conn, created, weight_g, zone, price_cents)` returns the new id, `orders(conn)` returns the rows as dicts. `add_credit(conn, order_id, parcel, cents, reason)` saves a credit note and `credits(conn, order_id)` lists them.
