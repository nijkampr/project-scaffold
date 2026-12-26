"""python3 -m checkout_api.cold_holds --store PATH judge --day YYYY-MM-DD [--limit TENTHS]
python3 -m checkout_api.cold_holds --store PATH release ORDER --who NAME --day YYYY-MM-DD
python3 -m checkout_api.cold_holds --store PATH hold ORDER --who NAME
"""
import argparse
import json
import os
import sys

from checkout_api.cold_holds import judge, quality, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "cold_holds.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="cold_holds")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("judge")
    one.add_argument("--day", required=True)
    one.add_argument("--limit", type=int, help="tenths of a degree, when not the one of the settings")
    one = sub.add_parser("release")
    one.add_argument("order")
    one.add_argument("--who", required=True)
    one.add_argument("--day", required=True)
    one = sub.add_parser("hold")
    one.add_argument("order")
    one.add_argument("--who", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    try:
        if args.command == "judge":
            with open(CONFIG, encoding="utf-8") as handle:
                limit = args.limit if args.limit is not None else json.load(handle)["limit_tenths"]
            out.write("%d holds\n" % len(judge.run(conn, args.day, limit)))
        elif args.command == "release":
            out.write("released\n" if quality.release(conn, args.order, args.who, args.day) else "no hold to release\n")
        else:
            out.write("held\n" if quality.hold(conn, args.order, args.who) else "not held\n")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
