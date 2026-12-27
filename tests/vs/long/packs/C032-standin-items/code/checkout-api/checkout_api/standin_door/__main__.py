"""python3 -m checkout_api.standin_door --store FILE take --file messages.jsonl"""
import argparse
import json
import sys

from checkout_api.standin_door import door, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="standin_door")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="messages of the driver app, a JSON object a line").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        messages = [json.loads(line) for line in handle if line.strip()]
    for message in messages:
        door.take(conn, message)
    out.write("%d messages\n" % len(messages))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
