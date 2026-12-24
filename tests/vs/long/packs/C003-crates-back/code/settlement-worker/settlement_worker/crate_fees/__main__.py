"""python3 -m settlement_worker.crate_fees --store FILE charge --day 2026-01-31"""
import argparse
import sys

from settlement_worker.crate_fees import charge, collect, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="crate_fees")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("charge", "the charges for the bookings of before a day"), ("collect", "the debit of a Wednesday")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "charge":
        out.write("%d charges\n" % len(charge.run(conn, args.day)))
    else:
        out.write("%d collected\n" % collect.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
