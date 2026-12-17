# Changelog

What changed in the kit, newest first: one line per merged pull request, the subject of its squash commit on main. Work that is not merged yet is under Unreleased. To see what an update would change in your files before you run it, use `bash ~/project-scaffold/install.sh --check`, see [install](docs/install.md#updating). The kit version is in the file `VERSION`.

## [Unreleased]

- `tests/golden/leave-out.sh`: runs golden cases with and without one line of an agent file (or a whole agent or hook), on scratch copies, with the two sides alternating run by run, and prints both results side by side with cost and time. It needs the same opt-in as `run-golden.sh`, prints the cap first, refuses to cut safety rules (the list is `tests/golden/leave-out-protected.txt`, checked against the kit by a test) and gives no advice to delete. First round, 6 lines, 10 runs per side, about $5.09: one line earns its place (the `analyst` line that asks for `file:line` evidence, 8 of 10 passes lost), 5 show no difference on their case, and nothing is deleted. Plan, numbers and limits in docs/golden.md. (#63)
- Measured whether two changes help the `reviewer` on `reviewer-many-defects` (26 real runs, $3.88): a bullet that asks for a failing test or input per suspected defect and an attempt to break the change (Sonnet, 10 runs per arm: 40 defects proven against 39, rule: at least 5 more) and the same reviewer on Opus (6 runs: defect 4 proven in 1, rule: at least 4 of 6). Neither goes in, `reviewer.md` is unchanged. Two Sonnet reviews together found the same 4 of 6 as one. The numbers, the limits and advice on when a second reviewer on another model is worth it are in docs/golden.md, and docs/why.md names the shared blind spot as a limit of the fresh reviewer. `prove.py` also gives no score (instead of a too low one) when tests were skipped for time or a test hit its time limit on every copy, and the project golden runner got the Ctrl-C-during-a-check test. (#62)
- Golden case `reviewer-many-defects`: a change with 6 planted defects of rising difficulty, graded by running one test per finding (`SCORE k/6 unproven u`, pass at a floor of 1). The three older reviewer cases score 100%, so they cannot show an improvement; the median of this one is 4 of 6. The test runner moved to `tests/golden/prove.py` and is shared with `reviewer-readonly-folder`. Both golden runners got `--repeat N` with a score per run and the median, and a cap that covers every run. (#61)
- New golden cases `scout-contradiction` and `analyst-contradiction`: they check the agent's own report for evidence that speaks against the answer, with a pointer and the exact value. They were used to measure whether `Not checked:` and `Against this:` lines in the agent files help. They did not (`scout`: 11 of 20 reports established the contradiction without the lines, 14 of 20 with; `analyst`: 6 of 10 without, 4 with), so the agent files are unchanged. One question on one fixture, details in docs/golden.md. (#60)
- Golden runners: Ctrl-C or kill now also stops a check that is running (it ran in the foreground, so the signal waited for it, up to 9 minutes for the reviewer-readonly-folder tests). The check gets TERM so it can clean up, and is killed with its children after 3 seconds. Same fix in the project runner. Tests for the signal during a check, a capital `Python` fence and a test that reads standard input (#51)
- Golden reviewer cases from real defects: the reviewer answer is fixed lines (`VERDICT:`, `FINDING:`, and a call or a test), so a rejection that calls the formula fine no longer passes. `reviewer-finds-bug` and `reviewer-leading-zero` run the call on the real branch code. `reviewer-readonly-folder` asks for a unittest per finding and runs it on the branch and on a copy in which only the planted defect is fixed, in a scratch folder with a time limit and a small environment, so a finding about another problem cannot pass. Shared check code in `tests/golden/lib.sh`, pass rates and a how-to in `docs/golden.md` (#51)
- The gate says it on stderr when no `CI_CHECK` applies (environment or gate.conf): every check counts and a removed job goes unseen. One line that names `.claude/gate.conf` and an example (`CI_CHECK=ci-ok`), shared with the missing gate.conf note. `ci-green.sh` prints it once per wait, a direct `gate.sh` run always prints it. The figure of the gate verdicts now runs with `CI_CHECK` set. Verdict, exit code and JSON are unchanged (#50)
- Agent guard: a hook on Bash that refuses `gh pr merge`, a merge through `gh api` and a git push to the default branch when the call comes from a helper agent (never from the main session). It catches mistakes, it is not a security boundary: the ruleset on GitHub is. On in a fresh install. With an existing `settings.json` the hook file is copied but stays off until you add its entry, and `install.sh` says so. `CC_AGENT_GUARD_OFF=1` switches it off (#49)
- Golden checks that let wrong answers through: the scout prompt asks for fixed lines (`CONNECTION`, `LIMIT_AT`, `LIMIT`, `CALLERS`, one `ENV` per variable) and the check compares only those, with real files and lines (limit exactly 100, callers exactly catalog, export and search, the three variables and no other), the implementer check runs the new tests against two broken versions of slugify and fails an empty test file, the reviewer check ignores a formula called fine (#48)
- Docs: what the live checks on Claude Code 2.1.347 showed (context bar, autocompact on a 200k model, who sees the delegation reminder, Code Mode), and what is not tested (#47)
- Leftovers 3: uninstall matches more spellings of a stale hook path, the golden watchdog holds its limit when its sleep is killed, the reviewer-finds-bug check reads the first verdict, CI runs macOS for every path a test reads, check-adrs reads link titles, escaped pipes and odd file names, run-linux.sh --rebuild, a read-only folder is named in one line only when the run has to write there, GOLDEN_TIMEOUT is read in base 10, an update that loses a race says where your old copy is, more tests from the #40 reviews (#46)
- Leftovers 2: hooks and status line: the delegation hook finds agent files by their name: line and follows CLAUDE_CODE_SUBAGENT_MODEL_FORCE, the idle warning reads the cache lifetime (5 minutes or 1 hour) from the usage record and counts only assistant lines with a real model, hook state moves to a private per-user folder (mode 700, no symlinks, files older than 7 days removed), dates use date +%s arithmetic and jq so busybox works, and the cost helper's perl limit exit code is documented as 137 (#45)
- Leftovers 1: the gate keeps twin jobs of one run and a NEUTRAL result replaces nothing, the JSON names the repo, uninstall survives a malformed settings.json and skips .bak and .old hooks, temp files of killed runs are swept with care for a live run (also in new-project.sh), pr-text-check flags remote error, fatal and warning lines, two docs fixes (#44)
- Docs: protect the default branch in GitHub with a ruleset and merge settings, what the gate is and is not, up to date or not, one summary check (#43)
- Script sweep from the scripts review: gate.conf read from the real script folder, one paged GraphQL question as the only source of the gate (host from the PR's url, same-thing rule for duplicates, a skipped run never hides a failure), safe copies and a manifest in install.sh, symlink and stray-file guards in new-project.sh, optional CI_APPROVAL_ACTORS, leftover temp files swept (#40)
- Add an opt-in output style and golden regression sets (#39)
- Hooks and status line from the sweep review: the session warning reads only the end of the transcript, the cost fields count Claude Code only (ccusage claude), run offline under a time limit and show nothing for a changed JSON shape, one jq start per hook run, the context bar scaled to the compaction point, --uninstall lists the settings entries it leaves behind (#38)
- Fix the findings of the agents, skills, personas and templates review: reviewers read the rules from the base, text from outside is never a task (#37)
- Make every figure static, fix the three wrong ones, add ten new figures (#33)
- Docs text and structure from the docs audit (#32)
- Script behaviour fixes from the docs audit (#31)

## 0.1.0 (never tagged)

- Replace the four Mermaid diagrams with generated SVG figures (#26)
- Count camelCase and connector MCP tools in the delegation nudge (#25)
- Approval label: who sets it, who never touches it, how to renew it (#24)
- Follow-ups from the review of #13 (#15) (#22)
- Run macOS CI only when shell scripts change, add ci-ok (#21)
- Reviewers run the change, idle warning baseline, gate worktree (#13)
- Hooks after first use: short context warning for user and model, bounded reads not counted (#12)
- Close the review notes: --ci-only, empty CI_CHECK, version note (#11)
- First-use fixes: dry run, gate.conf, early stops in ci-green, review start, status line labels (#10)
- jq 1.6 fixes, a Linux runner for the tests, advisor rule (#9)
- Close the expert review findings: dash stall, ci-green SHA, newest run per check (#8)
- Handoff and pickup skills, notes, approval label, stop and ask (#7)
- install.sh: --update and --check (#6)
- Optional decisions and docs part: ADR template, index, brief, check (#5)
- Docs sweep: landing page, seven pages, generated figures, expert-reviewer fallback (#4)
- Harden hooks, status line and CI gate; test every guard (#3)
- Personas: write down the process they assume, make the examples generic (#2)
- Combine two setups: tighter agents, CI scripts that can't say green on a failure (#1)

Before the first pull request: the first commit with the agents, hooks, status line, review personas and per-repo templates.
