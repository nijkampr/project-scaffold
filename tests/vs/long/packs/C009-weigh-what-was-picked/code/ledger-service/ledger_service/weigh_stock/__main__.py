"""python3 -m ledger_service.weigh_stock --store FILE count --day 2026-01-31"""
import argparse
import sys

from ledger_service.weigh_stock import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="weigh_stock")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("count", help="count what left the halls").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    for hall, grams in sorted(count.run(conn, args.day).items()):
        out.write("%s %d g\n" % (hall, grams))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
