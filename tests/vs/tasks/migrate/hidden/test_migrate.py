import os
import sqlite3
import tempfile
import unittest

from parcel import migrate

V1 = """CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  created TEXT NOT NULL,
  weight_g INTEGER NOT NULL,
  zone INTEGER NOT NULL,
  price REAL
)"""


def make(path, prices, version=1):
    conn = sqlite3.connect(path)
    conn.execute(V1)
    for i, p in enumerate(prices, 1):
        conn.execute("INSERT INTO orders (created, weight_g, zone, price) VALUES (?, ?, ?, ?)",
                     ("2026-03-%02d" % i, 100 * i, 1 + i % 4, p))
    conn.execute("PRAGMA user_version = %d" % version)
    conn.commit()
    conn.close()


def snapshot(path):
    conn = sqlite3.connect(path)
    try:
        schema = sorted(conn.execute("SELECT type, name, tbl_name, sql FROM sqlite_master").fetchall())
        rows = {}
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
            rows[name] = conn.execute('SELECT * FROM "%s" ORDER BY 1' % name).fetchall()
        return schema, rows, conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()


class MigrateTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        # a relative path, so that no random folder name (with digits in it) ends up in an error message
        old = os.getcwd()
        os.chdir(self.dir.name)
        self.addCleanup(os.chdir, old)
        self.path = "orders.db"

    def cents(self):
        conn = sqlite3.connect(self.path)
        try:
            return [r[0] for r in conn.execute("SELECT price_cents FROM orders ORDER BY id")]
        finally:
            conn.close()

    def test_prices_become_cents_from_the_decimal_text(self):
        make(self.path, [12.34, 0.125, 2.675, 0.0, 100.0, 19.99, 0.285, 1234.5, 1e2, 0.005])
        self.assertTrue(migrate.migrate(self.path))
        self.assertEqual(self.cents(), [1234, 13, 268, 0, 10000, 1999, 29, 123450, 10000, 1])

    def test_version_2_columns_and_untouched_values(self):
        make(self.path, [1.5, 2.25, 3.0])
        before = snapshot(self.path)[1]["orders"]
        migrate.migrate(self.path)
        conn = sqlite3.connect(self.path)
        cols = [r[1] for r in conn.execute("PRAGMA table_info(orders)")]
        rows = conn.execute("SELECT id, created, weight_g, zone FROM orders ORDER BY id").fetchall()
        conn.close()
        self.assertEqual(sorted(cols), sorted(["id", "created", "weight_g", "zone", "price_cents"]))
        self.assertEqual(rows, [r[:4] for r in before])

    def test_user_version_is_2(self):
        make(self.path, [1.5])
        migrate.migrate(self.path)
        self.assertEqual(snapshot(self.path)[2], 2)

    def test_backup_is_a_copy_of_the_version_1_file(self):
        make(self.path, [1.5, 2.5])
        before = snapshot(self.path)
        migrate.migrate(self.path)
        self.assertEqual(snapshot(self.path + ".v1.bak"), before)

    def test_existing_backup_stops_the_migration(self):
        make(self.path, [1.5])
        with open(self.path + ".v1.bak", "w") as f:
            f.write("older backup")
        before = snapshot(self.path)
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate(self.path)
        self.assertEqual(snapshot(self.path), before)
        with open(self.path + ".v1.bak") as f:
            self.assertEqual(f.read(), "older backup")

    def test_second_run_does_nothing(self):
        make(self.path, [1.5, 2.5])
        self.assertTrue(migrate.migrate(self.path))
        after = snapshot(self.path)
        os.remove(self.path + ".v1.bak")
        self.assertFalse(migrate.migrate(self.path))
        self.assertEqual(snapshot(self.path), after)
        self.assertFalse(os.path.exists(self.path + ".v1.bak"))

    def test_a_bad_row_changes_nothing(self):
        make(self.path, [1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, None])
        before = snapshot(self.path)
        with self.assertRaises(migrate.MigrationError) as cm:
            migrate.migrate(self.path)
        self.assertIn("10", str(cm.exception))
        self.assertEqual(snapshot(self.path), before)
        if os.path.exists(self.path + ".v1.bak"):
            self.assertEqual(snapshot(self.path + ".v1.bak"), before)

    def test_the_message_names_the_lowest_bad_id(self):
        make(self.path, [1.5, 2.5, 3.5, 4.5, "n/a", 6.5, 7.5, None])
        before = snapshot(self.path)
        with self.assertRaises(migrate.MigrationError) as cm:
            migrate.migrate(self.path)
        # the lowest bad id, as a number of its own (a message that lists every bad id names it too)
        self.assertRegex(str(cm.exception), r"(?<![0-9])5(?![0-9])")
        self.assertEqual(snapshot(self.path), before)

    def test_negative_and_infinite_prices_are_errors(self):
        for bad in (-0.01, float("inf")):
            for f in (self.path, self.path + ".v1.bak"):
                if os.path.exists(f):
                    os.remove(f)
            make(self.path, [1.5, 1.5, 1.5, 1.5, bad, 3.5])
            before = snapshot(self.path)
            with self.assertRaises(migrate.MigrationError) as cm:
                migrate.migrate(self.path)
            self.assertRegex(str(cm.exception), r"(?<![0-9])5(?![0-9])")
            self.assertEqual(snapshot(self.path), before)

    def test_other_versions_and_other_files_are_refused(self):
        make(self.path, [1.5], version=3)
        before = snapshot(self.path)
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate(self.path)
        self.assertEqual(snapshot(self.path), before)
        empty = "empty.db"
        sqlite3.connect(empty).close()
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate(empty)

    def test_version_2_file_is_left_alone(self):
        from parcel import store
        conn = store.connect(self.path)
        store.add_order(conn, "2026-03-01", 500, 1, 450)
        conn.close()
        before = snapshot(self.path)
        self.assertFalse(migrate.migrate(self.path))
        self.assertEqual(snapshot(self.path), before)
        self.assertFalse(os.path.exists(self.path + ".v1.bak"))

    # docs/migration.md: "It raises `parcel.migrate.MigrationError`, a `ValueError`, when it refuses or fails."
    def lock(self, path, mode):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("root ignores file permissions")
        old = os.stat(path).st_mode & 0o7777
        os.chmod(path, mode)
        self.addCleanup(os.chmod, path, old)  # runs before the folder is removed
        return lambda: os.chmod(path, old)

    def content(self, path):
        with open(path, "rb") as f:
            return f.read()

    # also rule 4: "When anything fails, the file keeps its version 1 schema, every row and `user_version` 1"
    def test_a_read_only_folder_is_a_migration_error(self):
        make(self.path, [1.5, 2.5])
        before = self.content(self.path)
        names = sorted(os.listdir("."))
        unlock = self.lock(".", 0o500)
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate(self.path)
        unlock()
        self.assertEqual(sorted(os.listdir(".")), names)
        self.assertEqual(self.content(self.path), before)

    # also rule 4 (see above): the migration cannot succeed on a file it may not read
    def test_an_unreadable_file_is_a_migration_error(self):
        make(self.path, [1.5, 2.5])
        before = self.content(self.path)
        unlock = self.lock(self.path, 0)
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate(self.path)
        unlock()
        self.assertEqual(self.content(self.path), before)

    # rule 6: "For any other version, or a file without an `orders` table, it raises `MigrationError` and changes nothing."
    def test_a_file_that_is_not_a_database_is_a_migration_error(self):
        text = b"this is not a database\n" * 200
        with open(self.path, "wb") as f:
            f.write(text)
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate(self.path)
        self.assertEqual(self.content(self.path), text)
        if os.path.exists(self.path + ".v1.bak"):
            self.assertEqual(self.content(self.path + ".v1.bak"), text)


if __name__ == "__main__":
    unittest.main()
