"""python3 -m settlement_worker.slot_fees --store FILE charge --day 2026-01-31"""
import argparse
import sys

from settlement_worker.slot_fees import collect, run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="slot_fees")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("charge", help="take in the events and charge").add_argument("--day", required=True)
    sub.add_parser("collect", help="the debit of a Wednesday").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "charge":
        out.write("%d charges\n" % len(run.run(conn, args.day)))
    elif args.command == "collect":
        out.write("%d collected\n" % collect.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
