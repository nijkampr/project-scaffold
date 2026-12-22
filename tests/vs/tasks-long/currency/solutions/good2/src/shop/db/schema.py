"""The tables of the shop as SQL, one group per migration step.

The statements of a released step are never edited: a later change is a new
step in migrations.py.
"""

CORE_TABLES = (
    """CREATE TABLE categories (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL UNIQUE
    )""",
    """CREATE TABLE products (
        id INTEGER PRIMARY KEY,
        sku TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        price_cents INTEGER NOT NULL,
        category_id INTEGER REFERENCES categories(id)
    )""",
    """CREATE TABLE price_history (
        id INTEGER PRIMARY KEY,
        product_id INTEGER NOT NULL REFERENCES products(id),
        price_cents INTEGER NOT NULL
    )""",
    """CREATE TABLE customers (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL
    )""",
    """CREATE TABLE addresses (
        id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL REFERENCES customers(id),
        street TEXT NOT NULL,
        city TEXT NOT NULL,
        country TEXT NOT NULL
    )""",
    """CREATE TABLE orders (
        id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL REFERENCES customers(id),
        address_id INTEGER REFERENCES addresses(id),
        status TEXT NOT NULL,
        date TEXT NOT NULL,
        confirm_date TEXT,
        due_date TEXT,
        copied_from INTEGER REFERENCES orders(id)
    )""",
    """CREATE TABLE order_lines (
        id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL REFERENCES orders(id),
        line_no INTEGER NOT NULL,
        product_id INTEGER REFERENCES products(id),
        description TEXT NOT NULL,
        qty INTEGER NOT NULL,
        unit_cents INTEGER NOT NULL,
        discount_bp INTEGER NOT NULL DEFAULT 0,
        vat_bp INTEGER NOT NULL,
        UNIQUE (order_id, line_no)
    )""",
    """CREATE TABLE audit (
        id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL,
        action TEXT NOT NULL,
        fields TEXT NOT NULL
    )""",
    """CREATE TABLE payments (
        id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL REFERENCES orders(id),
        date TEXT NOT NULL,
        amount_cents INTEGER NOT NULL
    )""",
)

RETURN_TABLES = (
    """CREATE TABLE returns (
        id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL REFERENCES orders(id),
        date TEXT NOT NULL
    )""",
    """CREATE TABLE return_lines (
        id INTEGER PRIMARY KEY,
        return_id INTEGER NOT NULL REFERENCES returns(id),
        line_no INTEGER NOT NULL,
        qty INTEGER NOT NULL,
        net_cents INTEGER NOT NULL,
        vat_cents INTEGER NOT NULL
    )""",
    """CREATE TABLE daily_sales (
        day TEXT PRIMARY KEY,
        orders INTEGER NOT NULL,
        net_cents INTEGER NOT NULL,
        vat_cents INTEGER NOT NULL,
        gross_cents INTEGER NOT NULL
    )""",
)

PURCHASING_TABLES = (
    """CREATE TABLE suppliers (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        currency TEXT NOT NULL
    )""",
    """CREATE TABLE purchase_invoices (
        id INTEGER PRIMARY KEY,
        supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
        number TEXT NOT NULL,
        date TEXT NOT NULL,
        currency TEXT NOT NULL,
        fx_ppm INTEGER NOT NULL,
        UNIQUE (supplier_id, number)
    )""",
    """CREATE TABLE purchase_lines (
        id INTEGER PRIMARY KEY,
        invoice_id INTEGER NOT NULL REFERENCES purchase_invoices(id),
        line_no INTEGER NOT NULL,
        product_id INTEGER NOT NULL REFERENCES products(id),
        qty INTEGER NOT NULL,
        unit_cents INTEGER NOT NULL
    )""",
    """CREATE TABLE receipts (
        id INTEGER PRIMARY KEY,
        invoice_id INTEGER NOT NULL UNIQUE REFERENCES purchase_invoices(id),
        date TEXT NOT NULL
    )""",
    """CREATE TABLE stock_movements (
        id INTEGER PRIMARY KEY,
        product_id INTEGER NOT NULL REFERENCES products(id),
        qty INTEGER NOT NULL,
        reason TEXT NOT NULL,
        ref INTEGER NOT NULL,
        date TEXT NOT NULL
    )""",
)

# Columns added after the tables above were released.
LATER_COLUMNS = (
    "ALTER TABLE order_lines ADD COLUMN kind TEXT NOT NULL DEFAULT 'goods'",
    "ALTER TABLE customers ADD COLUMN limit_cents INTEGER",
    "ALTER TABLE products ADD COLUMN reorder_level INTEGER",
)

ORDER_AND_CONTACT_COLUMNS = (
    "ALTER TABLE orders ADD COLUMN reference TEXT",
    "ALTER TABLE customers ADD COLUMN contact TEXT",
    "ALTER TABLE customers ADD COLUMN email TEXT",
    "ALTER TABLE customers ADD COLUMN phone TEXT",
    "ALTER TABLE customers ADD COLUMN blocked_reason TEXT",
    """CREATE TABLE order_notes (
        id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL REFERENCES orders(id),
        date TEXT NOT NULL,
        text TEXT NOT NULL
    )""",
)

CATALOG_AND_STOCK = (
    "ALTER TABLE price_history ADD COLUMN date TEXT",
    "ALTER TABLE products ADD COLUMN retired INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE products ADD COLUMN supplier_id INTEGER REFERENCES suppliers(id)",
    "ALTER TABLE suppliers ADD COLUMN email TEXT",
    """CREATE TABLE stock_counts (
        id INTEGER PRIMARY KEY,
        date TEXT NOT NULL,
        closed INTEGER NOT NULL DEFAULT 0
    )""",
    """CREATE TABLE stock_count_lines (
        id INTEGER PRIMARY KEY,
        count_id INTEGER NOT NULL REFERENCES stock_counts(id),
        product_id INTEGER NOT NULL REFERENCES products(id),
        expected INTEGER NOT NULL,
        counted INTEGER NOT NULL,
        UNIQUE (count_id, product_id)
    )""",
)

RETURN_AND_PAYMENT_COLUMNS = (
    "ALTER TABLE returns ADD COLUMN reason TEXT",
    "ALTER TABLE returns ADD COLUMN restock INTEGER NOT NULL DEFAULT 1",
    "ALTER TABLE payments ADD COLUMN reference TEXT",
)

# An order from before has EUR and the rate of one.
ORDER_CURRENCY_COLUMNS = (
    "ALTER TABLE orders ADD COLUMN currency TEXT NOT NULL DEFAULT 'EUR'",
    "ALTER TABLE orders ADD COLUMN fx_ppm INTEGER NOT NULL DEFAULT 1000000",
)
