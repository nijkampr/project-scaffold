"""Many new tools at once, from a CSV file with the columns code, name, group, day, week, value.

Every line is checked before the first tool is added: a file with a mistake adds nothing.
"""
import csv

from toolhire.errors import HireError
from toolhire.rules import money
from toolhire.store import tools

COLUMNS = ("code", "name", "group", "day", "week", "value")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            raise HireError("the file has no column %s" % ", ".join(missing))
        return list(reader)


def check(conn, rows):
    """The rows as values ready to store, or an error that names the line."""
    ready, seen = [], set()
    for number, row in enumerate(rows, 2):
        code = (row["code"] or "").strip()
        name = (row["name"] or "").strip()
        if not code or not name:
            raise HireError("line %d: a tool needs a code and a name" % number)
        if code in seen or conn.execute("SELECT 1 FROM tools WHERE code = ?", (code,)).fetchone():
            raise HireError("line %d: there is already a tool %s" % (number, code))
        seen.add(code)
        try:
            tools.group(conn, row["group"])
            amounts = [money.parse(row[key] or "") for key in ("day", "week", "value")]
        except HireError as error:
            raise HireError("line %d: %s" % (number, error))
        ready.append((code, name, row["group"], *amounts))
    if not ready:
        raise HireError("no tools in the file")
    return ready


def load(conn, path):
    ready = check(conn, read(path))
    for code, name, group_name, day, week, value in ready:
        tools.add(conn, code, name, group_name, day, week, value)
    return len(ready)
