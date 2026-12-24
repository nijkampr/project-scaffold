"""Leiebank: a label per field."""

#+ 2025-10-14 leiebank: labelled fields
def header(run_date):
    return "DATE=%s" % run_date


def line(merchant, payout_line):
    reference, name, amount = payout_line.split(";")
    return "REF=%s|NAME=%s|AMOUNT=%s" % (reference, name, amount)


def trailer(count, total_minor):
    return "COUNT=%d|TOTAL=%d" % (count, total_minor)
#-
