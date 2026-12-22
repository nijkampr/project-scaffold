"""Making a draft order and reading orders."""
from .. import audit, dates, fx
from ..customers import addresses, customers
from ..db.connect import insert, transaction
from ..errors import found, require
from ..money import SHOP_CURRENCY

_COLUMNS = ("id, customer_id, address_id, status, date, confirm_date, due_date, copied_from, "
            "reference, currency, fx_ppm")


def get(conn, order_id):
    """The order row; NotFound when there is none."""
    row = conn.execute(
        "SELECT %s FROM orders WHERE id = ?" % _COLUMNS, (order_id,)).fetchone()
    return found(row, "order", order_id)


def get_draft(conn, order_id):
    """The order, which must still be a draft."""
    order = get(conn, order_id)
    require(order["status"] == "draft",
            "order %d is %s, only a draft can be changed" % (order_id, order["status"]))
    return order


def confirmed(conn, order_id):
    """The order, which must be confirmed."""
    order = get(conn, order_id)
    require(order["status"] == "confirmed",
            "order %d is %s, not confirmed" % (order_id, order["status"]))
    return order


def create_order(conn, cfg, customer_id, date, currency=None):
    """Make an empty draft order and return its id.

    The order gets the default address of the customer. `cfg` is the loaded
    configuration.
    """
    dates.check(date)
    customers.require_not_blocked(conn, customer_id)
    address_id = addresses.default_id(conn, customer_id)
    require(currency is None or currency in cfg.currencies, "orders in %s are not offered" % currency)
    code = currency or SHOP_CURRENCY
    ppm = fx.offered_rate(cfg, code)
    with transaction(conn):
        order_id = insert(conn, "orders", {
            "customer_id": customer_id,
            "address_id": address_id,
            "status": "draft",
            "date": date,
            "currency": code,
            "fx_ppm": ppm,
        })
        audit.write(conn, order_id, "create", customer_id=customer_id, date=date,
                    status="draft", address_id=address_id, currency=code, fx_ppm=ppm)
    return order_id


def set_address(conn, order_id, address_id):
    """Choose another delivery address for a draft."""
    order = get_draft(conn, order_id)
    address = addresses.get(conn, address_id)
    require(address["customer_id"] == order["customer_id"],
            "address %d belongs to another customer" % address_id)
    with transaction(conn):
        conn.execute("UPDATE orders SET address_id = ? WHERE id = ?", (address_id, order_id))
        audit.write(conn, order_id, "set-address", address_id=address_id)


def for_customer(conn, customer_id, status=None):
    """The orders of one customer, oldest first."""
    sql = "SELECT %s FROM orders WHERE customer_id = ?" % _COLUMNS
    args = [customer_id]
    if status is not None:
        sql += " AND status = ?"
        args.append(status)
    return conn.execute(sql + " ORDER BY id", args).fetchall()
