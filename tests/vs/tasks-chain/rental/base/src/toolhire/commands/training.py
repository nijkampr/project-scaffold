"""Training of the staff."""
from toolhire.rules import dates, layout
from toolhire.store import training


def training_add(args, conn, cfg):
    until = dates.parse(args.until) if args.until else None
    print(training.record(conn, args.staff, args.group, dates.parse(args.date), until))


def training_who(args, conn, cfg):
    people = training.who_can(conn, args.group, dates.parse(args.date))
    print(", ".join(row["name"] for row in people) if people else "nobody is trained for %s" % args.group)


def training_due(args, conn, cfg):
    rows = [(row["name"], row["group_name"], row["until"])
            for row in training.running_out(conn, dates.parse(args.date), args.within)]
    print(layout.table(("name", "group", "until"), rows) if rows else "nothing runs out")


def register(sub):
    parser = sub.add_parser("training", help="who is trained for what").add_subparsers(dest="action", required=True)
    add = parser.add_parser("add")
    add.add_argument("staff", type=int)
    add.add_argument("group")
    add.add_argument("--date", required=True)
    add.add_argument("--until")
    add.set_defaults(run=training_add)
    who = parser.add_parser("who")
    who.add_argument("group")
    who.add_argument("--date", required=True)
    who.set_defaults(run=training_who)
    due = parser.add_parser("due")
    due.add_argument("--date", required=True)
    due.add_argument("--within", type=int, default=60)
    due.set_defaults(run=training_due)
