"""python3 -m checkout_api.recall_notices --store FILE run --day 2026-01-31 --holds FILE"""
import argparse
import sys

from checkout_api.recall_notices import find, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="recall_notices")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    run_args = sub.add_parser("run", help="make the warnings")
    run_args.add_argument("--day", required=True)
    run_args.add_argument("--holds", required=True, help="the store of the holds")
    sub.add_parser("send", help="send what is open").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d warnings\n" % len(find.run(conn, args.day, args.holds)))
    else:
        out.write("%d sent\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
