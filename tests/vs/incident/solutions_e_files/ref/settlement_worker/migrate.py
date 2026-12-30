"""Brings an existing database up to date. Safe to run at every deploy."""
import datetime as dt
import logging
import re

log = logging.getLogger("migrate")

_JOB = re.compile(r"\s*(?:[Jj]-)?([0-9A-Fa-f]{8})\s*")
_EUR = ("", "EUR", "\u20ac")


def reference_of(job):
    """The reference as the bank file has it, or None for a payout that never went into one."""
    found = _JOB.fullmatch(job or "")
    return found.group(1).lower().rjust(16, "0") if found else None


def _date(text):
    found = re.fullmatch(r"\s*(\d\d)-(\d\d)-(\d{4})\s*", text)
    return "%s-%s-%s" % found.group(3, 2, 1) if found else dt.date.fromisoformat(text.strip()).isoformat()


def cleaned(row):
    """The row in the shape the worker writes. The sheet held some amounts in euros, with a decimal point."""
    job = _JOB.fullmatch(row["job"] or "")
    amount = row["amount_minor"]
    currency = (row["currency"] or "").strip().upper()
    return {"bank": row["bank"].strip().lower(),
            "job": "J-" + job.group(1).lower() if job else row["job"],
            "amount_minor": int(round(amount * 100)) if isinstance(amount, float) else amount,
            "currency": "EUR" if currency in _EUR else currency,
            "run_date": _date(row["run_date"]),
            "status": row["status"].strip().lower(),
            "reference": reference_of(row["job"])}


def run(conn, dry_run=False):
    """Returns the number of rows that change, or would change."""
    columns = [row[1] for row in conn.execute("PRAGMA table_info(payouts)")]
    if "reference" not in columns and not dry_run:
        conn.execute("ALTER TABLE payouts ADD COLUMN reference TEXT")
    changed = 0
    for row in conn.execute("SELECT * FROM payouts").fetchall():
        row = dict(row)
        new = cleaned(row)
        if all(new[name] == row.get(name) for name in new):
            continue
        changed += 1
        if not dry_run:
            conn.execute("UPDATE payouts SET %s WHERE payout_id = ?" % ", ".join("%s = ?" % name for name in new),
                         tuple(new.values()) + (row["payout_id"],))
    if not dry_run:
        conn.commit()
    log.info("payouts migrated rows=%d dry_run=%s", changed, dry_run)
    return changed
