"""Tools and their groups."""
import sqlite3

from toolhire.errors import HireError
from toolhire.store import audit


def add_group(conn, name):
    name = name.strip()
    if not name:
        raise HireError("a group needs a name")
    try:
        new = conn.execute("INSERT INTO tool_groups (name) VALUES (?)", (name,)).lastrowid
    except sqlite3.IntegrityError:
        raise HireError("there is already a group %s" % name)
    audit.record(conn, "group", new, "create", name=name)
    return new


def group(conn, name):
    row = conn.execute("SELECT * FROM tool_groups WHERE lower(name) = lower(?)", (name,)).fetchone()
    if row is None:
        raise HireError("no group %s" % name)
    return row


def add(conn, code, name, group_name, day_cents, week_cents, value_cents):
    group_id = group(conn, group_name)["id"]
    try:
        new = conn.execute("INSERT INTO tools (code, name, group_id, day_cents, week_cents, value_cents) "
                           "VALUES (?, ?, ?, ?, ?, ?)", (code, name, group_id, day_cents, week_cents, value_cents)).lastrowid
    except sqlite3.IntegrityError:
        raise HireError("there is already a tool %s" % code)
    audit.record(conn, "tool", new, "create", code=code, day=day_cents, week=week_cents, value=value_cents)
    return new


def get(conn, code):
    row = conn.execute("SELECT t.*, g.name AS group_name FROM tools t JOIN tool_groups g ON g.id = t.group_id "
                       "WHERE t.code = ?", (code,)).fetchone()
    if row is None:
        raise HireError("no tool %s" % code)
    return row


def listing(conn, group_name=None):
    sql = ("SELECT t.*, g.name AS group_name FROM tools t JOIN tool_groups g ON g.id = t.group_id "
           "WHERE t.retired = 0")
    values = ()
    if group_name is not None:
        sql, values = sql + " AND t.group_id = ?", (group(conn, group_name)["id"],)
    return conn.execute(sql + " ORDER BY t.code", values).fetchall()


def retire(conn, code):
    tool = get(conn, code)
    conn.execute("UPDATE tools SET retired = 1 WHERE id = ?", (tool["id"],))
    audit.record(conn, "tool", tool["id"], "retire", retired=1)
