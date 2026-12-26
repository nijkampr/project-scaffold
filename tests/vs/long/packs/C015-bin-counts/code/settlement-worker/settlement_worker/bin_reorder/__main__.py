"""python3 -m settlement_worker.bin_reorder --store FILE propose --day 2026-01-31"""
import argparse
import sys

from settlement_worker.bin_reorder import propose, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bin_reorder")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("propose", help="proposals for the lows of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d proposals\n" % len(propose.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
