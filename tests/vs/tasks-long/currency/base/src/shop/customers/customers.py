"""Customer records."""
from ..db.connect import insert
from ..errors import found, require

_COLUMNS = "id, name, limit_cents, contact, email, phone, blocked_reason"


def add(conn, name, limit_cents=None):
    """Add a customer and return the id. A limit of None or 0 is no limit."""
    require((name or "").strip() != "", "a customer needs a name")
    require(limit_cents is None or limit_cents >= 0, "a credit limit cannot be negative")
    return insert(conn, "customers", {"name": name.strip(), "limit_cents": limit_cents})


def get(conn, customer_id):
    row = conn.execute(
        "SELECT %s FROM customers WHERE id = ?" % _COLUMNS, (customer_id,)).fetchone()
    return found(row, "customer", customer_id)


def all_customers(conn):
    return conn.execute("SELECT %s FROM customers ORDER BY id" % _COLUMNS).fetchall()


def rename(conn, customer_id, name):
    require((name or "").strip() != "", "a customer needs a name")
    get(conn, customer_id)
    conn.execute("UPDATE customers SET name = ? WHERE id = ?", (name.strip(), customer_id))


def set_limit(conn, customer_id, limit_cents):
    require(limit_cents is None or limit_cents >= 0, "a credit limit cannot be negative")
    get(conn, customer_id)
    conn.execute("UPDATE customers SET limit_cents = ? WHERE id = ?", (limit_cents, customer_id))


def all_blocked(conn):
    """The customers that are blocked, by number."""
    return conn.execute(
        "SELECT %s FROM customers WHERE blocked_reason IS NOT NULL ORDER BY id"
        % _COLUMNS).fetchall()


def require_not_blocked(conn, customer_id):
    """Refuse when the customer is blocked."""
    row = get(conn, customer_id)
    require(row["blocked_reason"] is None,
            "customer %d is blocked: %s" % (customer_id, row["blocked_reason"]))


def block(conn, customer_id, reason):
    """Stop a customer from ordering. Orders already confirmed are not touched."""
    require((reason or "").strip() != "", "blocking a customer needs a reason")
    get(conn, customer_id)
    conn.execute(
        "UPDATE customers SET blocked_reason = ? WHERE id = ?", (reason.strip(), customer_id))


def unblock(conn, customer_id):
    row = get(conn, customer_id)
    require(row["blocked_reason"] is not None, "customer %d is not blocked" % customer_id)
    conn.execute("UPDATE customers SET blocked_reason = NULL WHERE id = ?", (customer_id,))
