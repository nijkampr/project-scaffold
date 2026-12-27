"""python3 -m settlement_worker.staff_room --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.staff_room import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "staff_room.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="staff_room")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the credits and give-backs of what came in before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        rate = json.load(handle)["rate_percent"]
    out.write("%d credits, %d give-backs\n" % run.run(conn, args.day, rate))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
