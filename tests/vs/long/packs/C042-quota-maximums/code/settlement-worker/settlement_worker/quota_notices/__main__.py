"""python3 -m settlement_worker.quota_notices --store FILE run --day 2026-01-31"""
import argparse
import sys

from settlement_worker.quota_notices import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="quota_notices")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the notices of a night").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d sent\n" % len(run.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
