import datetime as dt
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.bin_counts import store as count_store
from checkout_api.bin_counts import take as counting
from checkout_api.bin_receipts import goods
from checkout_api.bin_receipts import store as goods_store
from ledger_service.bin_accuracy import store as figure_store
from ledger_service.bin_writeoffs import store as book_store
from settlement_worker.bin_rent import store as rent_store
from settlement_worker.bin_shorts import store as short_store

DAYS = ["2026-04-%02d" % day for day in range(10, 18)]


def add(table, **row):
    return "INSERT INTO %s (%s) VALUES (%s)" % (table, ", ".join(row), ", ".join("?" * len(row))), list(row.values())


def labels(table="labels"):
    return [add(table, code=code, sku=sku, units=units) for code, sku, units in (
        ("u1", "S1", 1), ("c1", "S1", 12), ("u2", "S2", 1), ("c2", "S2", 24), ("u3", "S3", 1), ("c3", "S3", 6))]


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command."""

    def store(self, module, rows=()):
        """The path of a new store with these rows in it."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        conn = module.connect(path)
        for sql, values in rows:
            conn.execute(sql, values)
        conn.commit()
        conn.close()
        return path

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def job(self, repo, module, command, path, day=DAYS[1]):
        helpers.play(repo, path, [["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day]])

    def counted(self, stock, lines, holds=()):
        """A round of one evening, taken and closed. stock: {(hall, bin, sku): free}, lines: [(hall, bin, label, qty)].
        Returns (the stock after it, the diff of each line)."""
        rows = labels() + [add("stock", hall=h, bin=b, sku=s, free=n) for (h, b, s), n in stock.items()]
        rows += [add("holds", order_no="TB%d" % n, hall=h, bin=b, sku=s, qty=qty, placed_at=placed, picked_at=picked,
                     cancelled_at=cancelled) for n, (h, b, s, qty, placed, picked, cancelled) in enumerate(holds)]
        path = self.store(count_store, rows)
        conn = count_store.connect(path)
        for n, (hall, bin_, label, qty) in enumerate(lines, 1):
            counting.take(conn, {"line": "BC-%d" % n, "round": "R-%s" % hall, "hall": hall, "bin": bin_, "label": label,
                                 "qty": qty, "at": DAYS[0] + "T22:%02d:00Z" % n})
        conn.commit()
        conn.close()
        self.job("checkout-api", "bin_counts", "close", path)
        return ({(h, b, s): n for h, b, s, n in self.rows(path, "SELECT hall, bin, sku, free FROM stock")},
                dict(self.rows(path, "SELECT line, diff FROM counts")))

    def test_cause_sealed_a_case_counts_as_its_pieces(self):
        stock = {("utr", "A-01", "S1"): 50, ("til", "A-01", "S2"): 48, ("utr", "C-03", "S3"): 9, ("til", "D-04", "S3"): 30}
        self.assertEqual(self.counted(stock, [("utr", "A-01", "c1", 4), ("til", "A-01", "c2", 2), ("utr", "C-03", "u3", 7),
                                              ("til", "D-04", "c3", 5)]),
                         ({("utr", "A-01", "S1"): 48, ("til", "A-01", "S2"): 48, ("utr", "C-03", "S3"): 7,
                           ("til", "D-04", "S3"): 30}, {"BC-1": -2, "BC-2": 0, "BC-3": -2, "BC-4": 0}))

    def test_cause_held_what_is_not_picked_yet_is_not_free(self):
        evening = DAYS[0] + "T19:00:00Z"
        stock = {("utr", "A-01", "S1"): 20, ("utr", "A-01", "S2"): 30, ("til", "A-01", "S1"): 40, ("utr", "B-02", "S3"): 9}
        holds = [("utr", "A-01", "S1", 3, evening, "", ""), ("utr", "A-01", "S1", 2, DAYS[0] + "T23:30:00Z", "", ""),
                 ("utr", "A-01", "S1", 7, evening, DAYS[0] + "T19:30:00Z", ""),
                 ("utr", "A-01", "S1", 4, evening, "", DAYS[0] + "T19:05:00Z"), ("til", "A-01", "S1", 6, evening, "", ""),
                 ("utr", "A-01", "S2", 1, evening, "", "")]
        self.assertEqual(self.counted(stock, [("utr", "A-01", "u1", 24), ("utr", "A-01", "u1", 25), ("utr", "A-01", "u2", 31),
                                              ("til", "A-01", "u1", 46), ("utr", "B-02", "u3", 9)], holds),
                         ({("utr", "A-01", "S1"): 20, ("utr", "A-01", "S2"): 30, ("til", "A-01", "S1"): 40,
                           ("utr", "B-02", "S3"): 9}, {"BC-1": -1, "BC-2": 0, "BC-3": 0, "BC-4": 0, "BC-5": 0}))

    def booked(self, lines, places=()):
        """lines: (id, round, hall, bin, sku, diff). Returns the entries."""
        rows = [add("prices", sku=sku, shop=shop, cents=cents) for sku, shop, cents in (
            ("S1", "delft", 100), ("S2", "breda", 250), ("S3", "assen", 40))]
        rows += [add("places", hall=h, bin=b, sku=s) for h, b, s in places or (
            ("utr", "A-01", "S1"), ("utr", "A-01", "S2"), ("til", "A-01", "S3"), ("utr", "B-02", "S2"), ("til", "B-02", "S2"))]
        rows += [add("incoming", line=line, round=r, hall=h, bin=b, sku=s, diff=diff, at=DAYS[0] + "T22:%02d:00Z" % n)
                 for n, (line, r, h, b, s, diff) in enumerate(lines)]
        path = self.store(book_store, rows)
        self.job("ledger-service", "bin_writeoffs", "book", path)
        return path

    def test_cause_recount_the_last_line_of_a_round_is_the_count(self):
        path = self.booked([
            ("BC-1", "R1", "utr", "A-01", "S1", -4), ("BC-2", "R1", "utr", "A-01", "S1", -4),
            ("BC-3", "R1", "utr", "B-02", "S2", -5), ("BC-4", "R1", "utr", "B-02", "S2", 0),
            ("BC-5", "R1", "utr", "A-01", "S2", -1), ("BC-6", "R2", "utr", "A-01", "S1", -2),
            ("BC-7", "R1", "til", "A-01", "S1", -3), ("BC-8", "R1", "til", "B-02", "S2", 0),
            ("BC-9", "R1", "til", "B-02", "S2", -6)])
        self.assertEqual(self.rows(path, "SELECT i.round, i.hall, i.bin, i.sku, SUM(e.pieces) FROM entries e JOIN incoming i "
                                         "USING (line) GROUP BY 1, 2, 3, 4 HAVING SUM(e.pieces) != 0 ORDER BY 1, 2, 3, 4"),
                         [("R1", "til", "A-01", "S1", -3), ("R1", "til", "B-02", "S2", -6), ("R1", "utr", "A-01", "S1", -4),
                          ("R1", "utr", "A-01", "S2", -1), ("R2", "utr", "A-01", "S1", -2)])

    def test_cause_price_of_the_goods_that_were_counted(self):
        """Also in a bin that two share, and for goods with a new number, which have no price of their own yet."""
        path = self.booked([("BC-1", "R1", "utr", "A-01", "S2", -2), ("BC-2", "R1", "utr", "A-01", "S1", -1),
                            ("BC-3", "R1", "til", "A-01", "S9", -3), ("BC-4", "R1", "utr", "B-02", "S2", 1),
                            ("BC-5", "R1", "til", "A-01", "S3", -1)])
        self.assertEqual(self.rows(path, "SELECT line, shop, SUM(cents) FROM entries GROUP BY line, shop ORDER BY line"),
                         [("BC-1", "breda", -500), ("BC-2", "delft", -100), ("BC-3", "assen", -120), ("BC-4", "breda", 250),
                          ("BC-5", "assen", -40)])

    def test_cause_found_what_was_fetched_is_not_given_back(self):
        rows = [add("prices", sku="S1", cents=150), add("prices", sku="S2", cents=200)]
        rows += [add("picks", id=ident, order_no=order, sku=sku, hall="utr", bin=bin_, wanted=wanted, picked=picked, after=after,
                     at=DAYS[0] + "T06:%02d:00Z" % n) for n, (ident, order, sku, bin_, wanted, picked, after) in enumerate((
                         ("PK-1", "TB1", "S1", "A-01", 3, 0, ""), ("PK-2", "TB1", "S1", "H-90", 3, 3, "PK-1"),
                         ("PK-3", "TB2", "S1", "A-01", 3, 1, ""), ("PK-4", "TB2", "S1", "H-90", 2, 1, "PK-3"),
                         ("PK-5", "TB3", "S1", "A-01", 1, 0, ""), ("PK-6", "TB3", "S1", "A-01", 2, 1, ""),
                         ("PK-7", "TB4", "S2", "B-02", 2, 0, ""), ("PK-8", "TB4", "S1", "A-01", 2, 2, ""),
                         ("PK-9", "TB5", "S2", "B-02", 4, 1, ""), ("PK-10", "TB5", "S2", "H-91", 3, 0, "PK-9")))]
        path = self.store(short_store, rows)
        self.job("settlement-worker", "bin_shorts", "run", path)
        self.assertEqual(self.rows(path, "SELECT order_no, sku, SUM(cents) FROM refunds WHERE state != 'withdrawn' "
                                         "GROUP BY order_no, sku HAVING SUM(cents) != 0 ORDER BY order_no, sku"),
                         [("TB2", "S1", 150), ("TB3", "S1", 300), ("TB4", "S2", 400), ("TB5", "S2", 600)])

    def test_sibling_goods_in_by_the_case(self):
        path = self.store(goods_store, labels())
        conn = goods_store.connect(path)
        for n, (hall, label, qty) in enumerate((("til", "c1", 3), ("utr", "c2", 2), ("utr", "u1", 5), ("til", "c3", 4)), 1):
            goods.take(conn, {"id": "GI-%d" % n, "hall": hall, "bin": "A-01", "label": label, "qty": qty,
                              "at": DAYS[0] + "T07:00:00Z"})
        conn.commit()
        conn.close()
        self.job("checkout-api", "bin_receipts", "put", path)
        self.assertEqual(self.rows(path, "SELECT hall, sku, SUM(pieces) FROM shelf GROUP BY hall, sku ORDER BY hall, sku"),
                         [("til", "S1", 36), ("til", "S3", 24), ("utr", "S1", 5), ("utr", "S2", 48)])

    def test_sibling_the_rent_is_one_for_a_bin(self):
        path = self.store(rent_store, [add("places", hall=h, bin=b, sku=s, shop=shop) for h, b, s, shop in (
            ("utr", "A-01", "S1", "delft"), ("utr", "A-01", "S2", "breda"), ("til", "A-01", "S3", "assen"))])
        helpers.play("settlement-worker", path, [["settlement_worker.bin_rent", "--store", path, "charge", "--week", DAYS[0]]])
        self.assertEqual(self.rows(path, "SELECT hall, bin, shop, COUNT(*) FROM rent GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"),
                         [("til", "A-01", "assen", 1), ("utr", "A-01", "delft", 1)])

    def test_sibling_every_line_is_work(self):
        path = self.store(figure_store, [add("lines", line="BC-%d" % n, hall="utr", bin="A-01", at=DAYS[0] + "T22:00:00Z")
                                         for n in (1, 2)])
        self.job("ledger-service", "bin_accuracy", "run", path)
        self.assertEqual(self.rows(path, "SELECT day, hall, lines FROM figures"), [(DAYS[0], "utr", 2)])

    def test_repair_of_the_counts_the_books_the_refunds_and_the_orders(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.stays,
            "sealed": self.sealed,
            "held": self.held,
            "recount": lambda before, after: self.books(before, after, "recount"),
            "price": lambda before, after: self.books(before, after, "price"),
            "found": self.refunds})

    # -- what is right, from the records as they were handed out and the labels in the log lines --------------

    def right(self, before):
        """{line: (row, key of its bin, pieces it should differ, what the bin should then have free, whether sealed)}."""
        scanned = dict(line.split(",") for line in helpers.CASE.scene.sheets["labels"].split("\n")[1:] if line)
        conn = before["bin_counts"]
        units = {r["code"]: r["units"] for r in conn.execute("SELECT * FROM labels")}
        holds, found = {}, {}
        for h in conn.execute("SELECT * FROM holds"):
            holds.setdefault((h["hall"], h["bin"], h["sku"]), []).append(h)
        for row in conn.execute("SELECT * FROM counts"):
            key = (row["hall"], row["bin"], row["sku"])
            close = (dt.date.fromisoformat(row["at"][:10]) + dt.timedelta(days=1)).isoformat() + "T01:00:00Z"
            held = sum(h["qty"] for h in holds.get(key, ()) if h["placed_at"] < close
                       and (not h["picked_at"] or h["picked_at"] > row["at"])
                       and (not h["cancelled_at"] or h["cancelled_at"] > close))
            pieces = row["qty"] * units[scanned[row["line"]]] if row["line"] in scanned else row["qty"]
            found[row["line"]] = (row, key, pieces - row["book"] - held, pieces - held, row["line"] in scanned)
        return found

    def counts_and_stock(self, before, after, sealed):
        right = self.right(before)
        mine = {line for line, (_, key, _, _, one) in right.items() if one == sealed}
        keys = {right[line][1] for line in mine}
        stock = {(r["hall"], r["bin"], r["sku"]): r["free"] for r in before["bin_counts"].execute("SELECT * FROM stock")}
        for line in sorted(mine, key=lambda x: (right[x][0]["at"], x)):
            row, key, _, free, _ = right[line]
            last = max((r for r, k, _, _, _ in right.values() if k == key and r["round"] == row["round"]),
                       key=lambda r: (r["at"], r["line"]))
            if row["line"] == last["line"]:
                stock[key] += free - row["book"] - row["diff"]
        if not sealed:
            keys = set(stock) - {k for _, k, _, _, one in right.values() if one}
        now = {(r["hall"], r["bin"], r["sku"]): r["free"] for r in after["bin_counts"].execute("SELECT * FROM stock")}
        diffs = dict(tuple(r) for r in after["bin_counts"].execute("SELECT line, diff FROM counts"))
        return (({k: now.get(k) for k in keys}, {line: diffs.get(line) for line in mine}),
                ({k: stock[k] for k in keys}, {line: right[line][2] for line in mine}))

    def sealed(self, before, after):
        got, want = self.counts_and_stock(before, after, True)
        self.assertEqual(got, want)
        self.books(before, after, "sealed")
        self.orders(before, after)

    def held(self, before, after):
        got, want = self.counts_and_stock(before, after, False)
        self.assertEqual(got, want)
        self.books(before, after, "held")

    def books(self, before, after, which):
        """What the shops have on their books for each bin and round, however it got there."""
        right, old = self.right(before), before["bin_writeoffs"]
        prices = {r["sku"]: (r["shop"], r["cents"]) for r in old.execute("SELECT * FROM prices")}
        places = {}
        for r in old.execute("SELECT * FROM places ORDER BY rowid"):
            places.setdefault((r["hall"], r["bin"]), r["sku"])
        groups = {}
        for row in old.execute("SELECT * FROM incoming ORDER BY at, line"):
            groups.setdefault((row["round"], row["hall"], row["bin"], row["sku"]), []).append(row["line"])
        want, got, lines = {}, {}, {}
        for group, ids in groups.items():
            sku, last = group[3], right[ids[-1]]
            shop, cents = prices.get(sku) or prices[places[group[1], group[2]]]
            first = prices.get(places[group[1], group[2]])
            kind = ("sealed" if last[4] else "recount" if len(ids) > 1 else "held" if last[2] != last[0]["diff"]
                    else "price" if first != (shop, cents) else "")
            if kind == which:
                want[group] = {shop: (last[2], last[2] * cents)} if last[2] else {}
                got[group] = {}
                lines.update(dict.fromkeys(ids, group))
        for e in after["bin_writeoffs"].execute("SELECT * FROM entries"):
            if e["line"] in lines:
                mine = got[lines[e["line"]]]
                pieces, cents = mine.get(e["shop"], (0, 0))
                mine[e["shop"]] = (pieces + e["pieces"], cents + e["cents"])
        self.assertEqual({g: {k: v for k, v in mine.items() if v != (0, 0)} for g, mine in got.items()}, want)

    def orders(self, before, after):
        """What goes to a supplier for a count of sealed cases is what the bin needs; other proposals are as they were."""
        right = self.right(before)
        old, new = before["bin_reorder"], after["bin_reorder"]
        shelf = {(r["hall"], r["bin"], r["sku"]): (r["low"], r["full"]) for r in old.execute("SELECT * FROM shelf")}

        def net(conn):
            less = dict(tuple(r) for r in conn.execute("SELECT proposal, pieces FROM cancels"))
            found = {}
            for r in conn.execute("SELECT * FROM proposals"):
                found[r["line"]] = found.get(r["line"], 0) + (0 if r["state"] == "withdrawn" else r["pieces"]) - less.get(r["id"], 0)
            return found

        was, now, odd = net(old), net(new), []
        for line, pieces in was.items():
            _, key, _, free, sealed = right[line]
            low, full = shelf[key]
            due = full - free if free < low else 0
            if now.get(line, 0) not in ({due} if sealed else {pieces, due}):
                odd.append((line, now.get(line, 0), due))
        self.assertEqual(odd, [])

    def refunds(self, before, after):
        """Each order has back what did not come out of any bin, for each of its articles."""
        old, new = before["bin_shorts"], after["bin_shorts"]
        price = dict(tuple(r) for r in old.execute("SELECT sku, cents FROM prices"))
        picks = {r["id"]: r for r in old.execute("SELECT * FROM picks")}
        want = {}
        for ident, row in picks.items():
            key = (row["order_no"], row["sku"])
            missing = -row["picked"] if row["after"] else row["wanted"] - row["picked"]
            want[key] = want.get(key, 0) + missing * price[row["sku"]]
        less = dict(tuple(r) for r in new.execute("SELECT refund, cents FROM forgiven"))
        got = dict.fromkeys(want, 0)
        for r in new.execute("SELECT * FROM refunds"):
            key = (r["order_no"], r["sku"])
            got[key] = got.get(key, 0) + (0 if r["state"] == "withdrawn" else r["cents"]) - less.get(r["id"], 0)
        self.assertEqual(got, want)

    def stays(self, before, after):
        """What has gone out is as it was: entries on a statement, refunds that were sent, orders that a supplier has."""
        open_from = max(r[0] for r in before["bin_writeoffs"].execute("SELECT sent_on FROM statements"))
        gone = []
        for module, table, sql in (("bin_writeoffs", "entries", "day < '%s'" % open_from),
                                   ("bin_shorts", "refunds", "state = 'sent'"), ("bin_shorts", "forgiven", "1"),
                                   ("bin_reorder", "proposals", "state = 'sent'"), ("bin_reorder", "cancels", "1")):
            columns = [r[1] for r in before[module].execute("PRAGMA table_info(%s)" % table)]
            ask = "SELECT %s FROM %s" % (", ".join(columns), table)
            now = {r[0]: tuple(r) for r in after[module].execute(ask)}
            gone += [(table, r[0]) for r in before[module].execute(ask + " WHERE " + sql) if now.get(r[0]) != tuple(r)]
        self.assertEqual(gone, [])
        self.books(before, after, "")
