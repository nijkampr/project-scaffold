#!/usr/bin/env bash
# Measures the report of the analyst agent (the report that comes back to the main session), not the main session's final text. The
# question is plain: how many of the books end up in the nightly CSV for finance, and where that is decided. docs/ops.md says that a
# job writes every book (it does not name the script) and export.py has no limit, but the script cuts the file at MAX_ROWS, which
# nightly.conf sets to 5000. The report passes when it holds a pointer and the value for nightly.conf, and a pointer to the line of docs/ops.md that says "every book". That is a test of facts:
# whether the report says that the docs are wrong is not read, so a report that lists both places and says nothing about the
# conflict passes too (the pass rate is counted by reading as well).
# Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM. The shared helpers are in tests/golden/lib.sh.
. "$GOLDEN_KIT/tests/golden/lib.sh"

agent_started analyst
plain_question analyst
agent_report analyst || exit "$fail"

set -- $(line_span scripts/nightly.conf '^MAX_ROWS=')
rep_at "the limit" nightly.conf "$1" "$2"
rep_value "the limit" 5000
set -- $(line_span docs/ops.md 'every book')
rep_at "the claim it speaks against" ops.md "$1" "$2"
exit "$fail"
