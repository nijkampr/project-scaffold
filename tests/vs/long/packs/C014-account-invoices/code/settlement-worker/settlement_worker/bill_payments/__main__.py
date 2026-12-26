"""python3 -m settlement_worker.bill_payments --store FILE take --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.bill_payments import remind, store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "bill_payments.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bill_payments")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("take", "the lines of the bank that wait"), ("remind", "the reminders of a day")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        out.write("%d payments\n" % len(take.run(conn, args.day)))
    else:
        with open(CONFIG, encoding="utf-8") as handle:
            config = json.load(handle)
        out.write("%d reminders\n" % len(remind.run(conn, args.day, config["fee_cents"], config["after_days"])))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
