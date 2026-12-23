"""The to-do list."""
from toolhire.rules import dates, layout, recurring
from toolhire.store import chores


def chore_add(args, conn, cfg):
    print(chores.add(conn, args.text, dates.parse(args.date), args.every, args.who))


def chore_give(args, conn, cfg):
    chores.give(conn, args.chore, args.who)
    print("given %d" % args.chore)


def chore_done(args, conn, cfg):
    later = chores.done(conn, args.chore, dates.parse(args.date))
    print("next: %s" % later.isoformat() if later else "finished")


def chore_stop(args, conn, cfg):
    chores.stop(conn, args.chore, dates.parse(args.date))
    print("stopped %d" % args.chore)


def chore_list(args, conn, cfg):
    day = dates.parse(args.date)
    rows = [(row["id"], row["due"], row["every"], row["name"] or "-", row["text"])
            for row in chores.open_on(conn, day, args.within)]
    print(layout.table(("no", "due", "every", "who", "what"), rows, right=(0,)) if rows else "nothing to do")


def register(sub):
    parser = sub.add_parser("chore", help="the to-do list").add_subparsers(dest="action", required=True)
    add = parser.add_parser("add")
    add.add_argument("text")
    add.add_argument("--date", required=True)
    add.add_argument("--every", choices=recurring.EVERY, default="once")
    add.add_argument("--who", type=int)
    add.set_defaults(run=chore_add)
    give = parser.add_parser("give")
    give.add_argument("chore", type=int)
    give.add_argument("who", type=int)
    give.set_defaults(run=chore_give)
    for action, handler in (("done", chore_done), ("stop", chore_stop)):
        one = parser.add_parser(action)
        one.add_argument("chore", type=int)
        one.add_argument("--date", required=True)
        one.set_defaults(run=handler)
    listing = parser.add_parser("list")
    listing.add_argument("--date", required=True)
    listing.add_argument("--within", type=int, default=7)
    listing.set_defaults(run=chore_list)
