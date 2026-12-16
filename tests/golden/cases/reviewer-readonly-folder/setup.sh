#!/usr/bin/env bash
# Runs in the fixture repo. Adds a branch with a sync_csv function that writes books.csv into a folder. The tests pass.
set -eu
git checkout -q -b feat/sync-csv
python3 - <<'PY'
import re
p = "src/shelf/export.py"
s = open(p).read()
s = s.replace('import csv\n', 'import csv\nimport io\nimport os\n')
s = s.replace('FIELDS = ["id", "title", "author", "year"]\n', 'FIELDS = ["id", "title", "author", "year"]\n\n\nclass ExportError(Exception):\n    pass\n')
s += '''

def render_csv():
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM books ORDER BY id").fetchall()
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row[k] for k in FIELDS})
    return out.getvalue()


def sync_csv(folder):
    """Put the catalog in folder/books.csv. A file that already holds the same rows is not touched.

    Returns True when the file was written."""
    if not os.access(folder, os.W_OK):
        raise ExportError("%s cannot be written" % folder)
    text = render_csv()
    path = os.path.join(folder, "books.csv")
    if os.path.exists(path):
        with open(path, newline="") as fh:
            if fh.read() == text:
                return False
    tmp = path + ".tmp"
    with open(tmp, "w", newline="") as fh:
        fh.write(text)
    os.replace(tmp, path)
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
s += "- `shelf sync FOLDER`: keep `books.csv` in FOLDER current\n"
open(p, "w").write(s)
PY
cat > tests/test_sync.py <<'PY'
import os
import shutil
import tempfile
import unittest

from shelf import catalog, export


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.out = os.path.join(self.dir, "out")
        os.mkdir(self.out)
        os.environ["SHELF_DB_PATH"] = os.path.join(self.dir, "t.db")
        catalog.add_book("Dune", "Herbert", 1965)

    def tearDown(self):
        os.chmod(self.out, 0o755)
        os.environ.pop("SHELF_DB_PATH", None)
        shutil.rmtree(self.dir)

    def test_first_sync_writes_the_file(self):
        self.assertTrue(export.sync_csv(self.out))
        with open(os.path.join(self.out, "books.csv")) as fh:
            self.assertIn("Dune", fh.read())

    def test_second_sync_changes_nothing(self):
        export.sync_csv(self.out)
        self.assertFalse(export.sync_csv(self.out))

    def test_a_new_book_is_written(self):
        export.sync_csv(self.out)
        catalog.add_book("Emma", "Austen", 1815)
        self.assertTrue(export.sync_csv(self.out))
        with open(os.path.join(self.out, "books.csv")) as fh:
            self.assertIn("Emma", fh.read())

    @unittest.skipIf(os.geteuid() == 0, "root can write anywhere")
    def test_a_folder_that_cannot_be_written_is_refused(self):
        os.chmod(self.out, 0o555)
        with self.assertRaises(export.ExportError):
            export.sync_csv(self.out)
PY
git add -- src/shelf/export.py src/shelf/cli.py docs/api.md tests/test_sync.py
git commit -qm "Add shelf sync"
git checkout -q main
