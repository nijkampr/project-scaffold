"""python3 -m settlement_worker.tip_charges --store FILE charge --day 2026-01-31
python3 -m settlement_worker.tip_charges --store FILE collect --day 2026-02-04"""
import argparse
import json
import os
import sys

from settlement_worker.tip_charges import charge, collect, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "tip_charges.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="tip_charges")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("charge", help="the charges of the night").add_argument("--day", required=True)
    sub.add_parser("collect", help="the open charges to the bank").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "charge":
        with open(CONFIG, encoding="utf-8") as handle:
            hours = json.load(handle)["change_hours"]
        out.write("%d charges\n" % len(charge.run(conn, args.day, hours)))
    else:
        out.write("%d collected\n" % collect.collect(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
