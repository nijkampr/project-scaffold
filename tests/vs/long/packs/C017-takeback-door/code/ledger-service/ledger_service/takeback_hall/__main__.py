"""python3 -m ledger_service.takeback_hall --store FILE take --file FILE, a message of JSON a line"""
import argparse
import json
import sys

from ledger_service.takeback_hall import scan, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="takeback_hall")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="what the gateway has for us").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        taken = [scan.take(conn, json.loads(line)) for line in handle if line.strip()]
    conn.commit()
    conn.close()
    out.write("%d taken\n" % len([one for one in taken if one]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
