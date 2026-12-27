"""The nightly run: credit for both sides of an invitation once the friend has had a delivery."""
import logging

from settlement_worker.refer_rewards import grants

log = logging.getLogger("run")


def run(conn, invites, day, amounts):
    """invites: the store of the invitations. amounts: {"cents", "minimum_cents"}. Looks at the
    deliveries of before day. Returns the ids of the grants it made."""
    rows = conn.execute("SELECT * FROM orders WHERE state = 'delivered' AND delivered_at < ? AND cents >= ? "
                        "ORDER BY delivered_at, order_no", (day, amounts["minimum_cents"])).fetchall()
    made = []
    with conn:
        for row in rows:
            invite = invites.execute("SELECT * FROM invites WHERE friend = ? AND state = 'open'", (row["account"],)).fetchone()
            if invite is None or conn.execute("SELECT 1 FROM grants WHERE invite = ?", (invite["id"],)).fetchone():
                continue
            made += grants.give(conn, invite, row["order_no"], day, amounts)
    log.info("run finished orders=%d made=%d", len(rows), len(made))
    return made
