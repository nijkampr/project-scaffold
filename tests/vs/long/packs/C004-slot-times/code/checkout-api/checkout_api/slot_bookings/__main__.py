"""python3 -m checkout_api.slot_bookings --store FILE run"""
import argparse
import json
import os
import sys

from checkout_api.slot_bookings import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "slot_bookings.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="slot_bookings")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="take what the app asked for")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    out.write("%d requests\n" % run.run(conn, config["cents"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
