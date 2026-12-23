"""The fee of a market and the payout line of a bank for one settlement."""
import logging

from settlement_worker import banks, fees, reports

log = logging.getLogger("payout")


def fee_for(market, order):
    return fees.get(market).apply(order)


def payout_line(bank, record):
    line = banks.get(bank).apply(record)
    log.debug("payout line built bank=%s reference=%s", bank, line["reference"])
    return line


def report_line(report, record):
    return reports.get(report).apply(record)
