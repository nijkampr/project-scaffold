"""python3 -m settlement_worker.carrier_payouts --store FILE build --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.carrier_payouts import build, send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "carrier_payouts.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="carrier_payouts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("build", "the payouts of a day"), ("send", "the transfer of a Monday")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "build":
        with open(CONFIG, encoding="utf-8") as handle:
            tariff = json.load(handle)["cents_per_parcel"]
        for row in build.run(conn, args.day, tariff):
            out.write("%s %d parcels %d cents %s\n" % (row["id"], row["parcels"], row["amount_cents"], row["state"]))
    else:
        for depot, cents in sorted(send.send(conn, args.day).items()):
            out.write("%s %d cents\n" % (depot, cents))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
