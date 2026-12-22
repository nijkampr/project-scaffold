"""Keeps the table daily_sales up to date.

A confirmed order is added to the day it was confirmed. Cancelling takes it
out of that day again. A return takes its value off the day of the return.
A day on which nothing is left has no row.
"""
from ..orders import totals


def _apply(conn, day, orders, net, vat):
    row = conn.execute(
        "SELECT orders, net_cents, vat_cents FROM daily_sales WHERE day = ?", (day,)).fetchone()
    if row is not None:
        orders += row["orders"]
        net += row["net_cents"]
        vat += row["vat_cents"]
    conn.execute("DELETE FROM daily_sales WHERE day = ?", (day,))
    if orders or net or vat:
        conn.execute(
            """INSERT INTO daily_sales (day, orders, net_cents, vat_cents, gross_cents)
               VALUES (?, ?, ?, ?, ?)""", (day, orders, net, vat, net + vat))


def _confirm_date(conn, order_id):
    return conn.execute(
        "SELECT confirm_date FROM orders WHERE id = ?", (order_id,)).fetchone()["confirm_date"]


def on_confirm(conn, order_id):
    sums = totals.order_totals(conn, order_id)
    _apply(conn, _confirm_date(conn, order_id), 1, sums["net_cents"], sums["vat_cents"])


def on_cancel(conn, order_id):
    sums = totals.order_totals(conn, order_id)
    _apply(conn, _confirm_date(conn, order_id), -1, -sums["net_cents"], -sums["vat_cents"])


def on_return(conn, return_id):
    day = conn.execute("SELECT date FROM returns WHERE id = ?", (return_id,)).fetchone()["date"]
    lines = conn.execute(
        "SELECT net_cents, vat_cents FROM return_lines WHERE return_id = ? ORDER BY id",
        (return_id,)).fetchall()
    _apply(conn, day, 0, -sum(line["net_cents"] for line in lines),
           -sum(line["vat_cents"] for line in lines))
