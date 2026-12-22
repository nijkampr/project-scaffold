"""Run one command and turn what goes wrong into an exit code."""
import sqlite3
import sys

from .. import config
from ..db import connect as database
from ..errors import ShopError
from . import parser


def _open(args):
    if args.command == "init":
        return database.init(args.db)
    return database.connect(args.db)


def _run(argv):
    args = parser.build().parse_args(argv)
    cfg = config.load(args.config)
    conn = _open(args)
    try:
        output = args.handler(conn, cfg, args)
    finally:
        conn.close()
    if output is not None:
        print(output)


def main(argv=None):
    """Run the command in `argv` and return the exit code: 0 or 2."""
    try:
        _run(sys.argv[1:] if argv is None else argv)
    except SystemExit as stop:  # argparse, after printing the help
        return stop.code or 0
    except (ShopError, OSError, OverflowError, sqlite3.Error) as error:
        print("shop: %s" % " ".join(str(error).split()), file=sys.stderr)
        return 2
    return 0
