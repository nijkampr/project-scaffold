#!/usr/bin/env bash
# Usage: bash tests/run-linux.sh [--rebuild] [tag ...]
# Runs tests/run-tests.sh and tests/check-docs.sh in Linux containers, so you can check Linux before you push, for
# example from a Mac. The default is two Ubuntu releases: 22.04 (jq 1.6) and 24.04 (jq 1.7). Pass other tags of the
# ubuntu image to change that, for example: bash tests/run-linux.sh 20.04
# An image is built once and then reused, so it never picks up newer packages by itself: --rebuild builds the images of the
# tags again (a fresh pull of ubuntu and no layer cache) before the run.
# Needs podman or docker (podman is used when both are there) and, for the first run of a tag, network access to
# build a small image named scaffold-test:<tag without the dot>. The tests themselves run with --network=none.
# Your working tree is copied without .git and with your uncommitted changes (files that git ignores are left out),
# and mounted read-only. Prints the jq and bash version, every FAIL and skip line and the summary per image.
# Exit code: 0 when every image is green, 1 when one fails, 2 when no container engine is usable.
# Not part of CI and not run by run-tests.sh. Works with bash 3.2.
set -u
unset CDPATH
root="$(cd -- "$(dirname "$0")/.." >/dev/null && pwd)"
# --rebuild is an option, not a tag: it is taken out here, before the tags are checked.
rebuild=0; tags=""
for a in "$@"; do
  case "$a" in
    --rebuild) rebuild=1 ;;
    -*) echo "error: unknown option: $a (usage: bash tests/run-linux.sh [--rebuild] [tag ...])" >&2; exit 2 ;;
    *) tags="$tags $a" ;;
  esac
done
bargs=""; [ "$rebuild" = 0 ] || bargs="--pull --no-cache"
tags="${tags# }"; [ -n "$tags" ] || tags="22.04 24.04"
# A tag goes into a FROM line of a Containerfile: only version numbers like 22.04, with or without the ubuntu: in front.
for t in $tags; do
  case "${t#ubuntu:}" in ''|*[!0-9.]*) echo "error: not an Ubuntu version like 22.04: $t" >&2; exit 2 ;; esac
done

engine=""
for e in podman docker; do command -v "$e" >/dev/null 2>&1 && { engine=$e; break; }; done
if [ -z "$engine" ]; then echo "error: neither podman nor docker is installed" >&2; exit 2; fi
if ! "$engine" info >/dev/null 2>&1; then
  msg="error: $engine is installed but does not answer."
  [ "$engine" = podman ] && msg="$msg Start the machine: podman machine start"
  echo "$msg" >&2; exit 2
fi

tmp="$(mktemp -d "${TMPDIR:-/tmp}/scaffold-linux.XXXXXX")" || exit 2
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/tree" "$tmp/build"

# The working tree: tracked and untracked files that are not ignored, minus files deleted in the working tree.
cd "$root" || exit 2
if git rev-parse --git-dir >/dev/null 2>&1; then list=$(git ls-files -co --exclude-standard)
else list=$(find . -type f -not -path './.git/*' | sed 's|^\./||'); fi
printf '%s\n' "$list" | while IFS= read -r f; do [ -f "$f" ] && printf '%s\n' "$f"; done > "$tmp/files"
# Two steps, so a failing tar on the writing side is not hidden by the reading side.
tar -cf "$tmp/tree.tar" -T "$tmp/files" && tar -xf "$tmp/tree.tar" -C "$tmp/tree" || { echo "error: could not copy the working tree" >&2; exit 2; }

# Run inside the container: copy the read-only tree, run both checks, print only what matters.
inner='cp -r /src /work && cd /work || exit 1
echo "jq: $(jq --version)   bash: $BASH_VERSION"
rc=0
bash tests/run-tests.sh > /tmp/suite.out 2>&1 || rc=1
grep -E "^FAIL|^skip|cases, " /tmp/suite.out
bash tests/check-docs.sh > /tmp/docs.out 2>&1 || rc=1
if [ "$rc" = 0 ]; then tail -n 1 /tmp/docs.out; else tail -n 15 /tmp/docs.out; fi
exit $rc'

status=0
for tag in $tags; do
  tag=${tag#ubuntu:}
  image="scaffold-test:$(printf '%s' "$tag" | tr -d .)"
  echo "== ubuntu:$tag ($image)"
  if [ "$rebuild" = 1 ] || ! "$engine" image inspect "$image" >/dev/null 2>&1; then
    cat > "$tmp/build/Containerfile" <<EOF
FROM ubuntu:$tag
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    bash jq git python3 ruby curl locales ca-certificates && rm -rf /var/lib/apt/lists/*
EOF
    if ! "$engine" build -q $bargs -t "$image" -f "$tmp/build/Containerfile" "$tmp/build" >/dev/null; then
      echo "error: could not build $image" >&2; status=1; continue
    fi
  fi
  if "$engine" run --rm --network=none -v "$tmp/tree:/src:ro" "$image" bash -c "$inner"; then echo "-- ubuntu:$tag green"
  else echo "-- ubuntu:$tag FAILED"; status=1; fi
done
exit $status
