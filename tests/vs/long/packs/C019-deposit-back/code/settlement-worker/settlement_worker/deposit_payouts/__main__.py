"""python3 -m settlement_worker.deposit_payouts --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.deposit_payouts import run, send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "deposit_payouts.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deposit_payouts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the payouts of the hand-ins of before a day").add_argument("--day", required=True)
    sub.add_parser("send", help="the transfer of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        with open(CONFIG, encoding="utf-8") as handle:
            rates = json.load(handle)["cents"]
        for row in run.run(conn, args.day, rates):
            out.write("%s %s %d cents\n" % (row["id"], row["handin_id"], row["cents"]))
    else:
        out.write("%d payouts, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
