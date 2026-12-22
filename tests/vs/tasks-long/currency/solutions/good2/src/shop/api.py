"""The public functions, listed with their signatures in docs/api.md.

Each one hands over to the module of its area. Amounts are integer cents,
dates are YYYY-MM-DD text and `cfg` is what load_config returns.
"""
from . import audit, config, search
from .catalog import importing as product_import
from .catalog import prices, products
from .customers import addresses, contacts, customers, loyalty
from .customers import importing as customer_import
from .db import connect as database
from .exchange import csv_export, json_export, json_import, ledger
from .maintenance import purge, rebuild, verify
from .orders import (copy, create, currency as order_currency, discounts, edit, lines, listing,
                     notes, status, totals, view)
from .payments import allocation, overdue, payments
from .purchasing import invoices, receipts, suppliers
from .inventory import counts, reorder
from .reports import (aging, daily, product_data, purchases, quantities, sales, stock_value,
                      top_customers, vat)
from .returns import returns


def init(path):
    return database.init(path)


def connect(path):
    return database.connect(path)


def load_config(path):
    return config.load(path)


def add_product(conn, sku, name, price_cents, category=None):
    return products.add(conn, sku, name, price_cents, category)


def set_price(conn, sku, price_cents, date=None):
    prices.change(conn, sku, price_cents, date)


def price_on(conn, sku, date):
    return prices.price_on(conn, sku, date)


def retire_product(conn, sku):
    products.retire(conn, sku)


def restore_product(conn, sku):
    products.restore(conn, sku)


def set_supplier(conn, sku, supplier_id):
    products.set_supplier(conn, sku, supplier_id)


def add_customer(conn, name, limit_cents=None):
    return customers.add(conn, name, limit_cents)


def add_address(conn, customer_id, street, city, country="NL"):
    return addresses.add(conn, customer_id, street, city, country)


def customer(conn, customer_id):
    return dict(customers.get(conn, customer_id))


def edit_customer(conn, customer_id, name=None, contact=None, email=None, phone=None,
                  limit_cents=None):
    contacts.edit(conn, customer_id, name, contact, email, phone, limit_cents)


def block_customer(conn, customer_id, reason):
    customers.block(conn, customer_id, reason)


def unblock_customer(conn, customer_id):
    customers.unblock(conn, customer_id)


def set_reference(conn, order_id, reference):
    edit.set_reference(conn, order_id, reference)


def set_quantity(conn, order_id, line_no, qty):
    edit.set_qty(conn, order_id, line_no, qty)


def remove_line(conn, order_id, line_no):
    edit.remove_line(conn, order_id, line_no)


def add_note(conn, order_id, text, date):
    return notes.add(conn, order_id, text, date)


def order_rows(conn, customer_id=None, status=None):
    return listing.rows(conn, customer_id, status)


def create_order(conn, cfg, customer_id, date, currency=None):
    return create.create_order(conn, cfg, customer_id, date, currency)


def set_currency(conn, cfg, order_id, code):
    order_currency.set_currency(conn, cfg, order_id, code)


def set_address(conn, order_id, address_id):
    create.set_address(conn, order_id, address_id)


def add_line(conn, cfg, order_id, sku, qty):
    return lines.add_line(conn, cfg, order_id, sku, qty)


def set_discount(conn, order_id, line_no, discount_bp):
    return discounts.set_discount(conn, order_id, line_no, discount_bp)


def confirm_order(conn, cfg, order_id, date):
    status.confirm(conn, cfg, order_id, date)


def cancel_order(conn, order_id):
    status.cancel(conn, order_id)


def copy_order(conn, cfg, order_id, date):
    return copy.copy_order(conn, cfg, order_id, date)


def order(conn, order_id):
    return view.order_data(conn, order_id)


def order_total(conn, order_id):
    create.get(conn, order_id)
    return totals.order_total(conn, order_id)


def audit_entries(conn, order_id):
    create.get(conn, order_id)
    return audit.entries(conn, order_id)


def pay(conn, order_id, amount_cents, date, reference=None):
    return payments.pay(conn, order_id, amount_cents, date, reference)


def open_amount(conn, order_id):
    return allocation.open_amount(conn, order_id)


def return_goods(conn, order_id, line_no, qty, date, reason=None, restock=True, cfg=None):
    return returns.return_goods(conn, order_id, line_no, qty, date, reason, restock, cfg)


def points(conn, customer_id):
    return loyalty.points(conn, customer_id)


def sales_rows(conn, start, end):
    return sales.rows(conn, start, end)


def vat_rows(conn, start, end):
    return vat.rows(conn, start, end)


def top_customer_rows(conn, limit=None):
    return top_customers.rows(conn, limit)


def daily_rows(conn):
    return daily.rows(conn)


def overdue_rows(conn, date=None):
    return overdue.rows(conn, date)


def aging_rows(conn, date=None):
    return aging.rows(conn, date)


def stock_value_rows(conn):
    return stock_value.rows(conn)


def unit_rows(conn, start, end):
    return quantities.unit_rows(conn, start, end)


def movement_rows(conn, start, end):
    return quantities.movement_rows(conn, start, end)


def return_rows(conn, start, end):
    return quantities.return_rows(conn, start, end)


def price_change_rows(conn, start, end):
    return product_data.price_change_rows(conn, start, end)


def category_rows(conn):
    return product_data.category_rows(conn)


def purchase_rows(conn, start, end):
    return purchases.rows(conn, start, end)


def unsold_rows(conn, start, end):
    return quantities.unsold_rows(conn, start, end)


def backorder_rows(conn):
    return quantities.backorder_rows(conn)


def import_products(conn, path, date=None):
    return product_import.load(conn, path, date)


def import_customers(conn, path):
    return customer_import.load(conn, path)


def remove_address(conn, address_id):
    addresses.remove(conn, address_id)


def find(conn, text):
    return search.rows(conn, text)


def add_supplier(conn, name, currency="EUR", email=None):
    return suppliers.add(conn, name, currency, email)


def record_purchase(conn, cfg, supplier_id, number, date, lines, currency=None):
    return invoices.record(conn, cfg, supplier_id, number, date, lines, currency)


def receive_purchase(conn, invoice_id, date):
    return receipts.receive(conn, invoice_id, date)


def reorder_rows(conn, cfg):
    return reorder.rows(conn, cfg)


def reorder_proposals(conn, cfg):
    return reorder.proposals(conn, cfg)


def start_count(conn, date):
    return counts.start(conn, date)


def set_counted(conn, count_id, sku, counted):
    counts.set_counted(conn, count_id, sku, counted)


def close_count(conn, count_id):
    return counts.close(conn, count_id)


def export_json(conn, path):
    return json_export.write(conn, path)


def import_json(conn, path):
    return json_import.load(conn, path)


def export_csv(conn, directory):
    return csv_export.write(conn, directory)


def export_ledger(conn, path):
    return ledger.write(conn, path)


def rebuild_summary(conn):
    return rebuild.rebuild(conn)


def verify_books(conn):
    return verify.verify(conn)


def purge_drafts(conn, before):
    return purge.purge_drafts(conn, before)
