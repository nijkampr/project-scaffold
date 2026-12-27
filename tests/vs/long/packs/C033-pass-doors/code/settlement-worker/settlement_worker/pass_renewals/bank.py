"""What the bank says about a charge."""
import logging

log = logging.getLogger("bank")


def answer(conn, charge, result, day):
    """result: paid or failed. A paid charge moves the last day of its pass to the end of the period."""
    row = conn.execute("SELECT * FROM charges WHERE id = ?", (charge,)).fetchone()
    conn.execute("UPDATE charges SET state = ?, answered_on = ? WHERE id = ?", (result, day, charge))
    if result == "paid":
        conn.execute("UPDATE passes SET until_day = MAX(until_day, ?) WHERE id = ?", (row["to_day"], row["pass_id"]))
    log.info("charge answered charge=%s pass=%s result=%s", charge, row["pass_id"], result)
