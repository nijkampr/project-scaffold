"""python3 -m settlement_worker.wait_points --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.wait_points import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "wait_points.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="wait_points")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="make the credits").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    out.write("%d credits\n" % len(run.run(conn, args.day, config["grace_minutes"], config["cents"])))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
