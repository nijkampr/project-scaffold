"""python3 -m settlement_worker.shift_slips --store FILE write --day 2026-02-02 --lines PAY"""
import argparse
import sys

from settlement_worker.shift_slips import store, write


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shift_slips")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("write", help="the slips of a Monday")
    one.add_argument("--day", required=True)
    one.add_argument("--lines", required=True, help="the store of settlement_worker.shift_pay")
    args = parser.parse_args(argv)
    conn, lines = store.connect(args.store), store.lines(args.lines)
    out.write("%d slips\n" % write.write(conn, lines, args.day))
    lines.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
