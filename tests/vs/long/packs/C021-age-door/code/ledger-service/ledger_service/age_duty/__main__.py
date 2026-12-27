"""python3 -m ledger_service.age_duty --store FILE claim --day 2026-01-31 | file --day 2026-02-02"""
import argparse
import json
import os
import sys

from ledger_service.age_duty import claim, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "age_duty.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="age_duty")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("claim", help="claims for what is back")
    one.add_argument("--day", required=True)
    one = sub.add_parser("file", help="the filing of a Monday")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "claim":
        with open(CONFIG, encoding="utf-8") as handle:
            rates = json.load(handle)["cents_per_litre"]
        out.write("%d claims\n" % len(claim.run(conn, args.day, rates)))
    else:
        out.write("%d filed\n" % len(claim.file(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
