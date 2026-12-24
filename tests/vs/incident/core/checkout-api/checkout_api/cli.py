"""Small jobs a person on duty runs on a host."""
import argparse
import sys

from checkout_api import orders, config

#+ 2025-07-23 cli: look up an order and show the settings of an environment
def build_parser():
    parser = argparse.ArgumentParser(prog="checkout")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("order", help="the status of an order")
    one.add_argument("order_id")
    two = sub.add_parser("config", help="the settings of an environment")
    two.add_argument("environment", choices=("dev", "staging", "prod"))
    return parser
#-

#+ 2025-07-24 cli: run the command
def main(argv=None, conn=None, out=sys.stdout):
    args = build_parser().parse_args(argv)
    if args.command == "config":
        for key, value in sorted(config.load(environment=args.environment).items()):
            out.write("%s = %r\n" % (key, value))
        return 0
    status = orders.status_of(conn or orders.connect("orders.db"), args.order_id)
    out.write("%s\n" % (status or "unknown order"))
    return 0 if status else 1
#-
