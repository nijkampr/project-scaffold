"""Kadebank: fixed width records."""

#+ 2025-06-11 kadebank: fixed width records
def header(run_date):
    return "0%-8s%-31s" % (run_date.replace("-", ""), "KADEBANK PAYOUT")


def line(merchant, payout_line):
    reference, name, amount = payout_line.split(";")
    return "1%-16s%-24s%12s" % (reference[-16:], name[:24], amount.replace(",", ""))


def trailer(count, total_minor):
    return "9%06d%014d" % (count, total_minor)
#-
