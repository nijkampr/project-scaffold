"""python3 -m settlement_worker.vat_reprints --store FILE take --receipts receipts.db --file asks.jsonl"""
import argparse
import json
import logging
import sys

from settlement_worker.vat_reprints import reprint, store
from checkout_api.vat_receipts import store as receipt_store


def main(argv=None, out=sys.stdout):
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="vat_reprints")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("take", help="who asked for a receipt again")
    one.add_argument("--file", required=True)
    one.add_argument("--receipts", required=True, help="the store of vat_receipts")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    receipts = receipt_store.connect(args.receipts)
    with open(args.file, encoding="utf-8") as handle:
        made = [ident for line in handle if line.strip() for ident in reprint.print_again(conn, receipts, json.loads(line))]
    receipts.close()
    out.write("%d lines\n" % len(made))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
