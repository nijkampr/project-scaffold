"""The payout file of one bank: a header, a line per payout and a trailer that adds up."""
import logging

from settlement_worker import payout
from settlement_worker.banks import kadebank, leiebank, noordbank, polderbank

log = logging.getLogger("bankfile")

BANKS = {"noordbank": noordbank, "kadebank": kadebank, "polderbank": polderbank, "leiebank": leiebank}


#+ 2025-06-04 bankfile: a header and a trailer around the lines
def build(bank, run_date, payouts):
    module = BANKS[bank]
    lines = [module.header(run_date)]
    for merchant, job, amount_minor in payouts:
        lines.append(module.line(merchant, payout.payout_line(merchant, job, amount_minor)))
    lines.append(module.trailer(len(payouts), sum(p[2] for p in payouts)))
    return "\r\n".join(lines) + "\r\n"
#-

#+ 2025-08-28 bankfile: cut a run into files of the batch size
def batches(payouts, size):
    if size < 1:
        raise ValueError("batch size")
    for start in range(0, len(payouts), size):
        yield payouts[start:start + size]
#-

#+ 2026-03-06 bankfile: larger batches, one log line per file
def write_all(bank, run_date, payouts, settings, sink):
    count = 0
    for chunk in batches(payouts, settings["payout.batch_size"]):
        sink(build(bank, run_date, chunk))
        count += 1
    log.info("bank files written bank=%s files=%d payouts=%d", bank, count, len(payouts))
    return count
#-
