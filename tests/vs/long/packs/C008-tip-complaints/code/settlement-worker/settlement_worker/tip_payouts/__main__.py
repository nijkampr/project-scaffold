"""python3 -m settlement_worker.tip_payouts --store FILE run --day 2026-01-31
python3 -m settlement_worker.tip_payouts --store FILE send --day 2026-02-04"""
import argparse
import sys

from settlement_worker.tip_payouts import run, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="tip_payouts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the lines of the night").add_argument("--day", required=True)
    sub.add_parser("send", help="the transfer to the carriers").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d lines\n" % len(run.run(conn, args.day)))
    else:
        out.write("%d sent\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
