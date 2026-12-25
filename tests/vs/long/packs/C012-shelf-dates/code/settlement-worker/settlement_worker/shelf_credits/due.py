"""What a customer gets back for a parcel."""
import datetime as dt


def days_left(bb, day):
    """How many days a pack with that date still had on the day it arrived."""
    return (dt.date.fromisoformat(bb) - dt.date.fromisoformat(day)).days


def due(conn, lines, picks, parcel, day):
    """The cents to give back for a parcel that was dropped on day. lines and picks: connections to the stores of the
    promise and of picking. A line that support paid by hand is settled."""
    cents = 0
    found = picks.execute("SELECT DISTINCT line FROM scans WHERE parcel = ? ORDER BY line", (parcel,)).fetchall()
    for one in found:
        line = lines.execute("SELECT * FROM lines WHERE id = ?", (one["line"],)).fetchone()
        if line is None or line["marked"]:
            continue
        if conn.execute("SELECT 1 FROM by_hand WHERE line = ?", (line["id"],)).fetchone():
            continue
        for pick in picks.execute("SELECT * FROM scans WHERE line = ? AND parcel = ? ORDER BY id", (line["id"], parcel)):
            if days_left(pick["bb"], day) < line["promise_days"]:
                cents += line["unit_cents"] * pick["packs"]
    return cents
