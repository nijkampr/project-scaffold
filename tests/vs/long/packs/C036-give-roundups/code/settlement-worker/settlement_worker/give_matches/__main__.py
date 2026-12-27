"""python3 -m settlement_worker.give_matches --store FILE match --month 2026-01-05 --charity animal-rest --day 2026-02-05 \
--gifts CHECKOUT"""
import argparse
import sqlite3
import sys

from settlement_worker.give_matches import match, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="give_matches")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("match", help="the match of one charity and month")
    for name in ("--month", "--charity", "--day", "--gifts"):
        one.add_argument(name, required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    gifts = sqlite3.connect(args.gifts)
    gifts.row_factory = sqlite3.Row
    out.write("%d cents\n" % match.match(conn, gifts, args.month, args.charity, args.day))
    gifts.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
