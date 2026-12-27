"""The night run: each new notice is held against the permits, and one a permit covers is objected to."""
import logging

from checkout_api.park_permits import store

log = logging.getLogger("check")


def covers(permit, town, plate, at):
    """Whether the permit allows that van to stand in that town at that moment (2026-01-27T10:15:00Z)."""
    day, clock = at[:10], at[11:16]
    return (permit["state"] == "granted" and permit["town"] == town and permit["plate"] == plate
            and permit["entered_on"] <= day <= permit["to_day"] and permit["open_at"] <= clock <= permit["close_at"])


def run(conn, day):
    """Checks the notices that came in up to the day and were not checked. Returns the ids of the objections made."""
    permits = conn.execute("SELECT * FROM permits ORDER BY id").fetchall()
    made = []
    rows = conn.execute("SELECT * FROM seen WHERE came_on <= ? AND notice NOT IN (SELECT notice FROM checks) ORDER BY notice",
                        (day,)).fetchall()
    for row in rows:
        found = next((p["id"] for p in permits if covers(p, row["town"], row["plate"], row["at"])), "")
        conn.execute("INSERT INTO checks VALUES (?, ?, ?)", (row["notice"], found, day))
        if found:
            ident = store.next_id(conn, "contests", "PK")
            conn.execute("INSERT INTO contests VALUES (?, ?, ?, 'open', ?, NULL)", (ident, row["notice"], found, day))
            log.info("objection made contest=%s notice=%s permit=%s", ident, row["notice"], found)
            made.append(ident)
    conn.commit()
    return made


def send(conn, day):
    """Sends the open objections to the towns. Returns their ids."""
    rows = conn.execute("SELECT id FROM contests WHERE state = 'open' ORDER BY id").fetchall()
    for row in rows:
        conn.execute("UPDATE contests SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
        log.info("objection sent contest=%s", row["id"])
    conn.commit()
    return [row["id"] for row in rows]
