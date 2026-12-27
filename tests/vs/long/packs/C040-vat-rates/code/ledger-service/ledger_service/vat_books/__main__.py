"""python3 -m ledger_service.vat_books --store FILE book --day 2026-01-31 --receipts R --counter C --desk D --refunds F"""
import argparse
import logging
import sys

from ledger_service.vat_books import book, store
from checkout_api.vat_counter import store as counter_store
from checkout_api.vat_desk import store as desk_store
from checkout_api.vat_receipts import store as receipt_store
from settlement_worker.vat_refunds import store as refund_store


def main(argv=None, out=sys.stdout):
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="vat_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("book", help="the nightly entries")
    one.add_argument("--day", required=True)
    for name in ("receipts", "counter", "desk", "refunds"):
        one.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    others = [kind.connect(path) for kind, path in ((receipt_store, args.receipts), (counter_store, args.counter),
                                                    (desk_store, args.desk), (refund_store, args.refunds))]
    out.write("%d entries\n" % len(book.run(conn, args.day, *others)))
    for other in others:
        other.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
