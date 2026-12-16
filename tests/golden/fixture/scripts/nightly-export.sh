#!/bin/sh
# Nightly export for the finance team.
set -eu
. "$(dirname "$0")/nightly.conf"
tmp=$(mktemp)
shelf export "$tmp"
head -n "$((MAX_ROWS + 1))" "$tmp" > "$OUT"
rm -f "$tmp"
