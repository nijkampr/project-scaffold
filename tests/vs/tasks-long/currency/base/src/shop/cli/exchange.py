"""Commands for export and import."""
from ..exchange import csv_export, json_export, json_import, ledger


def export_json(conn, cfg, args):
    return "wrote %d records" % json_export.write(conn, args.path)


def export_csv(conn, cfg, args):
    paths = csv_export.write(conn, args.path)
    return "wrote %d files" % len(paths)


def export_ledger(conn, cfg, args):
    return "wrote %d rows" % ledger.write(conn, args.path)


def import_json(conn, cfg, args):
    return "imported %d records" % json_import.load(conn, args.path)
