"""Line discounts."""
from .. import audit
from ..db.connect import transaction
from ..errors import NotFound, require
from . import create


def set_discount(conn, order_id, line_no, discount_bp):
    """Set the discount of one line of a draft, in basis points."""
    create.get_draft(conn, order_id)
    require(0 <= discount_bp <= 10000, "a discount is from 0% to 100%")
    with transaction(conn):
        cursor = conn.execute(
            "UPDATE order_lines SET discount_bp = ? WHERE order_id = ? AND line_no = ?",
            (discount_bp, order_id, line_no))
        if cursor.rowcount == 0:
            raise NotFound("no line %s on order %s" % (line_no, order_id))
        audit.write(conn, order_id, "discount", line=line_no, discount_bp=discount_bp)
    return discount_bp
