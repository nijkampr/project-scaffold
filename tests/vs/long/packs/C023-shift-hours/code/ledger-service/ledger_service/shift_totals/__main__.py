"""python3 -m ledger_service.shift_totals --store FILE count --day 2026-01-31 --stints CLOCKS"""
import argparse
import sys

from ledger_service.shift_totals import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shift_totals")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("count", help="the totals of the days before a day")
    one.add_argument("--day", required=True)
    one.add_argument("--stints", required=True, help="the store of checkout_api.shift_clocks")
    args = parser.parse_args(argv)
    conn, stints = store.connect(args.store), store.stints(args.stints)
    out.write("%d totals\n" % count.run(conn, stints, args.day))
    stints.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
