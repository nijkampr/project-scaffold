"""Sums over the lines of the entries."""
from ledger_service import accounts

#+ 2025-05-02 balances: the total of one account
def of(conn, account):
    row = conn.execute("SELECT COALESCE(SUM(amount_minor), 0) FROM lines WHERE account = ?", (account,)).fetchone()
    return accounts.natural(account, row[0])
#-

#+ 2025-07-18 balances: the trial balance adds up to zero
def trial(conn):
    query = "SELECT account, SUM(amount_minor) FROM lines GROUP BY account ORDER BY account"
    rows = [(row[0], row[1]) for row in conn.execute(query)]
    return rows, sum(amount for _, amount in rows)
#-

#+ 2025-10-20 balances: what is owed to merchants
def owed_to_merchants(conn):
    query = "SELECT account, -SUM(amount_minor) FROM lines WHERE account LIKE 'merchant:%' GROUP BY account"
    return {row[0].split(":", 1)[1]: row[1] for row in conn.execute(query)}
#-

#+ 2026-03-05 balances: the merchants we owe more than a limit
def above(conn, limit_minor):
    return sorted(name for name, amount in owed_to_merchants(conn).items() if amount > limit_minor)
#-
