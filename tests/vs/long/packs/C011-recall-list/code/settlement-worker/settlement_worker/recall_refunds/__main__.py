"""python3 -m settlement_worker.recall_refunds --store FILE run --day 2026-01-31 --notices FILE"""
import argparse
import sys

from settlement_worker.recall_refunds import run, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="recall_refunds")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    run_args = sub.add_parser("run", help="the refunds for the warnings")
    run_args.add_argument("--day", required=True)
    run_args.add_argument("--notices", required=True, help="the store of the warnings")
    sub.add_parser("send", help="the transfer of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d refunds made\n" % len(run.run(conn, args.day, args.notices)))
    else:
        out.write("%d refunds, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
