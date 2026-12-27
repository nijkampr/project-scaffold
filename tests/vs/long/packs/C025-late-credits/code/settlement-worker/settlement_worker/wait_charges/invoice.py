"""The open charges go on the invoices of the carriers on Monday."""
import logging

log = logging.getLogger("invoice")


def invoice(conn, day):
    """Returns how many charges went on an invoice."""
    with conn:
        many = conn.execute("UPDATE charges SET state = 'invoiced', invoiced_on = ? WHERE state = 'open'", (day,)).rowcount
    log.info("invoices sent charges=%d", many)
    return many
