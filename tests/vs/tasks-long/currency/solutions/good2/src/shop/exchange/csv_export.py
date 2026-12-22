"""orders.csv and order_lines.csv, for spreadsheets.

Amounts are whole cents and percentages basis points, as they are stored.
"""
import csv
import os

ORDER_COLUMNS = ("id", "customer_id", "address_id", "status", "date", "confirm_date",
                 "due_date", "copied_from", "reference", "currency", "fx_ppm")
LINE_COLUMNS = ("id", "order_id", "line_no", "product_id", "description", "qty",
                "unit_cents", "discount_bp", "vat_bp", "kind")


def _write(conn, path, table, columns):
    sql = "SELECT %s FROM %s ORDER BY id" % (", ".join(columns), table)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        for row in conn.execute(sql):
            writer.writerow(["" if row[name] is None else row[name] for name in columns])


def write(conn, directory):
    """Write both files into the folder, which is made when needed."""
    os.makedirs(directory, exist_ok=True)
    paths = [os.path.join(directory, "orders.csv"),
             os.path.join(directory, "order_lines.csv")]
    _write(conn, paths[0], "orders", ORDER_COLUMNS)
    _write(conn, paths[1], "order_lines", LINE_COLUMNS)
    return paths
