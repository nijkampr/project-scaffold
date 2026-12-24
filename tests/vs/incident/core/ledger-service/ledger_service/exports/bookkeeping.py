"""The journal file of the bookkeeper: one block per entry, debit before credit."""

#+ 2025-09-12 export: the journal of the bookkeeper
def block(entry, date):
    lines = sorted(entry["lines"], key=lambda item: -item[1])
    body = ["%s %-24s %12d" % ("D" if value > 0 else "C", account, abs(value)) for account, value in lines]
    return "\n".join(["JOURNAL %s %s" % (date, entry["entry_id"])] + body)
#-

#+ 2025-12-09 export: the journal of a day ends with its total
def journal(entries, date):
    total = sum(v for e in entries for _, v in e["lines"] if v > 0)
    return "\n\n".join([block(e, date) for e in entries] + ["TOTAL %d" % total]) + "\n"
#-
