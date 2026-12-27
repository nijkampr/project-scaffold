"""python3 -m settlement_worker.label_batches --store FILE send --day 2026-01-31"""
import argparse
import sys

from settlement_worker.label_batches import acks, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="label_batches")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("send", help="the send of the evening of a day").add_argument("--day", required=True)
    one = sub.add_parser("status", help="what the gateway says about a message")
    for name in ("--msg", "--status", "--at"):
        one.add_argument(name, required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "send":
        out.write("%d messages\n" % len(send.run(conn, args.day)))
    else:
        acks.take(conn, {"msg": args.msg, "status": args.status, "at": args.at})
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
