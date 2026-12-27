"""python3 -m checkout_api.standin_picks --store FILE take --file messages.jsonl"""
import argparse
import json
import sys

from checkout_api.standin_picks import picks, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="standin_picks")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("take", "messages of the handhelds, a JSON object a line"), ("switch", "turns of the customers' switch")):
        sub.add_parser(name, help=text).add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        messages = [json.loads(line) for line in handle if line.strip()]
    for message in messages:
        (picks.take if args.command == "take" else picks.switch)(conn, message)
    out.write("%d messages\n" % len(messages))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
