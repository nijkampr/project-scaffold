"""python3 -m settlement_worker.bill_cards --store FILE take --day 2026-01-31"""
import argparse
import sys

from settlement_worker.bill_cards import store, take


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bill_cards")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="the lines of the provider that wait").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d receipts\n" % len(take.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
