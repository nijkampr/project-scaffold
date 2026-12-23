"""The audit trail: one entry per change of stored data."""
import datetime


def record(conn, entity, entity_id, action, **fields):
    detail = " ".join("%s=%s" % (key, fields[key]) for key in sorted(fields))
    conn.execute("INSERT INTO audit (at, entity, entity_id, action, detail) VALUES (?, ?, ?, ?, ?)",
                 (datetime.date.today().isoformat(), entity, entity_id, action, detail))


def entries(conn, entity=None):
    sql, values = "SELECT * FROM audit", ()
    if entity is not None:
        sql, values = sql + " WHERE entity = ?", (entity,)
    return conn.execute(sql + " ORDER BY id", values).fetchall()
