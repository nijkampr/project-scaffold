-- Every table of the shop. Run on each start, so it only makes what is not there yet.
CREATE TABLE IF NOT EXISTS tool_groups (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS tools (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    group_id INTEGER NOT NULL REFERENCES tool_groups(id),
    day_cents INTEGER NOT NULL,
    week_cents INTEGER NOT NULL,
    value_cents INTEGER NOT NULL,
    retired INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    street TEXT,
    town TEXT,
    email TEXT,
    phone TEXT,
    blocked INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS rentals (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    tool_id INTEGER NOT NULL REFERENCES tools(id),
    out_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT,
    price_cents INTEGER NOT NULL,
    late_cents INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY,
    rental_id INTEGER NOT NULL REFERENCES rentals(id),
    date TEXT NOT NULL,
    cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS closed_days (
    date TEXT PRIMARY KEY,
    note TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL,
    entity TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    detail TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS suppliers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    town TEXT,
    email TEXT,
    phone TEXT,
    lead_days INTEGER NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS parts (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
    cost_cents INTEGER NOT NULL,
    reorder_level INTEGER NOT NULL,
    order_size INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS part_moves (
    id INTEGER PRIMARY KEY,
    part_id INTEGER NOT NULL REFERENCES parts(id),
    date TEXT NOT NULL,
    count INTEGER NOT NULL,
    reason TEXT NOT NULL,
    note TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS purchase_orders (
    id INTEGER PRIMARY KEY,
    supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
    made TEXT NOT NULL,
    sent TEXT,
    expected TEXT,
    state TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS purchase_lines (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES purchase_orders(id),
    part_id INTEGER NOT NULL REFERENCES parts(id),
    count INTEGER NOT NULL,
    cost_cents INTEGER NOT NULL,
    received INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS staff (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS shifts (
    id INTEGER PRIMARY KEY,
    staff_id INTEGER NOT NULL REFERENCES staff(id),
    date TEXT NOT NULL,
    start INTEGER NOT NULL,
    end INTEGER NOT NULL,
    cancelled INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS till_entries (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,
    kind TEXT NOT NULL,
    cents INTEGER NOT NULL,
    note TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS till_closings (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,
    expected_cents INTEGER NOT NULL,
    counted_cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS inspections (
    id INTEGER PRIMARY KEY,
    tool_id INTEGER NOT NULL REFERENCES tools(id),
    date TEXT NOT NULL,
    inspector TEXT NOT NULL,
    result TEXT NOT NULL,
    valid_until TEXT,
    note TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stocktakes (
    id INTEGER PRIMARY KEY,
    started TEXT NOT NULL,
    finished TEXT,
    counted_by TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stocktake_scans (
    id INTEGER PRIMARY KEY,
    stocktake_id INTEGER NOT NULL REFERENCES stocktakes(id),
    tool_id INTEGER NOT NULL REFERENCES tools(id),
    place TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS delivery_runs (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,
    driver_id INTEGER NOT NULL REFERENCES staff(id)
);
CREATE TABLE IF NOT EXISTS delivery_stops (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES delivery_runs(id),
    rental_id INTEGER NOT NULL REFERENCES rentals(id),
    kind TEXT NOT NULL,
    position INTEGER NOT NULL,
    note TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS accessories (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    group_id INTEGER NOT NULL REFERENCES tool_groups(id),
    owned INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS accessory_loans (
    id INTEGER PRIMARY KEY,
    rental_id INTEGER NOT NULL REFERENCES rentals(id),
    accessory_id INTEGER NOT NULL REFERENCES accessories(id),
    count INTEGER NOT NULL,
    returned INTEGER NOT NULL DEFAULT 0,
    lost INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS quotes (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    tool_id INTEGER NOT NULL REFERENCES tools(id),
    made TEXT NOT NULL,
    valid_until TEXT NOT NULL,
    days INTEGER NOT NULL,
    price_cents INTEGER NOT NULL,
    withdrawn INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tool_specs (
    tool_id INTEGER PRIMARY KEY REFERENCES tools(id),
    weight_grams INTEGER,
    power TEXT,
    watts INTEGER,
    noise_db INTEGER,
    size TEXT
);
CREATE TABLE IF NOT EXISTS tool_warnings (
    id INTEGER PRIMARY KEY,
    tool_id INTEGER NOT NULL REFERENCES tools(id),
    text TEXT NOT NULL,
    withdrawn INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS vehicles (
    id INTEGER PRIMARY KEY,
    plate TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    inspection_due TEXT,
    sold INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS vehicle_trips (
    id INTEGER PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
    date TEXT NOT NULL,
    odometer INTEGER NOT NULL,
    purpose TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS vehicle_fuel (
    id INTEGER PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
    date TEXT NOT NULL,
    decilitres INTEGER NOT NULL,
    cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS trainings (
    id INTEGER PRIMARY KEY,
    staff_id INTEGER NOT NULL REFERENCES staff(id),
    group_id INTEGER NOT NULL REFERENCES tool_groups(id),
    date TEXT NOT NULL,
    until TEXT
);
CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY,
    rental_id INTEGER NOT NULL REFERENCES rentals(id),
    date TEXT NOT NULL,
    subject TEXT NOT NULL,
    text TEXT NOT NULL,
    closed TEXT
);
CREATE TABLE IF NOT EXISTS complaint_notes (
    id INTEGER PRIMARY KEY,
    complaint_id INTEGER NOT NULL REFERENCES complaints(id),
    staff_id INTEGER NOT NULL REFERENCES staff(id),
    date TEXT NOT NULL,
    text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chores (
    id INTEGER PRIMARY KEY,
    text TEXT NOT NULL,
    due TEXT NOT NULL,
    every TEXT NOT NULL,
    staff_id INTEGER REFERENCES staff(id),
    finished TEXT
);
CREATE TABLE IF NOT EXISTS claims (
    id INTEGER PRIMARY KEY,
    staff_id INTEGER NOT NULL REFERENCES staff(id),
    date TEXT NOT NULL,
    cents INTEGER NOT NULL,
    what TEXT NOT NULL,
    state TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS found_items (
    id INTEGER PRIMARY KEY,
    rental_id INTEGER NOT NULL REFERENCES rentals(id),
    date TEXT NOT NULL,
    what TEXT NOT NULL,
    outcome TEXT,
    settled TEXT
);
