"""python3 -m settlement_worker.give_thanks --store FILE run --day 2026-01-31 --payouts PAYOUTS"""
import argparse
import sqlite3
import sys

from settlement_worker.give_thanks import store, tell


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="give_thanks")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="the messages for the payouts sent before a day")
    run.add_argument("--day", required=True)
    run.add_argument("--payouts", required=True, help="the store of give_payouts")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    payouts = sqlite3.connect(args.payouts)
    payouts.row_factory = sqlite3.Row
    out.write("%d messages\n" % len(tell.tell(conn, payouts, args.day)))
    payouts.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
