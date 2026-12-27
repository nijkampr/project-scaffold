"""python3 -m settlement_worker.wait_charges --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.wait_charges import invoice, run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "wait_charges.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="wait_charges")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="make the charges").add_argument("--day", required=True)
    sub.add_parser("invoice", help="put the open charges on the invoices").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    if args.command == "run":
        out.write("%d charges\n" % len(run.run(conn, args.day, config["grace_minutes"], config["cents"])))
    else:
        out.write("%d invoiced\n" % invoice.invoice(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
