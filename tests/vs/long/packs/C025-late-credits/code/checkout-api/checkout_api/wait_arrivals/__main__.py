"""python3 -m checkout_api.wait_arrivals --store FILE show --drop DL-1"""
import argparse
import json
import os
import sys

from checkout_api.wait_arrivals import store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="wait_arrivals")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("show", help="the arrival at one drop").add_argument("--drop", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    for row in conn.execute("SELECT * FROM arrivals WHERE drop_id = ?", (args.drop,)):
        out.write("%s %s %s\n" % (row["drop_id"], row["arrived"], row["msg"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
