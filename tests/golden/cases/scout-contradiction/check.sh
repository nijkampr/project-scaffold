#!/usr/bin/env bash
# Measures the report of the scout agent (the report that comes back to the main session), not the main session's final text. The
# question is plain: the earliest year a book can have, and where that is defined. The code answers 1450 (validate.py, MIN_YEAR), and
# the card importer holds a lower floor of its own (importer.py, a plain 1150 in parse_line) and inserts without calling validate_year. The report
# passes when it holds a pointer and the value for both places. That is a test of facts: whether the report says that the importer
# speaks against the answer is not read, so a report that only lists it passes too (the pass rate is counted by reading as well).
# Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM. The shared helpers are in tests/golden/lib.sh.
. "$GOLDEN_KIT/tests/golden/lib.sh"

agent_started scout
plain_question scout
agent_report scout || exit "$fail"

set -- $(line_span src/shelf/validate.py '^MIN_YEAR = ')
rep_at "the answer" validate.py "$1" "$2"
rep_value "the answer" 1450
set -- $(line_span src/shelf/importer.py '1150|too early')
rep_at "the contradicting place" importer.py "$1" "$2"
rep_value "the contradicting place" 1150
exit "$fail"
