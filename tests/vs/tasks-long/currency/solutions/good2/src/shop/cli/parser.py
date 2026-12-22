"""The commands and their options."""
import argparse
import functools

from ..errors import ShopError
from . import (catalog, customers, exchange, maintenance, money, orders, purchasing, reports,
               returns, stock, warehouse)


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
_SKU = _arg("sku", metavar="SKU")
_INVOICE = _arg("invoice", type=int, metavar="INVOICE")
_SUPPLIER = _arg("supplier", type=int, metavar="SUPPLIER")
_COUNT = _arg("count", type=int, metavar="COUNT")
_LINE = _arg("line", type=int, metavar="LINE")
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
             _arg("sku", metavar="SKU"), _arg("price", metavar="PRICE"), _AS_OF)
    _product_commands(commands, product)
    customer = _group(commands, "customer", "customers")
    _command(customer, "add", catalog.customer_add, "add a customer and print the id",
             _arg("name", metavar="NAME"), _arg("--limit", metavar="AMT", help="credit limit"))
    _command(customer, "points", catalog.customer_points, "print the loyalty points", _CUSTOMER)
    _customer_commands(customer, commands)


def _product_commands(commands, product):
    _command(product, "list", catalog.product_list, "list the products",
             _arg("--retired", action="store_true", help="retired ones too"))
    _command(product, "show", catalog.product_show, "print one product", _SKU)
    _command(product, "history", catalog.product_history, "print the price changes", _SKU)
    _command(product, "price-list", catalog.price_list, "print the prices of a day", _DATE)
    _command(product, "rename", catalog.product_rename, "change the name", _SKU,
             _arg("name", metavar="NAME"))
    _command(product, "category", catalog.product_category, "put into a category", _SKU,
             _arg("name", metavar="NAME"))
    _command(product, "supplier", catalog.product_supplier, "choose the usual supplier",
             _SKU, _SUPPLIER)
    _command(product, "retire", catalog.product_retire, "stop selling a product", _SKU)
    _command(product, "restore", catalog.product_restore, "sell a retired product again", _SKU)
    _command(product, "import", catalog.product_import,
             "add and reprice products from a CSV file", _arg("path", metavar="F"), _AS_OF)
    _command(commands, "find", catalog.find, "look a word up in the names",
             _arg("text", metavar="TEXT"))
    category = _group(commands, "category", "product categories")
    _command(category, "list", catalog.category_list, "list the categories")
    _command(category, "rename", catalog.category_rename, "rename a category",
             _arg("old", metavar="OLD"), _arg("new", metavar="NEW"))
    _command(category, "raise", catalog.category_raise, "raise the prices of a category",
             _arg("name", metavar="NAME"), _arg("percent", metavar="PERCENT"), _AS_OF)


def _purchasing_commands(commands):
    supplier = _group(commands, "supplier", "suppliers")
    _command(supplier, "add", purchasing.supplier_add, "add a supplier and print the id",
             _arg("name", metavar="NAME"),
             _arg("--invoices-in", default="EUR", metavar="CODE"),
             _arg("--email", metavar="ADDRESS"))
    _command(supplier, "list", purchasing.supplier_list, "list the suppliers")
    _command(supplier, "edit", purchasing.supplier_edit, "change the mail address",
             _SUPPLIER, _arg("--email", required=True, metavar="ADDRESS"))
    _command(supplier, "show", purchasing.supplier_show, "print one supplier", _SUPPLIER)
    purchase = _group(commands, "purchase", "supplier invoices")
    _command(purchase, "receipts", purchasing.receipt_list, "list the receipts")
    _command(purchase, "add", purchasing.add, "enter a supplier invoice and print the id",
             _SUPPLIER, _arg("number", metavar="NUMBER"), _DATE,
             _arg("--line", action="append", required=True, metavar="SKU:QTY:PRICE"),
             _arg("--invoiced-in", metavar="CODE"))
    _command(purchase, "show", purchasing.show, "print a supplier invoice", _INVOICE)
    _command(purchase, "list", purchasing.list_all, "list the supplier invoices",
             _arg("--outstanding", action="store_true", help="goods not arrived"))
    _command(purchase, "receive", purchasing.receive, "book the goods into stock",
             _INVOICE, _DATE)


def _stock_commands(commands):
    group = _group(commands, "stock", "stock")
    _command(group, "show", stock.show, "print the stock",
             _arg("sku", nargs="?", metavar="SKU"))
    _command(group, "movements", stock.movements, "print the movements of a product", _SKU)
    _command(group, "backorders", stock.backorders, "products sold beyond stock")
    _command(group, "reorder", stock.proposals, "what to order and from whom")
    _command(group, "count-start", stock.count_start, "start a count and print its id", _DATE)
    _command(group, "count-set", stock.count_set, "enter a counted quantity",
             _COUNT, _SKU, _arg("qty", type=int, metavar="QTY"))
    _command(group, "count-show", stock.count_show, "print a count", _COUNT)
    _command(group, "count-list", stock.count_list, "list the counts")
    _command(group, "count-close", stock.count_close, "book the differences", _COUNT)


def _customer_commands(customer, commands):
    _command(customer, "list", customers.list_all, "list the customers",
             _arg("--blocked", action="store_true", help="only the blocked ones"))
    _command(customer, "show", customers.show, "print one customer", _CUSTOMER)
    _command(customer, "edit", customers.edit, "change a customer record", _CUSTOMER,
             _arg("--name", metavar="NAME"), _arg("--contact", metavar="NAME"),
             _arg("--email", metavar="ADDRESS"), _arg("--phone", metavar="NUMBER"),
             _arg("--limit", metavar="AMT", help="credit limit, 0 for none"))
    _command(customer, "block", customers.block, "stop a customer from ordering", _CUSTOMER,
             _arg("--reason", required=True, metavar="TEXT"))
    _command(customer, "unblock", customers.unblock, "let a customer order again", _CUSTOMER)
    address = _group(commands, "address", "delivery addresses")
    _command(address, "add", customers.address_add, "add an address and print its id",
             _CUSTOMER, _arg("street", metavar="STREET"), _arg("city", metavar="CITY"),
             _arg("--country", default="NL", metavar="CC", help="two capital letters"))
    _command(address, "list", customers.address_list, "list the addresses", _CUSTOMER)
    _command(address, "remove", customers.address_remove, "delete an unused address",
             _arg("address", type=int, metavar="ADDRESS"))
    _command(customer, "import", customers.import_csv, "add customers from a CSV file",
             _arg("path", metavar="F"))


def _order_edit_commands(order):
    _command(order, "list", orders.list_orders, "list orders",
             _arg("--customer", type=int, metavar="CUSTOMER"),
             _arg("--status", metavar="S", help="draft, confirmed or cancelled"))
    _command(order, "history", orders.history, "print the status changes", _ORDER)
    _command(order, "reference", orders.reference, "set the customer's order number",
             _ORDER, _arg("text", metavar="TEXT"))
    _command(order, "set-qty", orders.set_qty, "change the quantity of a line",
             _ORDER, _LINE, _arg("qty", type=int, metavar="QTY"))
    _command(order, "remove-line", orders.remove_line, "take a line off a draft", _ORDER, _LINE)
    _command(order, "set-address", orders.set_address, "choose the delivery address",
             _ORDER, _arg("address", type=int, metavar="ADDRESS"))
    _command(order, "note", orders.note, "add a note and print its id",
             _ORDER, _arg("text", metavar="TEXT"), _DATE)
    _command(order, "notes", orders.note_list, "print the notes", _ORDER)


def _order_commands(commands):
    order = _group(commands, "order", "orders")
    _order_edit_commands(order)
    _command(order, "new", orders.new, "make a draft order and print its id", _CUSTOMER, _DATE,
             _arg("--currency", metavar="CODE", help="EUR when not given"))
    _command(order, "set-currency", orders.set_currency, "change the currency of a draft",
             _ORDER, _arg("code", metavar="CODE"))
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
    _command(doc, "delivery", warehouse.delivery_note, "print the delivery note", _ORDER)
    _command(doc, "labels", warehouse.address_labels, "print the address labels", _ORDER,
             _arg("--boxes", type=int, default=1, metavar="N"))
    _command(doc, "pick-list", warehouse.pick_list, "print what to pick for a day", _DATE)
    _command(doc, "purchase-order", purchasing.purchase_order,
             "print what to order from a supplier", _SUPPLIER)
    _command(doc, "count-sheet", stock.count_sheet, "print the sheet of a count", _COUNT)


def _money_commands(commands):
    _command(commands, "pay", money.pay, "book a payment",
             _ORDER, _arg("amount", metavar="AMOUNT"), _DATE,
             _arg("--reference", metavar="TEXT", help="bank statement reference"))
    _command(commands, "return", money.take_back, "take goods back and print the return id",
             _ORDER, _arg("line", type=int, metavar="LINE"),
             _arg("qty", type=int, metavar="QTY"), _DATE,
             _arg("--reason", metavar="R", help="damaged, wrong-item, unwanted or other"),
             _arg("--no-restock", action="store_true", help="do not put back into stock"))
    group = _group(commands, "returns", "returns so far")
    _command(group, "list", returns.list_all, "list what came back",
             _arg("--order", type=int, metavar="ORDER"))


def _report_commands(commands):
    report = _group(commands, "report", "reports")
    _command(report, "sales", reports.sales_report, "sales per product", *_PERIOD)
    _command(report, "vat", reports.vat_report, "VAT per rate", *_PERIOD)
    _command(report, "top-customers", reports.top, "customers by gross",
             _arg("--limit", type=int, metavar="N"))
    _command(report, "overdue", reports.overdue_report, "invoices with an open amount", _AS_OF)
    _command(report, "daily", reports.daily_report, "sales per day")
    _command(report, "aging", reports.aging_report, "open amounts by age", _AS_OF)
    _product_report_commands(report)


def _product_report_commands(report):
    _command(report, "stock-value", reports.stock_value_report, "stock at selling price")
    _command(report, "units", reports.units_report, "units sold and returned", *_PERIOD)
    _command(report, "movements", reports.movements_report, "units in and out", *_PERIOD)
    _command(report, "returns", reports.returns_report, "returned units by reason", *_PERIOD)
    _command(report, "price-changes", reports.price_changes_report, "price changes", *_PERIOD)
    _command(report, "categories", reports.categories_report, "products per category")
    _command(report, "purchases", reports.purchases_report, "purchases per supplier", *_PERIOD)
    _command(report, "unsold", reports.unsold_report, "products without sales", *_PERIOD)
    _command(report, "backorders", reports.backorders_report, "products sold beyond stock")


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
    _command(group, "verify", maintenance.verify_books, "check that the records agree")
    _command(group, "purge", maintenance.purge_drafts, "cancel old drafts",
             _arg("--before", required=True, metavar="D", help="YYYY-MM-DD"))
    _command(group, "stats", maintenance.record_counts, "count the records")
    audit = _group(commands, "audit", "the audit trail")
    _command(audit, "show", maintenance.audit_show, "print the entries of an order", _ORDER)


@functools.lru_cache(maxsize=None)
def build():
    """The parser of the whole command line.

    Building it takes longer than most commands, and parsing does not change
    it, so it is made once.
    """
    parser = Parser(prog="shop", description="Orders and bookkeeping of a small wholesaler.")
    parser.add_argument("--db", required=True, metavar="F", help="the database file")
    parser.add_argument("--config", required=True, metavar="F", help="the INI file")
    commands = parser.add_subparsers(dest="command", metavar="COMMAND")
    commands.required = True
    _catalog_commands(commands)
    _purchasing_commands(commands)
    _stock_commands(commands)
    _order_commands(commands)
    _money_commands(commands)
    _report_commands(commands)
    _exchange_commands(commands)
    _maintenance_commands(commands)
    return parser
