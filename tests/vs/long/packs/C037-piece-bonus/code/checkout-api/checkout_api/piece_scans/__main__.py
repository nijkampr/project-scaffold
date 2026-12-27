"""The job of the handhelds: it is handed the messages in files, a line of JSON each."""
import argparse
import json
import sys

from checkout_api.piece_scans import intake, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="piece_scans")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="take a file of messages").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        messages = [json.loads(line) for line in handle if line.strip()]
    for message in messages:
        intake.take(conn, message)
    conn.commit()
    conn.close()
    out.write("%d messages\n" % len(messages))
    return 0


if __name__ == "__main__":
    sys.exit(main())
