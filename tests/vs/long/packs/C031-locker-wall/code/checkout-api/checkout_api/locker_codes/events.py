"""The messages of the walls: a driver put a parcel in, a customer opened a box, a code was turned away."""
import datetime as dt
import json
import logging
import os

from checkout_api.locker_codes import push

log = logging.getLogger("events")
CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "locker_codes.json")


def hold_hours(kind):
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)["hold_hours"][kind]


def later(at, hours):
    moment = dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ") + dt.timedelta(hours=hours)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def put(conn, message):
    """A driver scanned a parcel into a box. The time the customer has starts now."""
    until = later(message["at"], hold_hours(message["kind"]))
    conn.execute("INSERT OR REPLACE INTO parcels VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'waiting', NULL)",
                 (message["parcel"], message["order"], message["shop"], message["wall"], message["box"], message["kind"],
                  message["cents"], message["at"], until))
    row = conn.execute("SELECT * FROM parcels WHERE id = ?", (message["parcel"],)).fetchone()
    push.send(conn, row, message["at"])


def opened(conn, message):
    """A customer opened a box with the code of the order. Then the order is picked up."""
    conn.execute("INSERT OR IGNORE INTO opens VALUES (?, ?, ?)", (message["msg"], message["order"], message["at"]))
    conn.execute("UPDATE parcels SET state = 'collected', done_at = ? WHERE order_no = ? AND state = 'waiting'",
                 (message["at"], message["order"]))


def refused(conn, message):
    conn.execute("INSERT OR IGNORE INTO knocks VALUES (?, ?, ?, ?, ?)",
                 (message["msg"], message["order"], message["wall"], message["at"], message["reason"]))


def acked(conn, message):
    """A wall says it took a push, and for how long the code now works by its clock."""
    log.info("push taken push=%s wall=%s valid_for_s=%d", message["push"], message["wall"], message["valid_for_s"])


def take(conn, message):
    """Handles one message of a wall. message: its fields as a dict."""
    with conn:
        {"put": put, "opened": opened, "refused": refused, "ack": acked}[message["type"]](conn, message)
    if message["type"] != "ack":
        log.info("message taken msg=%s type=%s wall=%s box=%s", message["msg"], message["type"], message["wall"],
                 message["box"])
