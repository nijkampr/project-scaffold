# Architecture

## Layers

```
cli        reads arguments, prints text, sets the exit code
api        the public functions for scripts
areas      orders, payments, returns, documents, reports, exchange, ...
db         connection, tables, migrations
```

A layer calls the ones below it. The command line and `shop.api` both hand
over to the area modules, so a rule that lives in an area holds for both.

## Areas

| Folder | Holds |
|---|---|
| `catalog` | products, categories, price changes and price lists |
| `customers` | customers, addresses, credit limits, points |
| `orders` | drafts, lines, discounts, currency, confirm, cancel, copy, totals, view |
| `shipping` | the shipping fee and packing slips |
| `payments` | payments, what is open, what is overdue |
| `returns` | returns, reasons, credit amounts, refunds |
| `documents` | invoice, credit note, statement, the two mails and the warehouse papers |
| `reports` | the reports and the stored daily summary |
| `maintenance` | rebuild, verify, purge, record counts |
| `purchasing` | suppliers, their invoices, receipts |
| `inventory` | stock movements, stock on hand, counts, reordering |
| `exchange` | JSON export and import, CSV, the journal |

Beside them are `config.py`, `money.py`, `fx.py`, `dates.py`, `errors.py`,
`audit.py`, `csvfile.py` and `search.py`, which the areas share.

## Where records live

Everything is in one SQLite file. An order is a row in `orders` with its lines
in `order_lines`. Payments and returns refer to the order. Totals and open
amounts are not stored: they are worked out from the lines, payments and
credit notes when they are asked for.

The one stored figure is `daily_sales`. It is kept up to date when an order is
confirmed or cancelled and when goods come back, and `maintenance rebuild`
computes it again from the records.

## Data flow of an order

A draft is made and gets lines. Confirming it adds the shipping line, checks
the credit limit of the customer, books the stock and adds the order to the
daily summary. From then on the order can be invoiced, paid and returned
against. The journal is generated from orders, payments, credit notes and
purchase invoices each time it is exported.

## Transactions

A function that writes more than one row does so in one transaction
(`db.connect.transaction`), so an order is never half confirmed.

## Migrations

The version of a database file is kept in `PRAGMA user_version`.
`db/migrations.py` holds the numbered steps and `db/schema.py` their
statements. A new database is made by running all steps. Opening a file made by
an earlier version runs the missing steps.

A change to the schema is a new migration step and raises `SCHEMA_VERSION`; a new file and an upgraded one end up the same.

A file from a later version than the program knows is refused.
