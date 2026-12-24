"""Polderbank: comma separated with a checksum in the trailer."""

#+ 2025-07-02 polderbank: comma separated with a checksum
def header(run_date):
    return "POLDER,%s" % run_date


def line(merchant, payout_line):
    reference, name, amount = payout_line.split(";")
    return ",".join((reference, name.replace(",", " "), amount.replace(",", ".")))


def trailer(count, total_minor):
    return "END,%d,%d,%d" % (count, total_minor, (total_minor + count) % 97)
#-
