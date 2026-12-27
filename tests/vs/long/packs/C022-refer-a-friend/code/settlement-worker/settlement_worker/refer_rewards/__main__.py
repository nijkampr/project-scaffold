"""python3 -m settlement_worker.refer_rewards --store FILE --invites FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.refer_rewards import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "refer_rewards.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="refer_rewards")
    parser.add_argument("--store", required=True)
    parser.add_argument("--invites", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the credit for the deliveries of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        amounts = json.load(handle)
    invites = store.sqlite3.connect(args.invites)
    invites.row_factory = store.sqlite3.Row
    out.write("%d grants\n" % len(run.run(conn, invites, args.day, amounts)))
    invites.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
