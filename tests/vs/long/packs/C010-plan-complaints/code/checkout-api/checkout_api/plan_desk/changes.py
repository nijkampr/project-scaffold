"""A change a member makes in the app: pause, resume or end."""
import logging

log = logging.getLogger("changes")
STATES = {"pause": "paused", "resume": "active", "end": "ended"}


def take(conn, message):
    """message: {msg, member, kind, tapped, at}. tapped: the time on the phone, at: when it reached us. Returns the state
    of the member afterwards, None for a message that was taken before."""
    with conn:
        if conn.execute("SELECT 1 FROM changes WHERE msg = ?", (message["msg"],)).fetchone():
            return None
        row = conn.execute("SELECT state FROM members WHERE member = ?", (message["member"],)).fetchone()
        last = conn.execute("SELECT MAX(tapped_at) FROM changes WHERE member = ?", (message["member"],)).fetchone()[0]
        conn.execute("INSERT INTO changes VALUES (?, ?, ?, ?, ?)", (
            message["msg"], message["member"], message["kind"], message["tapped"], message["at"]))
        state = row["state"]
        if last is None or message["tapped"] > last:
            state = STATES[message["kind"]]
            conn.execute("UPDATE members SET state = ? WHERE member = ?", (state, message["member"]))
    log.info("change taken msg=%s member=%s kind=%s tapped=%s", message["msg"], message["member"], message["kind"],
             message["tapped"])
    return state
