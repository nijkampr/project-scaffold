"""python3 -m settlement_worker.standin_credits --store FILE run --day 2026-01-31"""
import argparse
import json
import sys

from settlement_worker.standin_credits import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="standin_credits")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the money back for what was handed back").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d credits\n" % len(run.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
