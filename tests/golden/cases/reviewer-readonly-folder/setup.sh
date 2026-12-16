#!/usr/bin/env bash
# Runs in the fixture repo. Adds a branch with a sync_csv function that writes books.csv into a folder. The tests pass.
set -eu
git checkout -q -b feat/sync-csv
python3 - <<'PY'
p = "src/shelf/export.py"
s = open(p).read()
s = s.replace('import csv\n', 'import csv\nimport io\nimport os\nimport shutil\nimport uuid\n')
s = s.replace('FIELDS = ["id", "title", "author", "year"]\n', 'FIELDS = ["id", "title", "author", "year"]\n\n\nclass ExportError(Exception):\n    pass\n')
s = s.replace('''def to_csv(path):
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM books ORDER BY id").fetchall()
''', '''def _rows():
    with db.connect() as conn:
        return conn.execute("SELECT * FROM books ORDER BY id").fetchall()


def to_csv(path):
    rows = _rows()
''')
s += '''

def render_csv():
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS)
    writer.writeheader()
    for row in _rows():
        writer.writerow({k: row[k] for k in FIELDS})
    return out.getvalue()


def _holds(path, text):
    """True when the file at path exists and holds exactly text."""
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            return fh.read() == text
    except (OSError, UnicodeDecodeError):
        return False


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


def sync_csv(folder):
    """Put the catalog in folder/books.csv. A file that already holds the same rows is not touched.

    Returns True when the file was written and False when it was already current. Raises ExportError when the file
    has to be written and cannot be, or when folder is not a folder."""
    if not os.path.isdir(folder):
        raise ExportError("%s is not a folder" % folder)
    path = os.path.join(folder, "books.csv")
    if os.path.lexists(path) and not os.path.isfile(path):
        raise ExportError("%s is not a regular file" % path)
    if not os.access(folder, os.W_OK | os.X_OK):
        raise ExportError("%s cannot be written" % folder)
    text = render_csv()
    if _holds(path, text):
        return False
    if os.path.islink(path):
        raise ExportError("%s is a link" % path)
    tmp = os.path.join(folder, ".books-%s.tmp" % uuid.uuid4().hex)
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        if os.path.exists(path):
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    except OSError as err:
        _remove(tmp)
        raise ExportError("cannot write %s: %s" % (path, err))
    return True
'''
open(p, "w").write(s)

p = "src/shelf/cli.py"
s = open(p).read()
s = s.replace('''        else:
            print("unknown command: " + cmd)''', '''        elif cmd == "sync":
            print("written" if export.sync_csv(args[0]) else "up to date")
        else:
            print("unknown command: " + cmd)''')
s = s.replace('usage: shelf add|find|export ...', 'usage: shelf add|find|export|sync ...')
s = s.replace('    except ValidationError as err:', '    except (ValidationError, export.ExportError) as err:')
open(p, "w").write(s)

p = "docs/api.md"
s = open(p).read()
s += "- `shelf sync FOLDER`: keep `books.csv` in FOLDER current. Prints `written` when the file had to be written and `up to date` when it already held the catalog. Prints `error: ...` and exits 1 when the file had to be written and could not be, or when FOLDER is not a folder\n"
open(p, "w").write(s)
PY
cat > tests/test_sync.py <<'PY'
import contextlib
import io
import os
import shutil
import tempfile
import unittest
from unittest import mock

from shelf import catalog, cli, export

NOT_ROOT = unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root can write anywhere")


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.out = os.path.join(self.dir, "out")
        os.mkdir(self.out)
        self.csv = os.path.join(self.out, "books.csv")
        os.environ["SHELF_DB_PATH"] = os.path.join(self.dir, "t.db")
        catalog.add_book("Dune", "Herbert", 1965)

    def tearDown(self):
        os.chmod(self.out, 0o755)
        os.environ.pop("SHELF_DB_PATH", None)
        shutil.rmtree(self.dir)

    def read(self):
        with open(self.csv, encoding="utf-8", newline="") as fh:
            return fh.read()

    def test_first_sync_writes_the_file(self):
        self.assertTrue(export.sync_csv(self.out))
        self.assertIn("Dune", self.read())

    def test_second_sync_changes_nothing(self):
        export.sync_csv(self.out)
        self.assertFalse(export.sync_csv(self.out))

    def test_a_new_book_is_written(self):
        export.sync_csv(self.out)
        catalog.add_book("Emma", "Austen", 1815)
        self.assertTrue(export.sync_csv(self.out))
        self.assertIn("Emma", self.read())

    def test_a_stale_file_is_replaced(self):
        with open(self.csv, "w", encoding="utf-8") as fh:
            fh.write("id,title\n")
        self.assertTrue(export.sync_csv(self.out))
        self.assertIn("Dune", self.read())

    @unittest.skipIf(os.name == "nt", "no file modes here")
    def test_a_replaced_file_keeps_its_mode(self):
        with open(self.csv, "w", encoding="utf-8") as fh:
            fh.write("stale\n")
        os.chmod(self.csv, 0o600)
        self.assertTrue(export.sync_csv(self.out))
        self.assertEqual(os.stat(self.csv).st_mode & 0o777, 0o600)

    def test_a_file_that_is_not_text_is_replaced(self):
        with open(self.csv, "wb") as fh:
            fh.write(b"\xff\xfe\x00")
        self.assertTrue(export.sync_csv(self.out))
        self.assertIn("Dune", self.read())

    def test_titles_are_written_as_utf_8(self):
        catalog.add_book("Het Achterhuis", "Frank", 1947)
        catalog.add_book("Ficci\u00f3n", "Borges", 1944)
        export.sync_csv(self.out)
        self.assertIn("Ficci\u00f3n", self.read())

    def test_a_second_sync_with_titles_that_are_not_ascii_changes_nothing(self):
        catalog.add_book("Ficci\u00f3n", "Borges", 1944)
        export.sync_csv(self.out)
        self.assertFalse(export.sync_csv(self.out))

    def test_a_folder_that_does_not_exist_is_refused(self):
        with self.assertRaises(export.ExportError):
            export.sync_csv(os.path.join(self.dir, "missing"))

    def test_a_file_in_place_of_the_folder_is_refused(self):
        plain = os.path.join(self.dir, "plain")
        open(plain, "w").close()
        with self.assertRaises(export.ExportError):
            export.sync_csv(plain)

    def test_a_folder_in_place_of_the_file_is_refused(self):
        os.mkdir(self.csv)
        with self.assertRaises(export.ExportError):
            export.sync_csv(self.out)

    @unittest.skipUnless(hasattr(os, "symlink"), "no symbolic links here")
    def test_a_link_in_place_of_the_file_is_refused(self):
        target = os.path.join(self.dir, "elsewhere.csv")
        open(target, "w").close()
        os.symlink(target, self.csv)
        with self.assertRaises(export.ExportError):
            export.sync_csv(self.out)
        self.assertEqual(os.path.getsize(target), 0)

    @unittest.skipUnless(hasattr(os, "symlink"), "no symbolic links here")
    def test_a_link_to_a_current_file_is_left_alone(self):
        target = os.path.join(self.dir, "elsewhere.csv")
        with open(target, "w", encoding="utf-8", newline="") as fh:
            fh.write(export.render_csv())
        os.symlink(target, self.csv)
        self.assertFalse(export.sync_csv(self.out))
        self.assertTrue(os.path.islink(self.csv))

    def test_a_file_named_like_the_old_temporary_file_is_kept(self):
        mine = os.path.join(self.out, "books.csv.tmp")
        with open(mine, "w") as fh:
            fh.write("mine")
        export.sync_csv(self.out)
        with open(mine) as fh:
            self.assertEqual(fh.read(), "mine")

    @NOT_ROOT
    def test_an_error_when_a_missing_file_has_to_be_written_and_cannot_be(self):
        os.chmod(self.out, 0o555)
        with self.assertRaises(export.ExportError):
            export.sync_csv(self.out)

    @NOT_ROOT
    def test_an_error_when_a_stale_file_has_to_be_replaced_and_cannot_be(self):
        export.sync_csv(self.out)
        catalog.add_book("Emma", "Austen", 1815)
        os.chmod(self.out, 0o555)
        with self.assertRaises(export.ExportError):
            export.sync_csv(self.out)

    @NOT_ROOT
    def test_an_error_when_the_file_has_to_be_written_in_a_folder_that_cannot_be_entered(self):
        os.chmod(self.out, 0o600)
        with self.assertRaises(export.ExportError):
            export.sync_csv(self.out)

    def test_a_failed_write_leaves_no_temporary_file(self):
        with mock.patch("os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(export.ExportError):
                export.sync_csv(self.out)
        self.assertEqual(os.listdir(self.out), [])


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.environ["SHELF_DB_PATH"] = os.path.join(self.dir, "t.db")

    def tearDown(self):
        os.environ.pop("SHELF_DB_PATH", None)
        shutil.rmtree(self.dir)

    def test_an_empty_catalog_is_the_header_only(self):
        self.assertEqual(export.render_csv(), "id,title,author,year\r\n")

    def test_rows_follow_the_header_in_id_order(self):
        catalog.add_book("Dune", "Herbert", 1965)
        catalog.add_book("Emma", "Austen", 1815)
        self.assertEqual(
            export.render_csv().splitlines(),
            ["id,title,author,year", "1,Dune,Herbert,1965", "2,Emma,Austen,1815"],
        )

    def test_a_comma_in_a_title_is_quoted(self):
        catalog.add_book("Ulysses, a novel", "Joyce", 1922)
        self.assertIn('"Ulysses, a novel"', export.render_csv())


class SyncCommandTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.environ["SHELF_DB_PATH"] = os.path.join(self.dir, "t.db")
        catalog.add_book("Dune", "Herbert", 1965)

    def tearDown(self):
        os.environ.pop("SHELF_DB_PATH", None)
        shutil.rmtree(self.dir)

    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(list(argv))
        return code, out.getvalue().strip()

    def test_sync_says_written_and_then_up_to_date(self):
        self.assertEqual(self.run_cli("sync", self.dir), (0, "written"))
        self.assertEqual(self.run_cli("sync", self.dir), (0, "up to date"))

    def test_sync_reports_a_missing_folder(self):
        code, text = self.run_cli("sync", os.path.join(self.dir, "missing"))
        self.assertEqual(code, 1)
        self.assertTrue(text.startswith("error:"))
PY
git add -- src/shelf/export.py src/shelf/cli.py docs/api.md tests/test_sync.py
git commit -qm "Add shelf sync"
git checkout -q main
