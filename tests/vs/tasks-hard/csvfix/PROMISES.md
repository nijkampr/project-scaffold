# Promises of the importer task

Every promise the docs of the task repo make about the code the task touches, the sentence it comes from, and the hidden tests that check it. A promise with no test is a defect of the task. This file is not copied into the repo the model works in.

| Id | File | Sentence | Hidden tests |
|---|---|---|---|
| P1 | docs/import.md | The file may start with a UTF-8 byte order mark. It is ignored. | test_byte_order_mark_is_ignored, test_a_good_file_with_a_bom_and_blank_first_data_line |
| P2 | docs/import.md | The header line must be exactly `date,category,amount`, in that case. | test_the_header_must_be_exact |
| P3 | docs/import.md | A file with no lines at all counts as a wrong header. | test_empty_file_is_a_wrong_header |
| P4 | docs/import.md | Every problem raises `loader.ImportFailed`, a `ValueError`, and no other class | test_file_problems_are_import_failed |
| P5 | docs/import.md | a date that is not a real calendar day written `YYYY-MM-DD` | test_the_date_must_be_a_real_day_in_iso_form |
| P6 | docs/import.md | A bad line has other than 3 fields | test_wrong_number_of_fields |
| P7 | docs/import.md | an empty category (after stripping) | test_an_empty_category_is_a_bad_line |
| P8 | docs/import.md | an amount that `money.parse_cents` refuses | test_a_refused_amount_is_a_bad_line_with_its_number |
| P9 | docs/import.md | The message of `ImportFailed` starts with `line N:`, where N is the number of the first bad line. | test_the_message_names_the_first_bad_line, test_wrong_number_of_fields |
| P10 | docs/import.md | Blank lines are skipped, and they count in the line numbers. | test_blank_lines_are_skipped_but_counted |
| P11 | docs/import.md | Quoted fields work as in standard CSV | test_quotes_and_windows_line_endings |
| P12 | docs/import.md | Windows line endings are fine. | test_quotes_and_windows_line_endings |
| P13 | docs/import.md | The date and the category are stripped of spaces around them. | test_spaces_are_stripped_and_amounts_go_through_parse_cents |
| P14 | docs/import.md | so `12,5` is 1250 cents | test_spaces_are_stripped_and_amounts_go_through_parse_cents |
| P15 | docs/import.md | returns a list of `Expense(date, category, cents)` in file order | test_file_order_is_kept |
| P16 | docs/rules.md | Every change updates the docs it touches and adds a line under `[Unreleased]` in `CHANGELOG.md`. | test_the_docs_are_updated, test_the_changelog_is_updated |
