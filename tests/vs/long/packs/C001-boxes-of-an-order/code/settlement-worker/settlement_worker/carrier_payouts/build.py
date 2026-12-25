"""The nightly run: one payout per depot for the day before."""
import logging

from settlement_worker.carrier_payouts import parcels

log = logging.getLogger("build")


def payout_id(depot, day):
    return "CP-%s-%s" % (depot, day.replace("-", ""))


def build(conn, depot, day, rate_cents):
    """Makes the payout of a depot and a day, or makes an open one again. Returns its row, None on a day without scans.

    An open payout keeps the rate it was made with. One that was sent is left as it is.
    """
    ident = payout_id(depot, day)
    codes = [row["code"] for row in conn.execute("SELECT code FROM scans WHERE depot = ? AND day = ?", (depot, day))]
    row = conn.execute("SELECT * FROM payouts WHERE id = ?", (ident,)).fetchone()
    if not codes or (row and row["state"] == "sent"):
        return row
    rate = row["rate_cents"] if row else rate_cents
    parcel_count = parcels.count(codes)
    with conn:
        conn.execute("INSERT INTO payouts VALUES (?, ?, ?, ?, ?, ?, 'open', NULL) ON CONFLICT (id) DO UPDATE SET "
                     "parcels = excluded.parcels, amount_cents = excluded.amount_cents",
                     (ident, depot, day, parcel_count, rate, parcel_count * rate))
    log.info("payout built payout=%s scans=%d parcels=%d rate=%d amount=%d", ident, len(codes), parcel_count, rate,
             parcel_count * rate)
    return conn.execute("SELECT * FROM payouts WHERE id = ?", (ident,)).fetchone()


def run(conn, day, tariff):
    """tariff: {depot: cents per parcel}."""
    return [row for row in (build(conn, depot, day, rate) for depot, rate in sorted(tariff.items())) if row]
