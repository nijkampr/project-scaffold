# Changelog

## [Unreleased]

- `report aging` and `report overdue` take `--date` to look at the books as of a day.

## [1.3.0]

- Suppliers can invoice in another currency. The journal shows the amount in EUR
  and, next to it, the currency and the amount of the invoice.
- Credit limits per customer, checked when an order is confirmed.
- Products can have a reorder level of their own.
- Order lines have a kind, so the shipping fee is told apart from goods.

## [1.2.0]

- Purchase invoices, goods receipts and stock movements.
- `export ledger` writes the journal for the accountant.

## [1.1.0]

- Returns with credit notes.
- A daily sales summary, with `maintenance rebuild` to recompute it.

## [1.0.0]

- First release: products, customers, orders, invoices and payments.
