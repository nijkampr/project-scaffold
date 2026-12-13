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
- Architecture and reference: `docs/`.
- Decisions that bind: the ADRs (architecture decision records) in `docs/adr/`, if present. Follow accepted ones and ask before deviating. Propose a new one in `docs/adr/` as Proposed (`new-project.sh --docs` adds the template and index) when a decision is hard to reverse or rejects a real alternative. Only a human sets Accepted.

## Definition of done

A change is done when the acceptance criteria are met, `<test>` is green and the docs it affects are updated in the same commit (CHANGELOG under `## [Unreleased]` if the repo keeps one). Review once, on the finished change, if it is worth a review at all: the `reviewer` agent, and if `docs/personas/` exists (`new-project.sh --personas`), with the personas there that the change touches. No review after every step. For a second opinion, start a fresh `expert-reviewer` with a short brief. Don't consult the advisor: it re-reads the whole conversation at the top model's price.

Changed X? Update Y. For this repo:
- Changed <X>? Update <Y>.
- Changed <X>? Update <Y>.

Don't type counts into docs: they are wrong after the next merge.

## Stop and ask

Stop and ask, instead of deciding, when a product question is not answered by the instructions, the work conflicts with an accepted ADR, or an action cannot be undone.
Write the question under "Blocked / needs the owner" in the progress log (`.claude/PROGRESS.md`, or `PROGRESS.md` at the repo root if this repo keeps it there) and end the turn with it. A helper agent reports the question to whoever started it and leaves the log alone. Do not decide first and flag it afterwards.

## Git

- Branch from `<base>` with `<prefix>/<ticket>-<slug>`. Stage explicit files only, never `git add -A` or a whole directory.
- Commits: `<type>: <what and why>`, one logical change each. No attribution trailer.
- Push and open PRs only when told. Never merge into a protected branch (one that requires reviews or passing checks) by bypassing those rules, for example with admin override.

## Issue tracker (if the work is ticketed)

- Where tickets live, the project key and the labels every ticket needs.
- The main session keeps tickets up to date, helper agents don't: in progress at the start, in review with the PR, done with a short completion comment (what was built, tested, PR link).
