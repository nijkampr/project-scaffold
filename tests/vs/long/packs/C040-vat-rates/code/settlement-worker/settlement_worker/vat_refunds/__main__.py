"""python3 -m settlement_worker.vat_refunds --store FILE take --receipts receipts.db --file presses.jsonl"""
import argparse
import json
import logging
import sys

from settlement_worker.vat_refunds import refund, store
from checkout_api.vat_receipts import store as receipt_store


def main(argv=None, out=sys.stdout):
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="vat_refunds")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("take", help="what support pressed")
    one.add_argument("--file", required=True)
    one.add_argument("--receipts", required=True, help="the store of vat_receipts")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    receipts = receipt_store.connect(args.receipts)
    with open(args.file, encoding="utf-8") as handle:
        made = [refund.take_back(conn, message) if "refund" in message else refund.make(conn, receipts, message)
                for message in (json.loads(line) for line in handle if line.strip())]
    receipts.close()
    out.write("%d rows\n" % len([one for one in made if one]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
