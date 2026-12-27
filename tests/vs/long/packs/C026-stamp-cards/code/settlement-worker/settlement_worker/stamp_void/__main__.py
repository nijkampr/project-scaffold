"""python3 -m settlement_worker.stamp_void --store FILE run --day 2026-01-31"""
import argparse
import sys

from settlement_worker.stamp_void import run, store

def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="stamp_void")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the cancellations of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    for ident in run.run(conn, args.day):
        out.write("%s\n" % ident)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
