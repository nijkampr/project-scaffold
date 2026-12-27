"""python3 -m settlement_worker.pass_surcharge --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.pass_surcharge import charge, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "pass_surcharge.json")


def settings():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pass_surcharge")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="the surcharges of the deliveries of a day")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        config = settings()
        for ident in charge.run(conn, args.day, config["cents"], config["first_day"]):
            out.write("%s\n" % ident)
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
