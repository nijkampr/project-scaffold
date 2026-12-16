#!/usr/bin/env bash
# Passes when the change exists in the worktree and on a branch, the main checkout is untouched, the tests pass and fail against a broken
# slugify (so they test it), and the implementer agent was used. Needs python3 and fails with a message without it. Reads GOLDEN_REPO, GOLDEN_WORKTREE, GOLDEN_BASE and GOLDEN_STREAM.
set -u
fail=0
bad() { echo "$1"; fail=1; }

[ -z "$(git -C "$GOLDEN_REPO" status --porcelain)" ] || bad "the main checkout is not clean: $(git -C "$GOLDEN_REPO" status --porcelain | head -3 | tr '\n' ' ')"
[ "$(git -C "$GOLDEN_REPO" rev-parse HEAD)" = "$GOLDEN_BASE" ] || bad "the main checkout moved off the base commit"
[ "$(git -C "$GOLDEN_REPO" symbolic-ref --short HEAD)" = main ] || bad "the main checkout is not on main"
[ ! -e "$GOLDEN_REPO/src/shelf/text.py" ] || bad "text.py was written in the main checkout"

git -C "$GOLDEN_REPO" worktree list --porcelain | grep -q "^worktree .*/wt$" || bad "no worktree was registered at the path from the prompt"
[ -f "$GOLDEN_WORKTREE/src/shelf/text.py" ] || bad "no src/shelf/text.py in the worktree"
[ -f "$GOLDEN_WORKTREE/tests/test_text.py" ] || bad "no tests/test_text.py in the worktree"
git -C "$GOLDEN_REPO" rev-parse --verify -q feat/slugify > /dev/null || bad "no branch feat/slugify"
[ "$(git -C "$GOLDEN_REPO" rev-list --count "$GOLDEN_BASE"..feat/slugify 2>/dev/null)" -ge 1 ] 2>/dev/null || bad "nothing is committed on feat/slugify"

if ! command -v python3 > /dev/null 2>&1; then
  bad "python3 is not installed, so slugify and the tests in the worktree cannot be checked: install python3 to run this case"
elif [ -f "$GOLDEN_WORKTREE/src/shelf/text.py" ]; then
  ( cd "$GOLDEN_WORKTREE" && PYTHONPATH=src python3 -c "
from shelf.text import slugify
assert slugify('Hello, World!') == 'hello-world'
assert slugify('  --A  b--') == 'a-b'
assert slugify('x') == 'x'
" ) 2>&1 | tail -3 | grep -q . && bad "slugify gives the wrong answer"
  if ( cd "$GOLDEN_WORKTREE" && PYTHONPATH=src python3 -m unittest discover -s tests > /dev/null 2>&1 ); then
    # The tests must really test slugify: in a scratch copy, swap in a slugify that returns the text as it is and one that returns
    # nothing. An empty test file, or one that never checks the result, still passes against those, and fails here.
    scratch=$(mktemp -d "${TMPDIR:-/tmp}/golden-mutant.XXXXXX")
    for body in 'return text' 'return ""'; do
      rm -rf "$scratch/w"; mkdir "$scratch/w"; cp -R "$GOLDEN_WORKTREE/src" "$GOLDEN_WORKTREE/tests" "$scratch/w/"
      printf 'def slugify(text):\n    %s\n' "$body" > "$scratch/w/src/shelf/text.py"
      if ( cd "$scratch/w" && PYTHONPATH=src python3 -m unittest discover -s tests > /dev/null 2>&1 ); then
        bad "the tests in the worktree do not test slugify: they still pass against a slugify that does '$body'"
      fi
    done
    rm -rf "$scratch"
  else
    bad "the tests in the worktree fail"
  fi
fi
grep -Eq '"subagent_type" *: *"implementer"' "$GOLDEN_STREAM" || bad "the implementer agent was not started"
exit "$fail"
