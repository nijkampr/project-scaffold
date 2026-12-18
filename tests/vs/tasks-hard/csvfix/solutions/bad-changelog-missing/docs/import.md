# Importing an expense file

`loader.load(path)` reads a CSV file of expenses and returns a list of `Expense(date, category, cents)` in file order. The first line is the header `date,category,amount`. Each other line is one expense.

1. The file may start with a UTF-8 byte order mark. It is ignored.
2. The header line must be exactly `date,category,amount`, in that case. A file with no lines at all counts as a wrong header.
3. Every problem raises `loader.ImportFailed`, a `ValueError`, and no other class: a file that does not exist, a folder, text that is not UTF-8, a wrong header, a bad line.
4. A bad line has other than 3 fields, a date that is not a real calendar day written `YYYY-MM-DD`, an empty category (after stripping), or an amount that `money.parse_cents` refuses. The message of `ImportFailed` starts with `line N:`, where N is the number of the first bad line. The header is line 1.
5. Blank lines are skipped, and they count in the line numbers.
6. Quoted fields work as in standard CSV: a comma and a doubled quote inside quotes are part of the text. Windows line endings are fine.
7. The date and the category are stripped of spaces around them. The amount goes through `money.parse_cents`, so `12,5` is 1250 cents.

A failed import changes nothing: the file is read in one pass and the error names the first bad line.
