"""The commands and their options."""
import argparse

from ..errors import ShopError
from . import catalog, exchange, maintenance, money, orders, reports


class Parser(argparse.ArgumentParser):
    """A parser that reports a mistake the way the shop reports all of them."""

    def error(self, message):
        raise ShopError("%s (see %s --help)" % (message, self.prog))


def _command(group, name, handler, help_text, *arguments):
    command = group.add_parser(name, help=help_text, description=help_text)
    for flags, options in arguments:
        command.add_argument(*flags, **options)
    command.set_defaults(handler=handler)
    return command


def _arg(*flags, **options):
    return flags, options


def _group(commands, name, help_text):
    group = commands.add_parser(name, help=help_text, description=help_text)
    inner = group.add_subparsers(dest="subcommand", metavar="ACTION")
    inner.required = True
    return inner


_ORDER = _arg("order", type=int, metavar="ORDER")
_CUSTOMER = _arg("customer", type=int, metavar="CUSTOMER")
_DATE = _arg("--date", required=True, metavar="D", help="YYYY-MM-DD")
_AS_OF = _arg("--date", metavar="D", help="YYYY-MM-DD")
_PERIOD = (
    _arg("--from", dest="start", required=True, metavar="D", help="first day"),
    _arg("--to", dest="end", required=True, metavar="D", help="last day"),
)


def _catalog_commands(commands):
    product = _group(commands, "product", "products and prices")
    _command(product, "add", catalog.product_add, "add a product",
             _arg("sku", metavar="SKU"), _arg("name", metavar="NAME"),
             _arg("price", metavar="PRICE"), _arg("--category", metavar="NAME"),
             _arg("--reorder-level", type=int, metavar="N"))
    _command(product, "price", catalog.product_price, "change a price",
             _arg("sku", metavar="SKU"), _arg("price", metavar="PRICE"))
    customer = _group(commands, "customer", "customers")
    _command(customer, "add", catalog.customer_add, "add a customer and print the id",
             _arg("name", metavar="NAME"), _arg("--limit", metavar="AMT", help="credit limit"))
    _command(customer, "points", catalog.customer_points, "print the loyalty points", _CUSTOMER)


def _order_commands(commands):
    order = _group(commands, "order", "orders")
    _command(order, "new", orders.new, "make a draft order and print its id", _CUSTOMER, _DATE)
    _command(order, "add", orders.add, "add a line",
             _ORDER, _arg("sku", metavar="SKU"), _arg("qty", type=int, metavar="QTY"))
    _command(order, "discount", orders.discount, "set the discount of a line",
             _ORDER, _arg("line", type=int, metavar="LINE"), _arg("percent", metavar="PERCENT"))
    _command(order, "confirm", orders.confirm, "confirm a draft", _ORDER, _DATE)
    _command(order, "cancel", orders.cancel, "cancel an order", _ORDER)
    _command(order, "copy", orders.copy, "copy an order into a new draft", _ORDER, _DATE)
    _command(order, "show", orders.show, "print an order", _ORDER)
    doc = _group(commands, "doc", "documents")
    _command(doc, "invoice", orders.invoice, "print the invoice", _ORDER)
    _command(doc, "confirmation", orders.confirmation, "print the confirmation mail", _ORDER)
    _command(doc, "reminder", orders.reminder, "print the reminder mail", _ORDER)
    _command(doc, "creditnote", orders.creditnote, "print a credit note",
             _arg("return_id", type=int, metavar="RETURN"))
    _command(doc, "statement", orders.statement, "print a statement", _CUSTOMER)
    _command(doc, "packing", orders.packing, "print the packing slip", _ORDER)


def _money_commands(commands):
    _command(commands, "pay", money.pay, "book a payment",
             _ORDER, _arg("amount", metavar="AMOUNT"), _DATE)
    _command(commands, "return", money.take_back, "take goods back and print the return id",
             _ORDER, _arg("line", type=int, metavar="LINE"),
             _arg("qty", type=int, metavar="QTY"), _DATE)


def _report_commands(commands):
    report = _group(commands, "report", "reports")
    _command(report, "sales", reports.sales_report, "sales per product", *_PERIOD)
    _command(report, "vat", reports.vat_report, "VAT per rate", *_PERIOD)
    _command(report, "top-customers", reports.top, "customers by gross",
             _arg("--limit", type=int, metavar="N"))
    _command(report, "overdue", reports.overdue_report, "invoices with an open amount", _AS_OF)
    _command(report, "daily", reports.daily_report, "sales per day")
    _command(report, "aging", reports.aging_report, "open amounts by age", _AS_OF)


def _exchange_commands(commands):
    export = _group(commands, "export", "write records to files")
    _command(export, "json", exchange.export_json, "every record as JSON",
             _arg("path", metavar="F"))
    _command(export, "csv", exchange.export_csv, "orders and lines as CSV",
             _arg("path", metavar="DIR"))
    _command(export, "ledger", exchange.export_ledger, "the journal as CSV",
             _arg("path", metavar="F"))
    imports = _group(commands, "import", "read records from a file")
    _command(imports, "json", exchange.import_json, "load a JSON export",
             _arg("path", metavar="F"))


def _maintenance_commands(commands):
    _command(commands, "init", maintenance.init, "create or upgrade the database")
    group = _group(commands, "maintenance", "upkeep")
    _command(group, "rebuild", maintenance.rebuild_summary, "recompute the daily summary")
    audit = _group(commands, "audit", "the audit trail")
    _command(audit, "show", maintenance.audit_show, "print the entries of an order", _ORDER)


def build():
    """The parser of the whole command line."""
    parser = Parser(prog="shop", description="Orders and bookkeeping of a small wholesaler.")
    parser.add_argument("--db", required=True, metavar="F", help="the database file")
    parser.add_argument("--config", required=True, metavar="F", help="the INI file")
    commands = parser.add_subparsers(dest="command", metavar="COMMAND")
    commands.required = True
    _catalog_commands(commands)
    _order_commands(commands)
    _money_commands(commands)
    _report_commands(commands)
    _exchange_commands(commands)
    _maintenance_commands(commands)
    return parser
