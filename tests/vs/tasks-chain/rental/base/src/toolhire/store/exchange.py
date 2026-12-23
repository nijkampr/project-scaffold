"""The whole database as JSON, and the tables as CSV files."""
import csv
import json
import os

from toolhire.errors import HireError

# In the order an import needs them.
TABLES = ("tool_groups", "tools", "customers", "rentals", "payments", "closed_days", "audit",
          "suppliers", "parts", "part_moves", "purchase_orders", "purchase_lines",
          "staff", "shifts", "till_entries", "till_closings", "inspections", "stocktakes", "stocktake_scans",
          "delivery_runs", "delivery_stops", "accessories", "accessory_loans", "quotes", "tool_specs", "tool_warnings",
          "vehicles", "vehicle_trips", "vehicle_fuel", "trainings", "complaints", "complaint_notes",
          "chores", "claims", "found_items")


def export_json(conn, path):
    content = {table: [dict(row) for row in conn.execute("SELECT * FROM %s" % table)] for table in TABLES}
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(content, handle, indent=2)


def import_json(conn, path):
    """Into an empty database only."""
    with open(path, encoding="utf-8") as handle:
        content = json.load(handle)
    if any(conn.execute("SELECT 1 FROM %s LIMIT 1" % table).fetchone() for table in TABLES):
        raise HireError("import needs an empty database")
    for table in TABLES:
        for record in content.get(table, []):
            names = sorted(record)
            sql = "INSERT INTO %s (%s) VALUES (%s)" % (table, ", ".join(names), ", ".join("?" * len(names)))
            conn.execute(sql, [record[name] for name in names])


def export_csv(conn, folder):
    os.makedirs(folder, exist_ok=True)
    for table in TABLES:
        cursor = conn.execute("SELECT * FROM %s" % table)
        with open(os.path.join(folder, table + ".csv"), "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow([column[0] for column in cursor.description])
            writer.writerows(cursor.fetchall())
