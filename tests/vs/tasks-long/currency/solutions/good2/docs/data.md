# Data

One SQLite file. `id` columns are whole numbers handed out in order. Dates are
text written YYYY-MM-DD.

## Tables and columns

| Table | Columns |
|---|---|
| `categories` | `id`, `name` |
| `products` | `id`, `sku`, `name`, `price_cents`, `category_id`, `reorder_level`, `retired`, `supplier_id` |
| `price_history` | `id`, `product_id`, `price_cents`, `date` |
| `customers` | `id`, `name`, `limit_cents`, `contact`, `email`, `phone`, `blocked_reason` |
| `addresses` | `id`, `customer_id`, `street`, `city`, `country` |
| `orders` | `id`, `customer_id`, `address_id`, `status`, `date`, `confirm_date`, `due_date`, `copied_from`, `reference`, `currency`, `fx_ppm` |
| `order_notes` | `id`, `order_id`, `date`, `text` |
| `order_lines` | `id`, `order_id`, `line_no`, `product_id`, `description`, `qty`, `unit_cents`, `discount_bp`, `vat_bp`, `kind` |
| `audit` | `id`, `order_id`, `action`, `fields` |
| `payments` | `id`, `order_id`, `date`, `amount_cents`, `reference` |
| `returns` | `id`, `order_id`, `date`, `reason`, `restock` |
| `return_lines` | `id`, `return_id`, `line_no`, `qty`, `net_cents`, `vat_cents` |
| `daily_sales` | `day`, `orders`, `net_cents`, `vat_cents`, `gross_cents` |
| `suppliers` | `id`, `name`, `currency`, `email` |
| `purchase_invoices` | `id`, `supplier_id`, `number`, `date`, `currency`, `fx_ppm` |
| `purchase_lines` | `id`, `invoice_id`, `line_no`, `product_id`, `qty`, `unit_cents` |
| `receipts` | `id`, `invoice_id`, `date` |
| `stock_movements` | `id`, `product_id`, `qty`, `reason`, `ref`, `date` |
| `stock_counts` | `id`, `date`, `closed` |
| `stock_count_lines` | `id`, `count_id`, `product_id`, `expected`, `counted` |

`orders.status` is `draft`, `confirmed` or `cancelled`. `order_lines.kind` is
`goods` or `shipping`; a shipping line has no product. `audit.fields` is a JSON
list of name and value pairs.

## Export and import

`export json` writes every record of every table above except `daily_sales`,
which is a summary and not a record. `import json` loads such a file into an
empty database and then recomputes the summary.

`export csv` writes `orders.csv` and `order_lines.csv`, one column per column
of the table, under the same name. Amounts are whole cents.

Every stored field of a record is part of the JSON export and its import and of the CSV export of that record; an import file written before a field existed gets the field's default.

The defaults are:

| Field | Default |
|---|---|
| `products.reorder_level` | none, the level of the configuration counts |
| `customers.limit_cents` | none, no credit limit |
| `order_lines.kind` | `goods` |
| `orders.reference` | none |
| `orders.currency` | `EUR` |
| `orders.fx_ppm` | `1000000`, the rate of EUR |
| `products.retired` | `0`, on sale |
| `products.supplier_id` | none |
| `price_history.date` | none |
| `suppliers.email` | none |
| `payments.reference` | none |
| `returns.reason` | none |
| `returns.restock` | `1`, put back into stock |
| `customers.contact`, `email`, `phone` | none |
| `customers.blocked_reason` | none, the customer is not blocked |

An import is refused as a whole when the file holds a field that is not known,
lacks a field without a default, or the database already has records.

## The file format

The JSON file is an object with `"format": 1` and one list per table, each
record an object with the column names as keys. Values are whole numbers, text
or `null`.
