"""python3 -m settlement_worker.plan_refunds --store FILE run --day 2026-01-21"""
import argparse
import sys

from settlement_worker.plan_refunds import run, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="plan_refunds")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("run", "the refunds of the plans that ended before a day"), ("send", "the transfer")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        for row in run.run(conn, args.day):
            out.write("%s %s %d cents\n" % (row["id"], row["member"], row["cents"]))
    else:
        out.write("%d refunds, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
