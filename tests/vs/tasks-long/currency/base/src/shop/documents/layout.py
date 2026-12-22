"""Parts that the documents share: numbers, letter head and columns."""
from ..customers import addresses, customers


def invoice_number(order_id):
    return "INV-%06d" % order_id


def credit_note_number(return_id):
    return "CN-%06d" % return_id


def letter_head(cfg, title):
    """The shop at the top of a document and the title under it."""
    text = [cfg.shop_name]
    if cfg.shop_address:
        text.append(cfg.shop_address)
    text.append("")
    text.append(title)
    return text


def recipient(conn, customer_id, address_id=None):
    """The name of the customer and, when known, the address."""
    customer = customers.get(conn, customer_id)
    text = [customer["name"]]
    if address_id is None:
        address_id = addresses.default_id(conn, customer_id)
    if address_id is not None:
        text.extend(addresses.lines(addresses.get(conn, address_id)))
    return text


def columns(rows, right=()):
    """Line rows of text up in columns. `right` names columns to align right."""
    if not rows:
        return []
    widths = [max(len(row[index]) for row in rows) for index in range(len(rows[0]))]
    text = []
    for row in rows:
        cells = [
            cell.rjust(widths[index]) if index in right else cell.ljust(widths[index])
            for index, cell in enumerate(row)
        ]
        text.append("  ".join(cells).rstrip())
    return text


def label(name, value):
    """A line of the totals block."""
    return "%-22s %s" % (name + ":", value)


def rule(width=40):
    """A line that separates two parts on one sheet."""
    return "-" * width


def signature(*titles):
    """Lines to write on, one per title."""
    return ["%-14s ______________________" % (title + ":") for title in titles]


def footer(cfg):
    """The closing text of the warehouse papers, nothing when none is set."""
    if not cfg.document_footer:
        return []
    return ["", cfg.document_footer]
