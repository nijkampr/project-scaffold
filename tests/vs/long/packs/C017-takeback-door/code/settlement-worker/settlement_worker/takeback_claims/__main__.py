"""python3 -m settlement_worker.takeback_claims --store FILE run --day 2026-01-31"""
import argparse
import sys

from settlement_worker.takeback_claims import run, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="takeback_claims")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the nightly claims").add_argument("--day", required=True)
    sub.add_parser("send", help="the weekly post").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d claims\n" % len(run.run(conn, args.day)))
    elif args.command == "send":
        out.write("%d sent\n" % len(send.send(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
