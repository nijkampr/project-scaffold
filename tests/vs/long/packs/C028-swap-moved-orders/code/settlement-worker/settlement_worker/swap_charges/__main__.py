"""python3 -m settlement_worker.swap_charges --store FILE run --day 2026-01-31 --orders FILE"""
import argparse
import json
import os
import sys

from settlement_worker.swap_charges import run, send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "swap_charges.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="swap_charges")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="what the changes of before a day leave open")
    one.add_argument("--day", required=True)
    one.add_argument("--orders", required=True, help="the store of swap_moves")
    sub.add_parser("send", help="the debits of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        with open(CONFIG, encoding="utf-8") as handle:
            price = json.load(handle)["cents_per_zone"]
        out.write("%d charges\n" % len(run.run(conn, args.orders, args.day, price)))
    else:
        out.write("%d charges, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
