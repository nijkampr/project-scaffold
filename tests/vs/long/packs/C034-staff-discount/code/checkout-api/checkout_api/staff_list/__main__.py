"""python3 -m checkout_api.staff_list --store FILE notice --message '{"staff": "E-1001", "kind": "leaves", ...}'"""
import argparse
import json
import sys

from checkout_api.staff_list import notice, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="staff_list")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("notice", help="a notice of HR").add_argument("--message", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    notice.take(conn, json.loads(args.message))
    conn.close()
    out.write("taken\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
