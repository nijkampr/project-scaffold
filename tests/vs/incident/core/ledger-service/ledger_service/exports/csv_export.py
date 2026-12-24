"""Plain rows for the accounting package."""

#+ 2025-07-22 export: one row per line of an entry
def rows(entries):
    for entry in entries:
        for account, amount in entry["lines"]:
            yield (entry["entry_id"], account, amount)
#-

#+ 2025-08-22 export: a semicolon in a name would start a new column
def clean(text):
    return str(text).replace(";", " ").replace("\n", " ")


def render(entries):
    return "".join("%s;%s;%d\n" % (clean(e), clean(a), v) for e, a, v in rows(entries))
#-
