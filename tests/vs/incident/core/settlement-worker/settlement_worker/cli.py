"""Small jobs a person on duty runs on a queue host."""
import argparse
import sys

from settlement_worker import db

#+ 2025-07-24 cli: show one job and count the dead letter table
def build_parser():
    parser = argparse.ArgumentParser(prog="worker")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("job", help="one job").add_argument("job")
    sub.add_parser("dead-letters", help="set aside events per code")
    return parser
#-

#+ 2025-07-25 cli: run the command
def main(argv=None, conn=None, out=sys.stdout):
    args = build_parser().parse_args(argv)
    conn = conn or db.connect("worker.db")
    if args.command == "job":
        row = db.job_row(conn, args.job)
        out.write("%s\n" % (row["status"] if row else "unknown job"))
        return 0 if row else 1
    for row in conn.execute("SELECT code, COUNT(*) FROM dead_letter GROUP BY code ORDER BY code"):
        out.write("%s %d\n" % (row[0], row[1]))
    return 0
#-
