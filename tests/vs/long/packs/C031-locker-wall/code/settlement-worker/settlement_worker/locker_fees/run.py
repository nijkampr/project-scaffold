"""The nightly run: a fee for each parcel that was picked up and had stayed longer than it may."""
import datetime as dt
import json
import logging
import os
from zoneinfo import ZoneInfo

from settlement_worker.locker_fees import store

log = logging.getLogger("run")
NL = ZoneInfo("Europe/Amsterdam")
CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "locker_fees.json")


def cents_a_day():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)["cents_per_day"]


def date_of(at):
    """The day in the Netherlands of a moment."""
    return dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).astimezone(NL).date()


def start_of(conn, parcel):
    """When the free days of a parcel begin."""
    return conn.execute("SELECT MAX(at) FROM puts WHERE parcel = ?", (parcel,)).fetchone()[0]


def run(conn, day, rate=None):
    """Makes the fees of the parcels that were done before day. Returns their ids."""
    rate = cents_a_day() if rate is None else rate
    rows = conn.execute(
        "SELECT * FROM parcels WHERE state = 'collected' AND done_at < ? AND id NOT IN "
        "(SELECT parcel FROM fees) ORDER BY id", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            days = (date_of(row["done_at"]) - date_of(start_of(conn, row["id"]))).days - 1
            if days < 1:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO fees VALUES (?, ?, ?, ?, ?, 'open', NULL)", (ident, row["id"], days * rate, days, day))
            log.info("fee made fee=%s parcel=%s order=%s days=%d cents=%d", ident, row["id"], row["order_no"], days,
                     days * rate)
            made.append(ident)
    return made
