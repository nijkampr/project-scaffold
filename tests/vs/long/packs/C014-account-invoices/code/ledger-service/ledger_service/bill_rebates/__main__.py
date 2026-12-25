"""python3 -m ledger_service.bill_rebates --store FILE run --day 2026-02-01"""
import argparse
import sys

from ledger_service.bill_rebates import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bill_rebates")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the rebates, on the first of a month").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d rebates\n" % len(run.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
