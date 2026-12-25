"""python3 -m settlement_worker.shelf_credits --store FILE run --day 2026-01-31 --lines FILE --picks FILE"""
import argparse
import json
import sys

from settlement_worker.shelf_credits import door, run, send, store


def other(path):
    """The store of another module, to read."""
    import sqlite3
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shelf_credits")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("door", help="messages of the carriers, one JSON object a line").add_argument("--file", required=True)
    one = sub.add_parser("run", help="the credits for the parcels dropped before a day")
    one.add_argument("--day", required=True)
    one.add_argument("--lines", required=True, help="the store of the promise")
    one.add_argument("--picks", required=True, help="the store of picking")
    sub.add_parser("send", help="the transfer of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "door":
        with open(args.file, encoding="utf-8") as handle:
            messages = [json.loads(line) for line in handle if line.strip()]
        for message in messages:
            door.take(conn, message)
        out.write("%d messages\n" % len(messages))
    elif args.command == "run":
        out.write("%d credits\n" % len(run.run(conn, args.day, other(args.lines), other(args.picks))))
    else:
        out.write("%d credits, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
