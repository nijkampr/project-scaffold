"""python3 -m checkout_api.swap_moves --store FILE apply --at 2026-01-31T12:00:00Z"""
import argparse
import json
import os
import sys

from checkout_api.swap_moves import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config")


def setting(name, key):
    with open(os.path.join(CONFIG, name + ".json"), encoding="utf-8") as handle:
        return json.load(handle)[key]


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="swap_moves")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("apply", help="the changes that came in").add_argument("--at", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d changes\n" % len(run.apply(conn, args.at, setting("swap_parcels", "list_at"))))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
