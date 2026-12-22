# Changelog

## [Unreleased]

- Customers can order and pay in USD, GBP or CHF: `order new --currency`,
  `order set-currency` and the new setting `sales.currencies`. Documents of such
  an order show its currency; reports, statement sums, credit limits, points and
  the journal are in EUR.
- Products and customers can be imported from CSV files, and `find` looks a
  name up.
- A supplier page, a purchase order, a receipt list, and reports on unsold
  products and backorders. An unused address can be removed.
- Delivery notes, address labels and a pick list for the warehouse. New setting
  `documents.footer`.
- Reports on stock value, units, movements, returns, price changes, categories
  and purchases.
- `maintenance verify` checks stock movements, prices and the audit trail too;
  `maintenance purge` and `maintenance stats` are new.
- A return can carry a reason and can be kept out of stock; `returns list`
  shows what came back. New setting `returns.window_days`.
- A payment can carry the reference of the bank statement.
- Products can be listed, renamed and retired, price changes keep their day,
  and `product price-list` prints the prices of a day.
- Suppliers, their invoices and receipts are entered from the command line.
- Stock can be shown and counted, and `stock reorder` proposes what to buy.
  New setting `stock.order_up_to`.
- Orders take the customer's own order number and dated notes, and drafts can
  have a quantity changed or a line removed. `order list` and `order history`
  show where orders stand.
- Customers have contact data, can be blocked, and are listed and edited from
  the command line, as are their addresses.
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
