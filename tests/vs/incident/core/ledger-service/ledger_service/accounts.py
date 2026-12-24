"""The chart of accounts. A line names an account as group or group:owner."""

#+ 2025-04-23 accounts: the groups and which side they grow on
GROUPS = {"cash": "debit", "clearing": "debit", "merchant": "credit", "fee": "credit", "reserve": "credit",
          "tax": "credit"}


def group(account):
    name = account.split(":")[0]
    if name not in GROUPS:
        raise ValueError("unknown account group %r" % name)
    return name
#-

#+ 2025-06-13 accounts: the balance as a reader expects it
def natural(account, total):
    return total if GROUPS[group(account)] == "debit" else -total
#-

#+ 2025-11-07 accounts: an owner is needed where money belongs to somebody
OWNED = frozenset(("merchant", "reserve"))


def check(account):
    name = group(account)
    if name in OWNED and ":" not in account:
        raise ValueError("%s needs an owner" % name)
    return account
#-

#+ 2026-02-24 accounts: the owner of an account, for the statements
def owner(account):
    return account.split(":", 1)[1] if ":" in account else None
#-
