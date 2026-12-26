"""python3 -m settlement_worker.bin_rent --store FILE charge --week 2026-01-26"""
import argparse
import json
import os
import sys

from settlement_worker.bin_rent import charge, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config", "bin_rent.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bin_rent")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("charge", help="the rent of a week").add_argument("--week", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        out.write("%d bins\n" % charge.run(conn, args.week, json.load(handle)["cents_per_bin"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
