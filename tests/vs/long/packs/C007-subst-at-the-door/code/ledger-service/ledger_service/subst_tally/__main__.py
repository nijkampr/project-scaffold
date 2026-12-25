"""python3 -m ledger_service.subst_tally --store FILE run --day 2026-01-31"""
import argparse
import sys

from ledger_service.subst_tally import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="subst_tally")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the totals of the day before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d articles\n" % count.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
