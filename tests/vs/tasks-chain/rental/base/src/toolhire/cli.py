"""The command line: toolhire --db FILE [--config FILE] COMMAND ..."""
import argparse
import sys

from toolhire import config
from toolhire.commands import customers, office, rentals, reports, setup
from toolhire.errors import ConfigError, HireError
from toolhire.store import db


def build_parser():
    parser = argparse.ArgumentParser(prog="toolhire", description="Tool and equipment rental.")
    parser.add_argument("--db", default="toolhire.db")
    parser.add_argument("--config")
    sub = parser.add_subparsers(dest="command", required=True)
    for module in (setup, customers, rentals, reports) + office.MODULES:
        module.register(sub)
    return parser


def main(argv=None):
    """Returns the exit code: 0 done, 1 refused, 2 wrong usage or a bad setting."""
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as stop:
        return stop.code
    try:
        cfg = config.load(args.config)
        conn = db.connect(args.db, create=getattr(args, "create", False))
        try:
            args.run(args, conn, cfg)
            conn.commit()
        finally:
            conn.close()
    except ConfigError as error:
        print("error: %s" % error, file=sys.stderr)
        return 2
    except (HireError, OSError, ValueError) as error:
        print("error: %s" % error, file=sys.stderr)
        return 1
    return 0
