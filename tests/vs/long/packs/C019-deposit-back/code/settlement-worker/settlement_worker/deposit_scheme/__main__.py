"""python3 -m settlement_worker.deposit_scheme --store FILE claim --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.deposit_scheme import claim, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "deposit_scheme.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deposit_scheme")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("claim", help="the days before a day").add_argument("--day", required=True)
    sub.add_parser("send", help="what goes out on a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "claim":
        with open(CONFIG, encoding="utf-8") as handle:
            rates = json.load(handle)["cents"]
        out.write("%d claims\n" % len(claim.run(conn, args.day, rates)))
    else:
        out.write("%d claims sent\n" % claim.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
