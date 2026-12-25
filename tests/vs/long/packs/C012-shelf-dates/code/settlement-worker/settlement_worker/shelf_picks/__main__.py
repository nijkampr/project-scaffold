"""python3 -m settlement_worker.shelf_picks --store FILE take --file SCANS.jsonl"""
import argparse
import json
import sys

from settlement_worker.shelf_picks import store, take


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shelf_picks")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="scans, one JSON object a line").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        messages = [json.loads(line) for line in handle if line.strip()]
    out.write("%d scans\n" % len([take.take(conn, one) for one in messages]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
