"""Looking things up."""
from toolhire.rules import layout, money
from toolhire.store import search, tools


def find_customer(args, conn, cfg):
    rows = [(row["id"], row["name"], row["town"] or "-", "blocked" if row["blocked"] else "")
            for row in search.customers(conn, args.text)]
    print(layout.table(("no", "name", "town", ""), rows, right=(0,)) if rows else "no customer found")


def find_tool(args, conn, cfg):
    rows = [(row["code"], row["name"], row["group_name"], money.show(row["day_cents"]))
            for row in search.tools(conn, args.text)]
    print(layout.table(("code", "name", "group", "day"), rows, right=(3,)) if rows else "no tool found")


def find_history(args, conn, cfg):
    tools.get(conn, args.tool)
    rows = [(row["id"], row["customer_name"], row["out_date"], row["return_date"] or "still out",
             money.show(row["price_cents"])) for row in search.history(conn, args.tool)]
    print(layout.table(("rental", "customer", "out", "back", "price"), rows, right=(0, 4)) if rows else "never rented")


def register(sub):
    parser = sub.add_parser("find", help="look something up").add_subparsers(dest="action", required=True)
    for action, handler in (("customer", find_customer), ("tool", find_tool)):
        one = parser.add_parser(action)
        one.add_argument("text")
        one.set_defaults(run=handler)
    history = parser.add_parser("history")
    history.add_argument("tool")
    history.set_defaults(run=find_history)
