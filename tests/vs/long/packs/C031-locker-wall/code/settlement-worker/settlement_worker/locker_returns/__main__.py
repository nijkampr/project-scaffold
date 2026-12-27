"""python3 -m settlement_worker.locker_returns --store FILE run --day 2026-01-31"""
import argparse
import sys

from settlement_worker.locker_returns import run, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="locker_returns")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("run", "the returns of what ran out before a day"), ("send", "the transfer of a Monday or Wednesday")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d returns\n" % len(run.run(conn, args.day)))
    else:
        out.write("%d sent\n" % send.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
