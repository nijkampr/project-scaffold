"""python3 -m settlement_worker.deal_claims --store FILE take|run|send"""
import argparse
import sys

from settlement_worker.deal_claims import intake, run, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deal_claims")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("take", help="a line a hall packed")
    for name in ("--msg", "--order", "--sku", "--deal", "--shop", "--hall", "--day"):
        one.add_argument(name, required=True)
    one.add_argument("--units", type=int, required=True)
    for name, text in (("run", "the claims of the lines of before a day"), ("send", "the claims to the suppliers")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        intake.take(conn, vars(args))
    elif args.command == "run":
        out.write("%d claims\n" % len(run.run(conn, args.day, store.next_id)))
    else:
        out.write("%d claims, %d cents\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
