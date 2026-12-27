"""python3 -m ledger_service.standin_claims --store FILE run --day 2026-01-31"""
import argparse
import json
import sys

from ledger_service.standin_claims import claim, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="standin_claims")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the claims up to a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d claims\n" % len(claim.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
