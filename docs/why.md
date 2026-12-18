# Why it is built this way

The kit follows Anthropic's [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/) (Lance Martin, December 2026), plus the author's own experience: more than 500 pull requests built this way across several projects.

Back to the [README](../README.md). Next: [personas](../kit/personas/README.md).

The article's point: harness structure that patched an old model's weakness (instructions, fixed steps, extra reviewers, fixed sub-agent roles) can cost money without helping a newer one, so remove structure Claude no longer needs. Its numbers come from a toy support-desk benchmark, and it says its guidance "may not apply to every harness". Read the table below the same way: a design choice, not a measurement of this kit.

## What the article recommends and what the kit does

| Recommendation (from the article) | What the kit does, and where |
|---|---|
| Run checks on finished work against clear completion criteria. Avoid redundant verification instructions and intermediate quality review steps. | One review, on the finished change. No "double-check your work" lines. A CI gate on the [head SHA](glossary.md#head-sha) at the end.<br>**Files:** [template/CLAUDE.md](../template/CLAUDE.md), [kit/agents/reviewer.md](../kit/agents/reviewer.md), [template-run/.claude/gate.sh](../template-run/.claude/gate.sh) |
| Send specific verification failures back to Claude, and limit retries. | `gate.sh` prints which checks are not green. A blocking finding goes back to the builder. Agents stop and report when an approach fails twice the same way.<br>**Files:** [template-run/.claude/gate.sh](../template-run/.claude/gate.sh), [kit/agents/implementer.md](../kit/agents/implementer.md) |
| Control how hard Claude works with effort. Avoid boosters (IMPORTANT, MUST, CRITICAL). If work looks shallow, try higher effort before adding instructions. | Every agent sets `effort:` in its file, and the settings default is medium. The kit's own instructions use no capitals for emphasis. Capitals mark things a program or a reader searches for (the verdicts GREEN and NOT_APPROVED, CONFIRMED and REFUTED, the expert reviewer's ABORTED stop line), never emphasis.<br>**Files:** [kit/agents/](../kit/agents/), [kit/settings.example.json](../kit/settings.example.json) |
| Give Claude the goal, the reasons behind it and completion criteria. Avoid prescribing steps unless order or completeness matters. | The handoff file has Goal and Done when. Boundaries in `CLAUDE.md` each carry a why. Steps are spelled out only for git.<br>**Files:** [template-run/.claude/handoff.md](../template-run/.claude/handoff.md), [template/CLAUDE.md](../template/CLAUDE.md) |
| Remove outdated rules. For the rules you keep, say when they apply and why. | `CLAUDE.md` stays under about 1,500 words, with "delete every section that does not apply". "Lessons from earlier runs" keeps only lessons that changed behaviour.<br>**Files:** [template/CLAUDE.md](../template/CLAUDE.md), [template-run/.claude/handoff.md](../template-run/.claude/handoff.md) |
| Match the surrounding code's comment density, naming and idiom instead of a fixed rule. | The builder is told to match the surrounding code.<br>**Files:** [kit/agents/implementer.md](../kit/agents/implementer.md) |
| Give Claude general tools with simple interfaces. Keep narrow tools that enforce a boundary. | Agents use shell and file tools, no custom tools. Each agent's `tools:` line is the boundary: the scout and the reviewers cannot edit, none can reach connected mail or chat unless you add it.<br>**Files:** [kit/agents/](../kit/agents/) |
| Tell Claude when sub-agent delegation is worthwhile. Avoid mandatory delegation. | One reminder after a streak of heavy reading, once per streak, never blocking. Small lookups stay in the main session.<br>**Files:** [kit/hooks/delegation-nudge.sh](../kit/hooks/delegation-nudge.sh), [kit/agents/scout.md](../kit/agents/scout.md) |
| Let Claude divide work by the context each part needs. | The split is by how much has to be read, see the next section.<br>**Files:** [kit/agents/](../kit/agents/) |
| Show Claude the real time and token limits. Avoid limits that are too small, keep hard limits as backstops. | The handoff file states a limit in a unit Claude can count, a point to pause and a point to stop new work. The status line shows context size and usage.<br>**Files:** [template-run/.claude/handoff.md](../template-run/.claude/handoff.md), [kit/lib/statusline-command.sh](../kit/lib/statusline-command.sh) |
| Keep required approvals. | The handoff file says who may merge, and `CI_APPROVAL_LABEL` lets the gate enforce it. An ADR is binding and breaking one needs the owner.<br>**Files:** [template-run/.claude/handoff.md](../template-run/.claude/handoff.md) |
| In unattended runs, give Claude a way to report problems with its task or environment. | Builders report back what they could not verify. The progress log has a "Blocked / needs the owner" section, and `CLAUDE.md` says the main session writes a question there and ends the turn instead of deciding. A helper agent reports it to whoever started it. This is the nearest the kit comes. It has no separate reporting tool.<br>**Files:** [kit/agents/implementer.md](../kit/agents/implementer.md), [template/.claude/PROGRESS.md](../template/.claude/PROGRESS.md) |

## Where the kit deviates

**The article warns against fixed sub-agent roles and mandatory delegation. The kit ships six agents.** Its reasoning, from the files:

- **The agents are split by cost and by permission, not by job title.** `scout` is a cheap model for bulk reading. `analyst` is a mid model for reading that needs judgment. `reviewer` starts with a fresh context, so it cannot be biased by the build, and it tries the change in a scratch copy instead of only reading it. `expert-reviewer` is the strong model for the few reviews where a miss is expensive. There is no "backend agent" or "QA agent" mirroring an org chart.
- **Delegation is a reminder, not a rule.** The hook says it once after six heavy reads and never blocks. Small lookups stay in the main session, because a helper costs more than it saves there.
- **The two rules that cannot be undone are code.** "A builder never merges" and "nobody pushes to the default branch" are enforced by [kit/hooks/agent-guard.sh](../kit/hooks/agent-guard.sh), which refuses `gh pr merge`, a merge through `gh api` and a push to the default branch when the call comes from a helper agent. It catches mistakes, not intent: Bash has other ways to do the same thing, so the boundary is the [ruleset on GitHub](run-kit.md#protect-the-default-branch-in-github). That a read-only agent does not write files through Bash stays an instruction.
- **Personas are lenses for one reviewer, not extra agents.** [kit/personas/README.md](../kit/personas/README.md) lists them. You ask one `reviewer` to review as one to three of them.
- **Delete the agents you do not use.** They are files in `~/.claude/agents/`. If you never run the run kit, you may need only `scout` and `reviewer`.

**The run kit does assign roles.** The handoff file names a coordinator, builders and a reviewer. The reason is parallel builds with a clean hand-off (own worktree, report back, fresh reviewer), not that the work needs specialists. The article reports that a single agent using skills often did better than a predefined team in several enterprise deployments. The comparison against plain Claude Code ([the result](kit-vs-plain.md#results)) covers one session and five small tasks, not parallel builds: nothing here has measured the run kit's team of builders against a single agent. For work that fits one session, stay with the [daily use](daily-use.md).

**The article's advice depends on the model.** Its examples are about newer models, for example that verification rituals can be removed "starting with the Opus 5 release", and it says the right amount of structure "changes from model to model". If you run an older model, some of the kit's omissions (no verification instructions, short prompts) may hurt. Check on your own work.

## Deny rules, a Stop hook and CODEOWNERS

Anthropic's post [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/) (16 December 2026) lists deny rules for what you cannot undo, a Stop hook that runs your checks, and a `CODEOWNERS` file. The kit has none of the three. Each is a good answer for the setup the post describes, and each gets in the way of how the kit splits the work.

**Deny rules on `gh pr merge` and `gh api *merge*`.** The post's example puts both in `.claude/settings.json`, and says a deny rule "counts all the time". That is the problem here: the main session merges after the gate, and builders and reviewers never do, so a deny rule would stop the one session that is allowed to. [kit/hooks/agent-guard.sh](../kit/hooks/agent-guard.sh) refuses these calls by role, only when the call comes from a helper agent. What must never happen to anyone is refused by the [ruleset on the default branch](run-kit.md#protect-the-default-branch-in-github). The post says the same about its own rules: they do not cover the built-in GitHub tools, "so it's your branch rules that really stop a merge".

**Deny rules on `git reset --hard`, `git clean` and `git checkout --`.** A Bash rule matches the text of the command, not the folder, so it also blocks cleanup in a scratch copy. The [docs on permissions](https://code.claude.com/docs/en/permissions) say it does not match `sh -c '...'` or the full path of the program, and the post says the same of its own `git checkout --` rule. A command that a script runs is never seen by the rule: "Deny rules only see the command, not what it does once it's running." The kit takes away the target instead: a builder works in its own worktree, so a command that throws work away can only reach its own checkout, and the main checkout is out of reach.

Files: [kit/agents/implementer.md](../kit/agents/implementer.md), [template-run/.claude/handoff.md](../template-run/.claude/handoff.md)

**No edits on the test folder.** The post commits tests that were reviewed first, then adds an `Edit(/tests/acceptance/**)` deny rule, and takes it out again after the merge. In the kit the builder writes the tests first, in the same pull request, so a rule on that folder would stop the builder from doing its job. The reviewer blocks a change that skips, deletes or loosens a test, unless the ticket asked for it ([kit/agents/reviewer.md](../kit/agents/reviewer.md)). That is an instruction to a model, not a lock, and the [limit of the fresh reviewer](#a-limit-of-the-fresh-reviewer) applies to it.

**A Stop hook that runs the checks.** The post's hook runs every time Claude ends its turn, tells you to keep it fast, and only runs it in a cloud session. The coordinator ends its turn often: it starts builders and a background `ci-green.sh`, and then waits ([run kit](run-kit.md#the-ci-scripts)). Each stop would run the whole suite. The kit runs the checks in CI and asks the gate once, before the merge, on the head SHA of the pull request: `gate.sh` says GREEN or what is not green. It is a check the coordinator runs, not a lock ([run kit](run-kit.md)). The post makes the same point: a Stop hook can let failing code through, so run the checks again before you merge.

Files: [template-run/.claude/gate.sh](../template-run/.claude/gate.sh), [template-run/.claude/handoff.md](../template-run/.claude/handoff.md)

**`CODEOWNERS` with a required review.** The post uses it so that a change to the tests or the CI files cannot merge without a person looking at it, and says it only works once the branch rules require the review. A required review has to come from someone other than the author. Every agent of the kit runs with the owner's `gh` login, so an approval from an agent is the owner's and does not show who gave it, and a solo owner cannot approve their own pull request ([run kit](run-kit.md#approval-label-and-required-reviews)). A required review on a one-person repo would block every merge. The post says to skip the review when you are alone. The kit's review is the fresh reviewer plus the gate, and a change under `.github/` needs a look by a person or a reviewer whatever the gate says.

Files: [the ruleset in the run kit](run-kit.md#protect-the-default-branch-in-github), [template-run/.claude/gate.sh](../template-run/.claude/gate.sh)

**Where the post's advice does fit.** With several human reviewers, `CODEOWNERS` on `.github/` plus a required review from the code owner turns "a person looks at it" into a rule, and the [run kit](run-kit.md#approval-label-and-required-reviews) says to set the count to 1 or more for a team. If one session does everything and no helper agent runs, a deny rule on `gh pr merge` costs nothing, and a Stop hook on a long unattended session is what the post uses it for. Whether the sandbox of Claude Code helps the reviewer is a separate question that is being tried in issue #68.

## The kit against plain Claude Code

**On five small tasks the kit did not give more correct results and did not cost less.** Both sides got 15 of 15 right (5 tasks, 3 runs per side, Opus 5.5, Claude Code 2.1.347). The kit side cost more: $5.87 against $4.29 in total, $0.39 against $0.29 per correct result, a factor of 1.37. The rule fixed beforehand needs 1.5 to call that a difference, so the verdict is "no difference seen", and the plain fact is that the kit side was dearer. The kit's `reviewer` ran in 6 of the 15 kit runs and cost $0.54 of the $1.58 difference.

**It does not say the kit helps on bigger work, and it does not say it does not.** Tasks that every run gets right cannot show an improvement, and larger or longer work is not measured here. The method, the table and the limits are in [the comparison](kit-vs-plain.md#results).

## A limit of the fresh reviewer

**Fresh context removes the bias of the build session. It does not remove what the model itself tends to miss.** A `reviewer` has not seen the build, but it runs on the same kind of model as the builder, and a blind spot goes with the model.

The measured example is in [golden](golden.md#does-a-reviewer-that-has-to-try-to-break-the-change-find-more). On a change with 6 planted defects, the Sonnet reviewer proved the same 4 in 19 of 20 runs (one run had 3) and never proved the other two (a page size that ignores its setting, two lends at the same moment). Two Sonnet reviews together found the same 4. An instruction to write a failing test for each suspect and try to break the change did not change that (40 against 39 defects in 10 runs each). An Opus reviewer saw the page-size defect in 3 of 6 reports and proved it in 1, at 2.6 times the cost (in two runs the main session did not count the hedged note as a finding, so read the reviewer's own report); the same-moment defect stayed unseen in all 26 runs. One fixture and small numbers, so read it as an example, not a rate.

Whether a single line of an agent file still earns its place can be measured the same way, with and without it: see [golden](golden.md#does-a-line-still-earn-its-place). In the first round, 1 of 6 lines did (the analyst line that asks for evidence with `file:line`: 8 passes of 10 lost, 6 counted on content alone, and one question on one fixture cannot say why). For the other 5 the answer was "no difference seen", which is a reason to look again and not to delete.

So a verdict of `pass` means that nothing was found that this model finds. For a change where a miss is expensive, ask for `expert-reviewer`, and read what it flags as not sure.

## Beyond the article

Two choices come from the author's experience, not from the article:

- **Rules that matter go in code.** A test, a check or a script (`gate.sh` refuses to say green when CI is not) instead of more words in a prompt.
- **A short, well-kept `CLAUDE.md`.** Every agent re-reads it on every message. In the author's experience one real repo went from 12.7k to 2.8k words with nothing lost. That is one repo, not a benchmark.

The `handoff` and `pickup` skills, the progress log notes that end in "Next", the approval label and the stop-and-ask rule are adapted from [emmz-dev-skills](https://github.com/emmz-makes-stuff/emmz-dev-skills) by Emmz (MIT), with her agreement.

**What was not taken over.** Her per-section self-review: the kit reviews once, on the finished change, as described above. Her handoff commits and pushes. This one never does without being asked. Her mandatory commands and steps: the skills are numbered steps, and the steps are what the skill does when you call it. Nothing makes you call it, and a repo works the same without them. Her GitHub issue mirror and devlog folders: one progress log is enough here.

## Audit your own copy

The article names commands for finding these anti-patterns, and says to run `claude update` first:

- `/doctor prompt-audit` audits your Claude Code instructions, such as `CLAUDE.md` and skills.
- `/claude-api prompt-audit` checks prompts, tool descriptions or skills of a custom harness.
- `/claude-api harness-audit` checks the harness code itself.

On its own benchmark, with eight anti-patterns planted by the authors, the audits cut cost per ticket by about 23%, which the article calls illustrative. It recommends running evals before and after applying the suggestions, and comparing score and cost. Run `/doctor prompt-audit` on your `CLAUDE.md` after you have filled it in, and treat the answers as suggestions.
