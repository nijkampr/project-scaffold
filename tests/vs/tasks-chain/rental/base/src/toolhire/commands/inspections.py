"""Safety inspections."""
from toolhire.rules import dates, inspection, layout
from toolhire.store import inspections


def inspection_add(args, conn, cfg):
    print(inspections.record(conn, args.tool, dates.parse(args.date), args.by, args.result, args.months, args.note))


def inspection_history(args, conn, cfg):
    rows = [(row["date"], row["inspector"], row["result"], row["valid_until"] or "-", row["note"])
            for row in inspections.history(conn, args.tool)]
    print(layout.table(("date", "by", "result", "until", "note"), rows))


def inspection_due(args, conn, cfg):
    today = dates.parse(args.date)
    rows = [(tool["code"], tool["name"], state, until.isoformat() if until else "-")
            for tool, state, until in inspections.overview(conn, today, args.within) if state != "ok"]
    if not rows:
        print("every tool has a certificate that holds")
        return
    print(layout.table(("code", "tool", "standing", "until"), rows))


def register(sub):
    parser = sub.add_parser("inspection", help="safety inspections").add_subparsers(dest="action", required=True)
    add = parser.add_parser("add")
    add.add_argument("tool")
    add.add_argument("--date", required=True)
    add.add_argument("--by", required=True)
    add.add_argument("--result", choices=inspection.RESULTS, default="passed")
    add.add_argument("--months", type=int, default=12)
    add.add_argument("--note", default="")
    add.set_defaults(run=inspection_add)
    history = parser.add_parser("history")
    history.add_argument("tool")
    history.set_defaults(run=inspection_history)
    due = parser.add_parser("due")
    due.add_argument("--date", required=True)
    due.add_argument("--within", type=int, default=30)
    due.set_defaults(run=inspection_due)
