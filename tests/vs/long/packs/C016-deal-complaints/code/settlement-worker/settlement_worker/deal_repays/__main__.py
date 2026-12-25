"""python3 -m settlement_worker.deal_repays --store FILE run|send --day 2026-01-31"""
import argparse
import sys

from settlement_worker.deal_repays import run, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deal_repays")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("run", "the repays of what was short before a day"), ("send", "the transfer of a day")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d repays\n" % len(run.run(conn, args.day, store.next_id)))
    else:
        out.write("%d repays, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
