"""python3 -m settlement_worker.recall_claims --store FILE make --day 2026-01-31"""
import argparse
import sys

from settlement_worker.recall_claims import claim, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="recall_claims")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("make", help="the claims that are due").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d claims\n" % len(claim.make(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
