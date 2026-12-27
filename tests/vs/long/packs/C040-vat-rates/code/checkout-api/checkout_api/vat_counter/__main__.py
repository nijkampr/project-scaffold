"""python3 -m checkout_api.vat_counter --store FILE take --rates rates.db --file sales.jsonl"""
import argparse
import json
import logging
import sys

from checkout_api.vat_counter import store, till
from checkout_api.vat_rates import store as rates_store


def main(argv=None, out=sys.stdout):
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="vat_counter")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("take", help="sales at the counters")
    one.add_argument("--file", required=True)
    one.add_argument("--rates", required=True, help="the store of vat_rates")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    rates = rates_store.connect(args.rates)
    with open(args.file, encoding="utf-8") as handle:
        made = [till.sell(conn, rates, json.loads(line)) for line in handle if line.strip()]
    rates.close()
    out.write("%d receipts\n" % len(made))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
