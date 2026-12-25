"""python3 -m settlement_worker.slot_fines --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.slot_fines import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "slot_fines.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="slot_fines")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="take in the arrivals and fine").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    out.write("%d fines\n" % run.run(conn, args.day, config["fine_cents"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
