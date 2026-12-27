"""python3 -m settlement_worker.park_pay --store FILE pay --day 2026-01-31"""
import argparse
import sys

from settlement_worker.park_pay import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="park_pay")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("pay", help="the night run").add_argument("--day", required=True)
    sub.add_parser("send", help="the transfer").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "pay":
        out.write("%d payments\n" % len(run.run(conn, args.day)))
    else:
        out.write("%d sent\n" % len(run.send(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
