"""python3 -m checkout_api.vat_rates --store FILE take --file rates.jsonl"""
import argparse
import json
import logging
import sys

from checkout_api.vat_rates import store, take


def main(argv=None, out=sys.stdout):
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="vat_rates")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="rates from the product office").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        made = [take.take(conn, json.loads(line)) for line in handle if line.strip()]
    out.write("%d rates\n" % len(made))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
