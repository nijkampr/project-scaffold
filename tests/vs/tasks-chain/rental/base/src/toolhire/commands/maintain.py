"""Looking after the database file."""
from toolhire.store import backup, health


def data_check(args, conn, cfg):
    found = health.problems(conn)
    print("\n".join(found) if found else "nothing wrong found")


def data_backup(args, conn, cfg):
    backup.copy(conn, args.file)
    print("copied to %s" % args.file)


def data_verify(args, conn, cfg):
    print("%s: sound, %d rentals" % (args.file, backup.verify(args.file)))


def register(sub):
    parser = sub.add_parser("data", help="look after the database").add_subparsers(dest="action", required=True)
    parser.add_parser("check").set_defaults(run=data_check)
    for action, handler in (("backup", data_backup), ("verify", data_verify)):
        one = parser.add_parser(action)
        one.add_argument("file")
        one.set_defaults(run=handler)
