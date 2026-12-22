# API

The public functions of `shop.api`. `conn` comes from `init` or `connect`,
`cfg` from `load_config`. Amounts are whole cents, percentages basis points,
dates YYYY-MM-DD text. A request that cannot be carried out raises
`shop.errors.ShopError`.

## Compatibility

The functions on this page keep working for callers written against earlier versions: new parameters are optional and go last, and returned keys are only added to.

## Setup

- `init(path)`: make or upgrade a database, returns `conn`
- `connect(path)`: open an existing database
- `load_config(path)`: the checked configuration

## Catalog and customers

- `add_product(conn, sku, name, price_cents, category=None)`: product id
- `set_price(conn, sku, price_cents, date=None)`
- `price_on(conn, sku, date)`: cents, or none
- `retire_product(conn, sku)`, `restore_product(conn, sku)`
- `set_supplier(conn, sku, supplier_id)`
- `add_customer(conn, name, limit_cents=None)`: customer id
- `add_address(conn, customer_id, street, city, country="NL")`: address id
- `points(conn, customer_id)`: loyalty points
- `customer(conn, customer_id)`: `id`, `name`, `limit_cents`, `contact`, `email`, `phone`, `blocked_reason`
- `edit_customer(conn, customer_id, name=None, contact=None, email=None, phone=None, limit_cents=None)`
- `block_customer(conn, customer_id, reason)`, `unblock_customer(conn, customer_id)`

## Orders

- `create_order(conn, cfg, customer_id, date, currency=None)`: order id; EUR when no [currency](currencies.md) is given
- `set_currency(conn, cfg, order_id, code)`
- `set_address(conn, order_id, address_id)`
- `add_line(conn, cfg, order_id, sku, qty)`: line number
- `set_discount(conn, order_id, line_no, discount_bp)`
- `confirm_order(conn, cfg, order_id, date)`
- `cancel_order(conn, order_id)`
- `copy_order(conn, cfg, order_id, date)`: id of the new order
- `order(conn, order_id)`: the order as a dict with `currency`, `fx_ppm`, `lines`, `net_cents`, `vat_cents`, `gross_cents`, the amounts in the currency of the order
- `order_total(conn, order_id)`: returns the gross total in cents, in the currency of the order
- `audit_entries(conn, order_id)`: dicts with `seq`, `order_id`, `action`, `fields`
- `set_reference(conn, order_id, reference)`
- `set_quantity(conn, order_id, line_no, qty)`
- `remove_line(conn, order_id, line_no)`
- `add_note(conn, order_id, text, date)`: note id
- `order_rows(conn, customer_id=None, status=None)`: `id`, `status`, `date`, `customer_id`, `customer`, `reference`

## Money

- `pay(conn, order_id, amount_cents, date, reference=None)`: payment id; the amount is in the currency of the order
- `open_amount(conn, order_id)`: cents still to pay, in the currency of the order
- `return_goods(conn, order_id, line_no, qty, date, reason=None, restock=True, cfg=None)`: return id; the return window is checked when `cfg` is given

## Reports

Amounts that add up more than one order are in EUR.

- `sales_rows(conn, start, end)`: `sku`, `qty`, `net_cents`
- `vat_rows(conn, start, end)`: `vat_bp`, `net_cents`, `vat_cents`
- `top_customer_rows(conn, limit=None)`: `customer_id`, `customer`, `gross_cents`
- `daily_rows(conn)`: `day`, `orders`, `net_cents`, `vat_cents`, `gross_cents`
- `overdue_rows(conn, date=None)`: `order_id`, `invoice`, `customer_id`, `customer`, `due_date`, `days_late`, `open_cents`, `currency` (of `open_cents`, the currency of the order)
- `aging_rows(conn, date=None)`: `customer_id`, `customer`, `current`, `days_1_30`, `days_31_60`, `days_over_60`, `total`
- `stock_value_rows(conn)`: `sku`, `name`, `price_cents`, `category`, `on_hand`, `value_cents`
- `unit_rows(conn, start, end)`: `sku`, `sold`, `returned`
- `movement_rows(conn, start, end)`: `sku`, `in`, `out`
- `return_rows(conn, start, end)`: `sku`, `reason`, `qty`
- `price_change_rows(conn, start, end)`: `date`, `sku`, `old_cents`, `new_cents`
- `category_rows(conn)`: `category`, `products`, `on_hand`
- `purchase_rows(conn, start, end)`: `supplier_id`, `supplier`, `invoices`, `shop_cents`
- `unsold_rows(conn, start, end)`: `sku`, `name`
- `backorder_rows(conn)`: `sku`, `short`, `orders`

## Lists and imports

- `import_products(conn, path, date=None)`: `added`, `repriced`
- `import_customers(conn, path)`: number added
- `remove_address(conn, address_id)`
- `find(conn, text)`: (kind, key, name) tuples

## Purchasing and stock

- `add_supplier(conn, name, currency="EUR", email=None)`: supplier id
- `record_purchase(conn, cfg, supplier_id, number, date, lines, currency=None)`: invoice id; `lines` is a list of `(sku, qty, unit_cents)`
- `receive_purchase(conn, invoice_id, date)`: receipt id
- `reorder_rows(conn, cfg)`: `sku`, `on_hand`, `level`, `short`
- `reorder_proposals(conn, cfg)`: the same and `order`, `supplier`, `currency`, `unit_cents`
- `start_count(conn, date)`: count id
- `set_counted(conn, count_id, sku, counted)`
- `close_count(conn, count_id)`: number of differences booked

## Exchange and upkeep

- `export_json(conn, path)`: number of records
- `import_json(conn, path)`: number of records
- `export_csv(conn, directory)`: paths written
- `export_ledger(conn, path)`: number of rows
- `rebuild_summary(conn)`: number of days
- `verify_books(conn)`: list of problems, empty when all is well
- `purge_drafts(conn, before)`: cancels drafts dated before `before`, returns their ids
