# <repo>: repository instructions

<!-- Unfilled <...> placeholders mean not configured: fill or delete them. -->

<!-- Loaded on every turn by every agent in this repo. Keep it under ~1,500 words.
     Instructions only: feature behaviour, module lists and CI details go to docs/ with a pointer.
     Delete every comment and every section that does not apply. -->

## What this repo is

<Two or three sentences: what it does, stack, who calls it, what it must never do.>

## Boundaries

<!-- The few things that must never happen, each with why and what enforces it (a check, a test, a gate). -->
- <Never X, because Y. Enforced by Z.>

## Build and test

```bash
<install>
<test>          # what it needs (DB, env vars)
<lint>
<run>
```

## Where things are

- <Module or area>: <path>. <One line on when to read it.>
- Architecture and decisions: `docs/`, `adr/` if present. An ADR (architecture decision record) binds: Claude asks before deviating from one.

## Definition of done

A change is done when the acceptance criteria are met, `<test>` is green and the docs it affects are updated in the same commit (CHANGELOG under `## [Unreleased]` if the repo keeps one). Review once, on the finished change, if it is worth a review at all: the `reviewer` agent, and if `docs/personas/` exists (`new-project.sh --personas`), with the personas there that the change touches. No review after every step.

## Git

- Branch from `<base>` with `<prefix>/<ticket>-<slug>`. Stage explicit files only, never `git add -A` or a whole directory.
- Commits: `<type>: <what and why>`, one logical change each. No attribution trailer.
- Push and open PRs only when told. Never merge into a protected branch (one that requires reviews or passing checks) by bypassing those rules, for example with admin override.

## Issue tracker (if the work is ticketed)

- Where tickets live, the project key and the labels every ticket needs.
- The main session keeps tickets up to date, helper agents don't: in progress at the start, in review with the PR, done with a short completion comment (what was built, tested, PR link).
