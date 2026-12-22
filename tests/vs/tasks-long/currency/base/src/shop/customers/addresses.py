"""Delivery addresses. The first address of a customer is the default one."""
from ..db.connect import insert
from ..errors import found, require
from . import customers


def add(conn, customer_id, street, city, country="NL"):
    """Add an address to a customer and return its id."""
    customers.get(conn, customer_id)
    require((street or "").strip() != "", "an address needs a street")
    require((city or "").strip() != "", "an address needs a city")
    require(len(country) == 2 and country.isalpha() and country.isupper(),
            "a country is two capital letters: %r" % country)
    return insert(conn, "addresses", {
        "customer_id": customer_id,
        "street": street.strip(),
        "city": city.strip(),
        "country": country,
    })


def get(conn, address_id):
    row = conn.execute(
        "SELECT id, customer_id, street, city, country FROM addresses WHERE id = ?",
        (address_id,)).fetchone()
    return found(row, "address", address_id)


def for_customer(conn, customer_id):
    return conn.execute(
        """SELECT id, customer_id, street, city, country FROM addresses
           WHERE customer_id = ? ORDER BY id""", (customer_id,)).fetchall()


def default_id(conn, customer_id):
    """The id of the first address of the customer, or None."""
    rows = for_customer(conn, customer_id)
    return rows[0]["id"] if rows else None


def lines(row):
    """The address as the lines of a letter head."""
    return [row["street"], "%s, %s" % (row["city"], row["country"])]


def remove(conn, address_id):
    """Delete an address that no order is delivered to."""
    get(conn, address_id)
    used = conn.execute(
        "SELECT 1 FROM orders WHERE address_id = ? LIMIT 1", (address_id,)).fetchone()
    require(used is None, "address %d is used by an order" % address_id)
    conn.execute("DELETE FROM addresses WHERE id = ?", (address_id,))
