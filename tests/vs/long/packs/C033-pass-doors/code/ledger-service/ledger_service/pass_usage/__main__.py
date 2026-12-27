"""python3 -m ledger_service.pass_usage --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from ledger_service.pass_usage import count, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "pass_usage.json")


def settings():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pass_usage")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="the count of a day")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d free\n" % count.run(conn, args.day))
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
