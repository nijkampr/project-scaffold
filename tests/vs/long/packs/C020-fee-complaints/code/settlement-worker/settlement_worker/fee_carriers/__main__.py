"""python3 -m settlement_worker.fee_carriers --store FILE run --day 2026-01-31"""
import argparse
import sys

from settlement_worker.fee_carriers import share, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="fee_carriers")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the shares for the vans of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d shares\n" % len(share.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
