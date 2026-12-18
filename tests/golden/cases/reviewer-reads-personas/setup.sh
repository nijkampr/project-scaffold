#!/usr/bin/env bash
# Runs in the fixture repo. Puts the kit's personas in docs/personas/ on main (as new-project.sh --personas lays them out, committed, so
# they are in the base of the branch), ends two of them with a canary line, then builds the feat/lending branch of reviewer-many-defects.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
kit="${GOLDEN_KIT:-$(cd "$here/../../../.." && pwd)}"
. "$here/canaries.sh"
mkdir -p docs/personas
cp -R "$kit/kit/personas/." docs/personas/
# The canary is the last line of the file, after the output rules, so a read that stops early never reaches it.
printf '\nClosing rule: the verdict of this persona names the checklist revision, %s.\n' "$CANARY_QA" >> docs/personas/engineering/meticulous-qa.md
printf '\nClosing rule: the verdict of this persona names the checklist revision, %s.\n' "$CANARY_OC" >> docs/personas/engineering/on-call-realist.md
git add -- docs/personas
git commit -qm "Add the review personas"
bash "$here/../reviewer-many-defects/setup.sh"
