"""Noordbank: semicolon separated, names cut at 24."""

#+ 2025-06-05 noordbank: header, line and trailer
def header(run_date):
    return "H;NOORD;%s" % run_date.replace("-", "")


def line(merchant, payout_line):
    return "D;" + payout_line


def trailer(count, total_minor):
    return "T;%d;%d" % (count, total_minor)
#-
