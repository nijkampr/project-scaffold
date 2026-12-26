"""python3 -m checkout_api.takeback_signal --store FILE take --file FILE, a message of JSON a line"""
import argparse
import json
import sys

from checkout_api.takeback_signal import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="takeback_signal")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="what the gateway has for us").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        taken = [count.take(conn, json.loads(line)) for line in handle if line.strip()]
    conn.commit()
    conn.close()
    out.write("%d counted\n" % len([one for one in taken if one]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
