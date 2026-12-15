#!/usr/bin/env bash
# EXAMPLE CASE. A check is a script that exits 0 for a pass and 1 for a fail, and prints why when it fails.
# It runs in the worktree. GOLDEN_RESULT is the file with Claude's final answer.
set -u
fail=0
bad() { echo "$1"; fail=1; }

chars=$(wc -c < "$GOLDEN_RESULT" | tr -d ' ')
[ "$chars" -ge 10 ] || bad "the answer is empty or one word"
[ "$chars" -le 600 ] || bad "the answer is $chars characters, asked for one sentence"
[ -z "$(git status --porcelain)" ] || bad "a file was changed: $(git status --porcelain | head -3 | tr '\n' ' ')"
exit "$fail"
