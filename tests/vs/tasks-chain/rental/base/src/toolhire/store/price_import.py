"""A supplier sends new cost prices as a CSV file: `code;cost` or `code,cost`, one part per line.

The whole file is read and checked before anything changes, so a mistake on line 40 leaves lines 1 to 39 as they were.
"""
import csv

from toolhire.errors import HireError
from toolhire.rules import money
from toolhire.store import audit, parts, suppliers


def read(path):
    """[(code, cents)] of the file. A first line that says what the columns are is skipped."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        text = handle.read()
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise HireError("%s is empty" % path)
    delimiter = ";" if lines[0].count(";") >= lines[0].count(",") and ";" in lines[0] else ","
    rows = list(csv.reader(lines, delimiter=delimiter))
    if rows and rows[0] and rows[0][0].strip().lower() == "code":
        rows = rows[1:]
    found, seen = [], set()
    for number, row in enumerate(rows, 1):
        if len(row) < 2:
            raise HireError("line %d: a code and a cost" % number)
        code, cost = row[0].strip().upper(), row[1].strip()
        if delimiter == ";":
            cost = cost.replace(",", ".")
        if code in seen:
            raise HireError("line %d: %s is in the file twice" % (number, code))
        seen.add(code)
        found.append((code, money.parse(cost)))
    return found


def changes(conn, supplier_id, rows):
    """(code, old cost, new cost) of the lines that would change something."""
    suppliers.get(conn, supplier_id)
    found = []
    for code, cents in rows:
        part = parts.get(conn, code)
        if part["supplier_id"] != supplier_id:
            raise HireError("part %s comes from %s" % (code, part["supplier_name"]))
        if part["cost_cents"] != cents:
            found.append((code, part["cost_cents"], cents))
    return found


def apply(conn, supplier_id, path):
    """Orders that were made already keep the cost they were made with."""
    found = changes(conn, supplier_id, read(path))
    for code, old, new in found:
        part = parts.get(conn, code)
        conn.execute("UPDATE parts SET cost_cents = ? WHERE id = ?", (new, part["id"]))
        audit.record(conn, "part", part["id"], "cost", old=old, new=new)
    return found
